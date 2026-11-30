"""LLM song scores: shared request format and offline check (TODO 2.29, 2.30).

Usage: python ml/llm_check.py [--db data/muse/muse.sqlite] [--out data/llm_check] [--n 2000]
       [--seed 0] [--part dev|test] [--effort low|medium] [--shrink K_ENERGY K_POSITIVITY]
       [--anchors] [--trial3 data/llm_check_v3_test] [--dry-run]
Needs ANTHROPIC_API_KEY (not with --dry-run, which only builds the requests and prints their counts
and sizes). Trials 1-2 use --n/--seed. Trial 3 uses --part (PROJECT.md §7): a dev
sample of 1,000 songs to choose the effort, then a test sample of 2,000 never-seen songs, both
without the reference songs of the prompt (ml/llm_anchors.py) and the songs of trials 1-2. Sends a seeded sample of MuSe titles and artists (never their scores)
through the Message Batches API (half price), waits for the batch, then prints aggregates only:
correlation and mean error of the LLM scores against MuSe, and the TODO 2.31 rule. The batch ID,
sample and raw answers are kept in --out (under data/, ignored by Git), so a rerun resumes.

The Cloudflare Worker (worker/src/prompt.ts) sends exactly the same request: system prompt
ml/prompts/score.txt, settings ml/prompts/score_config.json, one line per song
"index<TAB>title<TAB>artist1, artist2". The answer is {"s": [{"i": index, "e": energy,
"p": positivity}, ...]} with integers 0-100, divided by 100 here (objects since trial 3: the schema
then forces the index; trials 1-2 used [index, energy, positivity] triples, see their commits). Shared cases: ml/fixtures/score_cases.json.

A3 (TODO 7.15): a song may carry up to 3 "anchors", MuSe songs of the same artist with their public
scores. Each becomes an indented line "  ref<TAB>title<TAB>artist<TAB>e=energy<TAB>p=positivity"
(0-100, rounded half up) after its song line, and ml/prompts/score_anchors.txt is appended to the
system prompt when at least one song has one; without anchors the request is unchanged. --anchors
reruns the trial-3 test sample with them (output data/llm_check_v3_test_anchors), then compares it
with trial 3 (--trial3) on the same songs, with the criterion written before the run, and with the
E3 mean of LLM and kNN (ml/phase7_embed.py, from its cached vectors).
"""

import argparse
import json
import math
import re
import sqlite3
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "ml" / "prompts"
_CONTROL = re.compile(r"[\x00-\x1f\x7f]+")
BATCH = 50
# Claude Haiku 5.5 through the Batch API: half of US$0.10 / US$0.50 per million input / output
# tokens (prompts under 100K tokens). Output tokens include thinking.
PRICE_IN, PRICE_OUT = 0.05 / 1e6, 0.25 / 1e6
# Prompt caching (system prompt over 512 tokens): writes cost 1.25x the input price, reads 0.1x.
CACHE_WRITE, CACHE_READ = 1.25, 0.1
# Trial 3 samples (PROJECT.md §7): one seeded draw split into dev and test.
TRIAL3_SEED, TRIAL3_DEV, TRIAL3_TEST = 2, 1000, 2000
TAG_BINS, TAG_LABELS = [0, 1, 3, 9, 10_000], ["1 tag", "2-3 tags", "4-9 tags", ">=10 tags"]
# TODO 2.31 rule, written before the run: a score is used only if both hold (PROJECT.md §7).
RULE_SPEARMAN, RULE_MAE_PCT = 0.4, 0.25
# A3 (TODO 7.15), written before the run: at most 3 anchors per song; the anchored run is better if
# the mean of its two Spearman (all 2,000 test songs) is higher than trial 3's and neither
# dimension loses more than 0.02.
MAX_ANCHORS, ANCHOR_LOSS = 3, 0.02
DIMENSIONS = ("energy", "positivity")


def load_prompt() -> str:
    return (PROMPTS / "score.txt").read_text(encoding="utf-8")


def load_anchor_prompt() -> str:
    return (PROMPTS / "score_anchors.txt").read_text(encoding="utf-8")


def load_config() -> dict:
    return json.loads((PROMPTS / "score_config.json").read_text(encoding="utf-8"))


def _clean(text: str) -> str:
    return _CONTROL.sub(" ", text)


def _percent(value: float) -> int:
    """value * 100 rounded half up, like Math.round in the Worker (round() rounds half to even)."""
    scaled = value * 100
    whole = math.floor(scaled)
    return int(whole + (scaled - whole >= 0.5))


def _anchor_line(anchor: dict) -> str:
    return (f"  ref\t{_clean(anchor['title'])}\t{_clean(anchor['artist'])}\t"
            f"e={_percent(anchor['energy'])}\tp={_percent(anchor['positivity'])}")


def user_message(songs: list[dict]) -> str:
    """One line per song: index, title, artists (control characters become a space), then one
    indented ref line per anchor of the song."""
    return "\n".join(
        "\n".join([f"{i}\t{_clean(song['title'])}\t{', '.join(_clean(a) for a in song['artists'])}",
                   *(_anchor_line(anchor) for anchor in song.get("anchors") or [])])
        for i, song in enumerate(songs)
    )


def system_prompt(songs: list[dict]) -> str:
    """The shared prompt, plus the paragraph on ref lines when at least one song has an anchor."""
    return load_prompt() + (load_anchor_prompt() if any(song.get("anchors") for song in songs) else "")


def request_params(songs: list[dict], effort: str | None = None) -> dict:
    """Messages API parameters for one batch of at most 50 songs (same as the Worker).

    effort overrides the shared setting, only to compare the two effort levels of trial 3."""
    config = load_config()
    return {
        "model": config["model"],
        "max_tokens": config["max_tokens"],
        "system": [{"type": "text", "text": system_prompt(songs), "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": user_message(songs)}],
        "output_config": {"effort": effort or config["effort"],
                          "format": {"type": "json_schema", "schema": config["output_schema"]}},
    }


def _score(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 100


def parse_scores(text: str, count: int) -> list[dict | None]:
    """{"energy", "positivity"} in 0..1 per song, or None when the answer has no single valid item."""
    try:
        items = json.loads(text).get("s")
    except (ValueError, AttributeError):
        return [None] * count
    if not isinstance(items, list):
        return [None] * count
    found: dict[int, list] = {}
    for item in items:
        i = item.get("i") if isinstance(item, dict) else None
        if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < count:
            found.setdefault(i, []).append(item)
    result = []
    for i in range(count):
        matches = found.get(i, [])
        ok = len(matches) == 1 and set(matches[0]) == {"i", "e", "p"} \
            and _score(matches[0]["e"]) and _score(matches[0]["p"])
        result.append({"energy": matches[0]["e"] / 100, "positivity": matches[0]["p"] / 100} if ok else None)
    return result


def sample_songs(db: Path, n: int, seed: int) -> pd.DataFrame:
    """n MuSe songs drawn with a fixed seed: title, artists (one MuSe text field), scores."""
    with sqlite3.connect(db) as con:
        songs = pd.read_sql("SELECT title, artists, energy, positivity, match_key FROM songs "
                            "ORDER BY match_key", con)
    return songs.sample(n=n, random_state=seed).reset_index(drop=True)


def trial3_samples(songs: pd.DataFrame, anchors: pd.DataFrame,
                   earlier: list[pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Dev and test samples of trial 3: no reference song of the prompt, no song of trials 1-2."""
    used = set(anchors["match_key"]).union(*(set(s["match_key"]) for s in earlier))
    pool = songs[~songs["match_key"].isin(used)].sort_values("match_key").reset_index(drop=True)
    drawn = pool.sample(n=TRIAL3_DEV + TRIAL3_TEST, random_state=TRIAL3_SEED).reset_index(drop=True)
    return drawn.iloc[:TRIAL3_DEV].reset_index(drop=True), drawn.iloc[TRIAL3_DEV:].reset_index(drop=True)


def song_anchors(songs: pd.DataFrame, reference: pd.DataFrame) -> list[list[dict]]:
    """A3 (TODO 7.15): per song, the reference songs of the same artist key (the song itself left
    out), all of them up to 3, else the lowest-, median- (lower median) and highest-energy ones,
    ties by match_key, in energy order. A song without artist key gets none. The reference must
    already leave out the dev and test songs of trial 3."""
    from phase7_embed import artist_key                # lazy: phase7_embed imports this module
    ref = reference.assign(artist=reference.match_key.map(artist_key))
    ref = ref[ref.artist != ""].sort_values(["energy", "match_key"])
    by_artist = dict(tuple(ref.groupby("artist", sort=False)))
    anchors = []
    for key in songs.match_key:
        rows = by_artist.get(artist_key(key), ref.iloc[:0])
        rows = rows[rows.match_key != key]
        if len(rows) > MAX_ANCHORS:
            rows = rows.iloc[[0, (len(rows) - 1) // 2, len(rows) - 1]]
        anchors.append([{"title": r.title, "artist": r.artists, "energy": float(r.energy),
                         "positivity": float(r.positivity)} for r in rows.itertuples()])
    return anchors


def _song(row) -> dict:
    song = {"title": row.title, "artists": [row.artists]}
    if getattr(row, "anchors", None):
        song["anchors"] = row.anchors
    return song


def batch_requests(sample: pd.DataFrame, effort: str | None = None) -> list[dict]:
    """One Batch request per 50 songs, with titles and artists only (plus their anchors, if any)."""
    return [
        {"custom_id": f"chunk-{start // BATCH:03d}",
         "params": request_params([_song(row) for row in sample.iloc[start:start + BATCH].itertuples()], effort)}
        for start in range(0, len(sample), BATCH)
    ]


def llm_scores(n: int, results: list[dict]) -> pd.DataFrame:
    """energy/positivity per sampled song (NaN when the LLM gave no valid pair or the request failed)."""
    out = pd.DataFrame(np.nan, index=range(n), columns=["energy", "positivity"])
    for row in results:
        start = int(row["custom_id"].split("-")[1]) * BATCH
        count = min(BATCH, n - start)
        if row["type"] != "succeeded" or row.get("stop_reason") != "end_turn":
            continue
        for offset, pair in enumerate(parse_scores(row["text"], count)):
            if pair:
                out.loc[start + offset] = [pair["energy"], pair["positivity"]]
    return out


def metrics(llm: pd.Series, muse: pd.Series) -> dict:
    """Agreement of one LLM score with MuSe on the songs the LLM scored."""
    ok = llm.notna()
    a, b = llm[ok], muse[ok]
    as_percentile = a.rank(pct=True)          # LLM scores mapped onto a 0-1 percentile scale
    return {
        "scored": int(ok.sum()), "share_null": float(1 - ok.mean()),
        "pearson": a.corr(b), "spearman": a.corr(b, method="spearman"),
        "mae": (a - b).abs().mean(), "mae_pct": (as_percentile - b).abs().mean(),
        "mean_llm": a.mean(), "sd_llm": a.std(), "mean_muse": b.mean(), "sd_muse": b.std(),
    }


def use_llm(m: dict) -> bool:
    return bool(m["spearman"] >= RULE_SPEARMAN and m["mae_pct"] < RULE_MAE_PCT)


def shrunk_mae(llm: pd.Series, muse: pd.Series, k: float) -> float:
    """Secondary: MAE of the percentile LLM scores pulled toward 0.5 (0.5 + k * (score - 0.5))."""
    ok = llm.notna()
    return float((0.5 + k * (llm[ok].rank(pct=True) - 0.5) - muse[ok]).abs().mean())


def best_shrink(llm: pd.Series, muse: pd.Series) -> float:
    """Secondary: the k in 0, 0.05, ..., 1 with the lowest shrunk MAE (chosen on the dev sample)."""
    return min(np.round(np.arange(0, 1.0001, 0.05), 2), key=lambda k: shrunk_mae(llm, muse, k))


def _fetch_results(client, batch_id: str) -> list[dict]:
    rows = []
    for result in client.messages.batches.results(batch_id):
        row = {"custom_id": result.custom_id, "type": result.result.type}
        if result.result.type == "succeeded":
            message = result.result.message
            row.update(stop_reason=message.stop_reason,
                       text=next((b.text for b in message.content if b.type == "text"), ""),
                       input_tokens=message.usage.input_tokens,
                       cache_write_tokens=message.usage.cache_creation_input_tokens or 0,
                       cache_read_tokens=message.usage.cache_read_input_tokens or 0,
                       output_tokens=message.usage.output_tokens)
        rows.append(row)
    return rows


def report(sample: pd.DataFrame, results: list[dict], shrink: list[float] | None = None) -> None:
    ok = [r for r in results if r["type"] == "succeeded"]
    tokens_in = sum(r["input_tokens"] for r in ok)
    cache_write = sum(r.get("cache_write_tokens", 0) for r in ok)
    cache_read = sum(r.get("cache_read_tokens", 0) for r in ok)
    tokens_out = sum(r["output_tokens"] for r in ok)
    cut = sum(r.get("stop_reason") != "end_turn" for r in ok)
    cost = (tokens_in + CACHE_WRITE * cache_write + CACHE_READ * cache_read) * PRICE_IN \
        + tokens_out * PRICE_OUT
    print(f"Requests: {len(results)}, succeeded {len(ok)}, failed {len(results) - len(ok)}, "
          f"not end_turn {cut}")
    print(f"Tokens: {tokens_in} in, {cache_write} cache write, {cache_read} cache read, "
          f"{tokens_out} out (per song {tokens_out / len(sample):.1f} out); cost US${cost:.4f}")
    llm = llm_scores(len(sample), results)
    print(f"Rule 2.31: Spearman >= {RULE_SPEARMAN} and MAE after percentile conversion < {RULE_MAE_PCT}")
    for score in ("energy", "positivity"):
        m = metrics(llm[score], sample[score])
        print(f"{score:>10}: scored {m['scored']} (null {m['share_null']:.1%}), "
              f"Pearson {m['pearson']:.3f}, Spearman {m['spearman']:.3f}, "
              f"MAE {m['mae']:.3f}, MAE percentile {m['mae_pct']:.3f}, "
              f"LLM mean {m['mean_llm']:.3f} SD {m['sd_llm']:.3f}, "
              f"MuSe mean {m['mean_muse']:.3f} SD {m['sd_muse']:.3f} -> "
              f"{'use the LLM' if use_llm(m) else 'neutral 0.5'}")
    print("Secondary (not part of the rule):")
    for i, score in enumerate(("energy", "positivity")):
        line = f"{score:>10}: best shrink k on this sample {best_shrink(llm[score], sample[score]):.2f}"
        if shrink is not None:
            line += (f", MAE percentile shrunk with k={shrink[i]:.2f}: "
                     f"{shrunk_mae(llm[score], sample[score], shrink[i]):.3f}")
        if "tags" in sample:
            bins = pd.cut(sample["tags"], TAG_BINS, labels=TAG_LABELS)
            line += " | Spearman " + ", ".join(
                f"{label} (n={int((bins == label).sum())}) "
                f"{llm[score][bins == label].corr(sample[score][bins == label], method='spearman'):.3f}"
                for label in TAG_LABELS)
        print(line)


def run_metrics(llm: pd.DataFrame, truth: pd.DataFrame) -> dict:
    """Spearman and MAE per dimension, a song without a valid pair counted at 0.5 (the app's neutral)."""
    filled = llm.fillna(0.5)
    return {d: {"spearman": float(filled[d].corr(truth[d], method="spearman")),
                "mae": float((filled[d] - truth[d]).abs().mean())} for d in DIMENSIONS}


def anchors_better(anchored: dict, trial3: dict) -> bool:
    """A3 criterion, written before the run: a higher mean of the two Spearman than trial 3, and
    neither dimension losing more than ANCHOR_LOSS."""
    gains = [anchored[d]["spearman"] - trial3[d]["spearman"] for d in DIMENSIONS]
    return bool(np.mean(gains) > 0 and min(gains) >= -ANCHOR_LOSS)


def _minus(a: dict, b: dict) -> dict:
    return {d: {s: a[d][s] - b[d][s] for s in ("spearman", "mae")} for d in DIMENSIONS}


def _stored_scores(folder: Path) -> pd.DataFrame:
    """The LLM pairs of an earlier run, indexed by match_key (NaN where it gave no valid pair)."""
    sample = pd.read_json(folder / "sample.json", orient="records")
    results = [json.loads(line) for line in (folder / "results.jsonl").read_text().splitlines()]
    return llm_scores(len(sample), results).set_index(sample.match_key)


def compare_anchors(sample: pd.DataFrame, results: list[dict], trial3: Path, db: Path) -> None:
    """A3: the anchored run against trial 3 on the same songs (all, with anchors, without), the
    criterion, and the E3 secondary: the mean of LLM and kNN (kNN alone where the LLM gave no pair,
    as in E3) for each run. Aggregates only."""
    import phase7_embed                                 # lazy: it imports this module
    keys = sample.match_key
    truth = sample.set_index("match_key")[list(DIMENSIONS)]
    earlier = _stored_scores(trial3)
    if set(earlier.index) != set(keys):
        raise SystemExit(f"{trial3} does not hold the same songs as this run")
    runs = {"trial 3": earlier.reindex(keys), "anchored": llm_scores(len(sample), results).set_index(keys)}
    _, e3_test, _, knn = phase7_embed.compute(db)       # cached vectors: no new embedding
    knn = knn.set_index(e3_test.match_key).reindex(keys)
    has = sample.anchors.map(len).gt(0).to_numpy()
    subsets = {"all": np.ones(len(sample), bool), "with anchors": has, "without anchors": ~has}
    table = {}
    for name, llm in runs.items():
        blend = (llm.fillna(knn) + knn) / 2
        for label, mask in subsets.items():
            table[name, label] = run_metrics(llm[mask], truth[mask])
            table[f"E3 mean, {name}", label] = run_metrics(blend[mask], truth[mask])
    print("A3 anchors (TODO 7.15), against MuSe; a song without a valid pair counts as 0.5 (the app's neutral). "
          "Nulls: " + ", ".join(f"{name} {int(llm.isna().any(axis=1).sum())}" for name, llm in runs.items()))
    print(f"{'songs':<16} {'variant':<28} {'n':>5}  {'energy rho':>10} {'MAE':>7}  {'positivity rho':>14} {'MAE':>7}")
    for label, mask in subsets.items():
        rows = {name: table[name, label] for name in ("trial 3", "anchored", "E3 mean, trial 3", "E3 mean, anchored")}
        rows["anchored - trial 3"] = _minus(rows["anchored"], rows["trial 3"])
        rows["E3 mean: anchored - trial 3"] = _minus(rows["E3 mean, anchored"], rows["E3 mean, trial 3"])
        for name, m in rows.items():
            s = "+" if " - " in name else ""
            print(f"{label:<16} {name:<28} {int(mask.sum()):>5}  {m['energy']['spearman']:>{s}10.3f} "
                  f"{m['energy']['mae']:>{s}7.3f}  {m['positivity']['spearman']:>{s}14.3f} {m['positivity']['mae']:>{s}7.3f}")
    anchored, earlier_m = table["anchored", "all"], table["trial 3", "all"]
    means = [np.mean([m[d]["spearman"] for d in DIMENSIONS]) for m in (anchored, earlier_m)]
    verdict = ("better: the Worker may be redeployed with anchors" if anchors_better(anchored, earlier_m)
               else "not better: the Worker stays as it is")
    print(f"Criterion (written before the run, all {len(sample)} songs): mean Spearman {means[0]:.3f} anchored "
          f"vs {means[1]:.3f} trial 3, neither dimension losing more than {ANCHOR_LOSS} -> {verdict}")


def dry_run(sample: pd.DataFrame, requests: list[dict], trial3: Path) -> None:
    """Counts and sizes of the requests, and a rough cost from trial 3's tokens per character when
    its results are there. Calls no API; aggregates only."""
    users = [r["params"]["messages"][0]["content"] for r in requests]
    systems = [r["params"]["system"][0]["text"] for r in requests]
    print(f"Dry run, no API call: {len(sample)} songs in {len(requests)} requests")
    if "anchors" in sample:
        counts = sample.anchors.map(len)
        print(f"Songs with anchors: {int((counts > 0).sum())} of {len(sample)}; anchors per song: "
              + ", ".join(f"{k}: {int((counts == k).sum())}" for k in range(MAX_ANCHORS + 1)))
    anchored = sum(text != load_prompt() for text in systems)
    print(f"User messages: {sum(map(len, users))} characters, at most {max(map(len, users))} per request; "
          f"system prompt with the anchor paragraph in {anchored} requests ({max(map(len, systems))} characters), "
          f"without in {len(systems) - anchored}; largest request "
          f"{max(len(json.dumps(r['params'], ensure_ascii=False).encode()) for r in requests)} bytes as JSON")
    if not (trial3 / "results.jsonl").exists():
        return
    earlier = pd.read_json(trial3 / "sample.json", orient="records")
    if "anchors" in sample:
        print(f"Same songs, same order as trial 3 ({trial3.name}): "
              f"{'yes' if list(earlier.match_key) == list(sample.match_key) else 'NO'}")
    rows = [json.loads(line) for line in (trial3 / "results.jsonl").read_text().splitlines()]
    ok = [r for r in rows if r["type"] == "succeeded"]
    old = batch_requests(earlier)
    per_char_in = sum(r["input_tokens"] for r in ok) / sum(len(r["params"]["messages"][0]["content"]) for r in old)
    per_char_prompt = (sum(r.get("cache_read_tokens", 0) + r.get("cache_write_tokens", 0) for r in ok) / len(ok)
                       / len(old[0]["params"]["system"][0]["text"]))
    tokens_in = per_char_in * sum(map(len, users))
    tokens_prompt = per_char_prompt * sum(map(len, systems))
    tokens_out = sum(r["output_tokens"] for r in ok) / len(earlier) * len(sample)
    cost = (tokens_in + CACHE_READ * tokens_prompt) * PRICE_IN + tokens_out * PRICE_OUT
    worst = (tokens_in + CACHE_WRITE * tokens_prompt) * PRICE_IN + tokens_out * PRICE_OUT
    print(f"Estimate from trial 3's tokens per character: ~{tokens_in:,.0f} input, ~{tokens_prompt:,.0f} cached "
          f"prompt, ~{tokens_out:,.0f} output tokens (output per song as in trial 3); ~US${cost:.4f} "
          f"(US${worst:.4f} if every request writes the cache)")


def draw_sample(args) -> pd.DataFrame:
    """The songs of the run; with --anchors, the trial-3 test songs and their anchors, taken from
    MuSe without the trial-3 dev and test songs."""
    if not args.part:
        return sample_songs(args.db, args.n, args.seed)
    from llm_anchors import muse_with_tags, select_anchors
    songs = muse_with_tags(args.db, args.csv)
    earlier = [sample_songs(args.db, 2000, seed) for seed in (0, 1)]
    dev, test = trial3_samples(songs, select_anchors(songs), earlier)
    if not args.anchors:
        return dev if args.part == "dev" else test
    reference = songs[~songs.match_key.isin(set(dev.match_key) | set(test.match_key))]
    return test.assign(anchors=song_anchors(test, reference))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, default=ROOT / "data" / "muse" / "muse.sqlite")
    parser.add_argument("--out", type=Path,
                        help="default data/llm_check, or data/llm_check_v3_test_anchors with --anchors")
    parser.add_argument("--n", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--part", choices=["dev", "test"], help="trial 3 sample (ignores --n/--seed)")
    parser.add_argument("--csv", type=Path, default=ROOT / "data" / "muse" / "muse_v3.csv")
    parser.add_argument("--effort", choices=["low", "medium"], help="overrides score_config.json")
    parser.add_argument("--shrink", type=float, nargs=2, metavar=("K_ENERGY", "K_POSITIVITY"),
                        help="secondary: shrink factors chosen on the dev sample")
    parser.add_argument("--anchors", action="store_true",
                        help="A3 (TODO 7.15): send each song's MuSe anchors (only with --part test)")
    parser.add_argument("--trial3", type=Path, default=ROOT / "data" / "llm_check_v3_test",
                        help="trial-3 test run, compared with the anchored run")
    parser.add_argument("--dry-run", action="store_true",
                        help="build the requests and print their counts and sizes, without the API")
    args = parser.parse_args()
    if args.anchors and args.part != "test":
        parser.error("--anchors needs --part test (the trial-3 test sample)")
    args.out = args.out or ROOT / "data" / ("llm_check_v3_test_anchors" if args.anchors else "llm_check")
    state_path, sample_path = args.out / "batch.json", args.out / "sample.json"
    results_path = args.out / "results.jsonl"

    if args.dry_run:
        sample = draw_sample(args)
        dry_run(sample, batch_requests(sample, args.effort), args.trial3)
        if state_path.exists():
            print(f"{args.out} already holds a batch: a real run would resume it, not send this one")
        return

    state = json.loads(state_path.read_text()) if state_path.exists() else None
    if state and state.get("anchors", False) != args.anchors:
        raise SystemExit(f"{args.out} holds a run {'with' if state.get('anchors') else 'without'} "
                         "anchors: choose another --out")

    import anthropic                                   # only needed for the real run
    client = anthropic.Anthropic()
    args.out.mkdir(parents=True, exist_ok=True)

    if state:
        batch_id = state["batch_id"]
        sample = pd.read_json(sample_path, orient="records")
        print(f"Resuming batch {batch_id}")
    else:
        sample = draw_sample(args)
        sample.to_json(sample_path, orient="records", force_ascii=False)
        batch = client.messages.batches.create(requests=batch_requests(sample, args.effort))
        batch_id = batch.id
        state_path.write_text(json.dumps({"batch_id": batch_id, "n": len(sample), "seed": args.seed,
                                          "part": args.part, "effort": args.effort, "anchors": args.anchors}))
        print(f"Batch {batch_id} submitted: {len(sample)} songs")

    while (batch := client.messages.batches.retrieve(batch_id)).processing_status != "ended":
        print(f"{batch.processing_status}: {batch.request_counts.processing} requests left")
        time.sleep(60)

    if not results_path.exists():
        rows = _fetch_results(client, batch_id)
        results_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    results = [json.loads(line) for line in results_path.read_text().splitlines()]
    report(sample, results, args.shrink)
    if args.anchors:
        compare_anchors(sample, results, args.trial3, args.db)


if __name__ == "__main__":
    main()

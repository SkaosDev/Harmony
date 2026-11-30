"""E3 (TODO 7.12): song scores from Apple sentence embeddings and the nearest MuSe songs.

Usage: python ml/phase7_embed.py [--db data/muse/muse.sqlite] [--figures | --redraw | --export-app]
Embeds "title — artists — genre" with NLEmbedding (ml/embed_songs.swift, macOS only), then
predicts the energy and positivity of the trial-3 songs of ml/llm_check.py from their k nearest
MuSe songs (cosine-weighted mean). k is chosen on the 1,000 dev songs; the criterion is applied on
the 2,000 test songs, against the LLM answers already stored for them. Settings fixed before the
run: PROJECT.md section 3 (E3). MuSe is public data; only aggregates are printed, and the result
is written once to data/results/phase7-e3.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

import llm_check
from phase7_common import RESULTS, write_proof

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "embed"
DEV = ROOT / "data" / "llm_check_v3_dev_low"
TEST = ROOT / "data" / "llm_check_v3_test"
PROOF = RESULTS / "phase7-e3.json"
KS = (5, 10, 20, 50)
DIMENSIONS = ("energy", "positivity")
GAIN, LOSS = 0.05, 0.02           # spec: beat the LLM by >= +0.05 on one, lose <= 0.02 on the other
_SPACES = re.compile(r"\s+")


def artist_key(match_key: str) -> str:
    """The artist half of a MuSe match key ("title<TAB>artist")."""
    return match_key.split("\t", 1)[1] if "\t" in match_key else ""


def artist_genres(reference: pd.DataFrame) -> dict[str, str]:
    """Most frequent non-empty genre of each artist's reference songs; ties in alphabetical order."""
    rows = reference.assign(artist=reference.match_key.map(artist_key), genre=reference.genre.fillna("").str.strip())
    rows = rows[(rows.genre != "") & (rows.artist != "")]
    counts = rows.groupby(["artist", "genre"]).size().reset_index(name="n")
    counts = counts.sort_values(["artist", "n", "genre"], ascending=[True, False, True])
    return dict(counts.drop_duplicates("artist")[["artist", "genre"]].itertuples(index=False, name=None))


def song_text(title: str, artists: str, genre: str | None) -> str:
    """ "title — artists — genre", on one line; the genre is left out when unknown."""
    parts = [_SPACES.sub(" ", str(p)).strip() for p in (title, artists, genre) if p]
    return " — ".join(p for p in parts if p)


def texts(songs: pd.DataFrame, genres: dict[str, str]) -> list[str]:
    return [song_text(r.title, r.artists, genres.get(artist_key(r.match_key)))
            for r in songs.itertuples()]


def embed(lines: list[str], cache: Path = CACHE) -> np.ndarray:
    """Sentence vectors from ml/embed_songs.swift, cached under data/embed by the texts' hash."""
    digest = hashlib.sha256("\n".join(lines).encode()).hexdigest()[:16]
    vectors = cache / f"{digest}.f32"
    if not vectors.exists():
        cache.mkdir(parents=True, exist_ok=True)
        source = cache / f"{digest}.txt"
        source.write_text("\n".join(lines) + "\n", encoding="utf-8")
        subprocess.run(["swift", str(ROOT / "ml" / "embed_songs.swift"), str(source), str(vectors)], check=True)
    matrix = np.fromfile(vectors, dtype="<f4")
    return matrix.reshape(len(lines), -1)


def neighbours(query: np.ndarray, reference: np.ndarray, kmax: int = max(KS), chunk: int = 512):
    """Indices and cosine similarities of the kmax nearest reference rows, most similar first."""
    def unit(m):
        norm = np.linalg.norm(m, axis=1, keepdims=True)
        return np.divide(m, norm, out=np.zeros_like(m), where=norm > 0)
    q, r = unit(query.astype(np.float32)), unit(reference.astype(np.float32))
    kmax = min(kmax, len(r))
    index = np.empty((len(q), kmax), dtype=np.int64)
    similarity = np.empty((len(q), kmax), dtype=np.float32)
    for start in range(0, len(q), chunk):
        sims = q[start:start + chunk] @ r.T
        top = np.argpartition(-sims, kmax - 1, axis=1)[:, :kmax]
        top_sims = np.take_along_axis(sims, top, axis=1)
        order = np.argsort(-top_sims, axis=1, kind="stable")
        index[start:start + chunk] = np.take_along_axis(top, order, axis=1)
        similarity[start:start + chunk] = np.take_along_axis(top_sims, order, axis=1)
    return index, similarity


def knn_predict(index: np.ndarray, similarity: np.ndarray, values: np.ndarray, k: int) -> np.ndarray:
    """Mean of the k nearest values weighted by max(cos, 0); a plain mean when every weight is 0."""
    weights = np.clip(similarity[:, :k].astype(float), 0, None)
    near = values[index[:, :k]]
    total = weights.sum(axis=1)
    weighted = np.divide((weights * near).sum(axis=1), total, out=near.mean(axis=1), where=total > 0)
    return weighted


def spearman(prediction, truth) -> float:
    return float(pd.Series(prediction).corr(pd.Series(truth), method="spearman"))


def choose_k(index, similarity, reference: pd.DataFrame, dev: pd.DataFrame) -> dict:
    """Per dimension, the k with the best dev Spearman (ties: the smaller k)."""
    chosen = {}
    for dim in DIMENSIONS:
        scores = {k: spearman(knn_predict(index, similarity, reference[dim].to_numpy(), k), dev[dim]) for k in KS}
        best = max(KS, key=lambda k: (round(scores[k], 12), -k))
        chosen[dim] = {"k": best, "dev_spearman": scores}
    return chosen


def metrics(prediction, truth) -> dict:
    prediction, truth = np.asarray(prediction, float), np.asarray(truth, float)
    return {"n": int(len(truth)), "spearman": spearman(prediction, truth),
            "mae": float(np.abs(prediction - truth).mean())}


def evaluate(test: pd.DataFrame, llm: pd.DataFrame, knn: pd.DataFrame, has_artist: np.ndarray) -> dict:
    """Main: the songs the LLM scored, the same for kNN, LLM and their mean. Secondary: all songs,
    with the app's fallbacks (no LLM pair -> 0.5 for the LLM, the kNN alone for the mean)."""
    scored = llm.energy.notna().to_numpy() & llm.positivity.notna().to_numpy()
    result = {"main": {}, "all_songs": {}, "artist_in_reference": {}, "artist_not_in_reference": {}}
    for dim in DIMENSIONS:
        truth, l, n = test[dim].to_numpy(float), llm[dim].to_numpy(float), knn[dim].to_numpy(float)
        variants = {"llm": l, "knn": n, "blend": (l + n) / 2}
        result["main"][dim] = {name: metrics(v[scored], truth[scored]) for name, v in variants.items()}
        fallback = {"llm": np.where(np.isnan(l), 0.5, l), "knn": n, "blend": np.where(np.isnan(l), n, (l + n) / 2)}
        result["all_songs"][dim] = {name: metrics(v, truth) for name, v in fallback.items()}
        for key, mask in (("artist_in_reference", has_artist & scored), ("artist_not_in_reference", ~has_artist & scored)):
            result[key][dim] = {name: metrics(v[mask], truth[mask]) for name, v in variants.items()}
    return result


def decide(main: dict) -> dict:
    """Candidate = kNN or the mean, whichever has the higher mean of its two Spearman; adopted if it
    beats the LLM by >= +0.05 on one dimension without losing more than 0.02 on the other."""
    mean = {name: np.mean([main[d][name]["spearman"] for d in DIMENSIONS]) for name in ("knn", "blend")}
    candidate = max(mean, key=lambda name: mean[name])
    gains = {d: main[d][candidate]["spearman"] - main[d]["llm"]["spearman"] for d in DIMENSIONS}
    energy, positivity = gains["energy"], gains["positivity"]
    adopted = bool((energy >= GAIN and positivity >= -LOSS) or (positivity >= GAIN and energy >= -LOSS))
    return {"candidate": candidate, "gains_over_llm": gains, "adopted": adopted,
            "origin_if_adopted": {"knn": "embed", "blend": "blend"}[candidate]}


def load(db: Path):
    with sqlite3.connect(db) as con:
        muse = pd.read_sql("SELECT title, artists, genre, energy, positivity, match_key FROM songs ORDER BY match_key", con)
    dev = pd.read_json(DEV / "sample.json", orient="records")
    test = pd.read_json(TEST / "sample.json", orient="records")
    results = [json.loads(line) for line in (TEST / "results.jsonl").read_text().splitlines()]
    llm = llm_check.llm_scores(len(test), results)
    return muse, dev, test, llm


def compute(db: Path) -> dict:
    muse, dev, test, llm = load(db)
    held = set(dev.match_key) | set(test.match_key)
    reference = muse[~muse.match_key.isin(held)].reset_index(drop=True)
    genres = artist_genres(reference)
    vectors = embed(texts(reference, genres) + texts(dev, genres) + texts(test, genres))
    ref_v, dev_v, test_v = np.split(vectors, [len(reference), len(reference) + len(dev)])
    zero = int((np.abs(vectors).sum(axis=1) == 0).sum())
    dev_index, dev_sim = neighbours(dev_v, ref_v)
    chosen = choose_k(dev_index, dev_sim, reference, dev)
    test_index, test_sim = neighbours(test_v, ref_v)
    knn = pd.DataFrame({d: knn_predict(test_index, test_sim, reference[d].to_numpy(), chosen[d]["k"]) for d in DIMENSIONS})
    has_artist = test.match_key.map(artist_key).isin(set(reference.match_key.map(artist_key))).to_numpy()
    result = evaluate(test, llm, knn, has_artist)
    result.update({"k": chosen, "decision": decide(result["main"]), "reference_songs": len(reference),
                   "dev_songs": len(dev), "test_songs": len(test), "texts_without_vector": zero,
                   "test_artist_in_reference": int(has_artist.sum()),
                   "llm_scored": int((llm.energy.notna() & llm.positivity.notna()).sum())})
    return result, test, llm, knn


def figure(test: pd.DataFrame, llm: pd.DataFrame, knn: pd.DataFrame, result: dict) -> None:
    import make_figures as mf
    plt = mf.plt
    scored = (llm.energy.notna() & llm.positivity.notna()).to_numpy()
    names = {"llm": "LLM", "knn": "Embeddings (kNN)", "blend": "Mean of both"}
    fig, axes = plt.subplots(2, 3, figsize=(mf.FULL, 4.5))
    for row, dim in enumerate(DIMENSIONS):
        truth = test[dim].to_numpy(float)[scored]
        l, n = llm[dim].to_numpy(float)[scored], knn[dim].to_numpy(float)[scored]
        for col, (name, values) in enumerate({"llm": l, "knn": n, "blend": (l + n) / 2}.items()):
            ax = axes[row, col]
            ax.scatter(truth, values, s=2.5, lw=0, alpha=.35, color=mf.SHARED if name == "llm" else mf.OURS,
                       rasterized=True)
            ax.plot([0, 1], [0, 1], color=mf.INK2, lw=.6, ls=(0, (3, 2)))
            m = result["main"][dim][name]
            ax.set_title(f"{names[name]}: ρ = {m['spearman']:.2f}, MAE {m['mae']:.2f}", fontsize=7.5)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.set_aspect("equal")
            ax.set_xlabel(f"MuSe {dim}")
            if col == 0:
                ax.set_ylabel(f"Predicted {dim}")
    fig.tight_layout()
    mf.save(fig, "e3-embeddings")


APP_VECTORS = ROOT / "app" / "Harmony" / "Resources" / "muse_vectors.f16"
APP_INFO = ROOT / "app" / "Harmony" / "Resources" / "muse_vectors.json"
FIXTURE = ROOT / "ml" / "fixtures" / "embed_cases.json"


def unit_f16(vectors: np.ndarray) -> np.ndarray:
    """Rows scaled to length 1, then stored as Float16 (the app's reference, TODO 7.12)."""
    norm = np.linalg.norm(vectors, axis=1, keepdims=True)
    return np.divide(vectors, norm, out=np.zeros_like(vectors), where=norm > 0).astype("<f2")


def export_app(db: Path) -> dict:
    """The adopted E3 in the app: every MuSe song's vector (match_key order, unit rows, Float16),
    its info file, the Float16 check on dev, and the Swift parity fixture."""
    muse, dev, test, _ = load(db)
    saved = json.loads(PROOF.read_text())
    k = {d: saved["k"][d]["k"] for d in DIMENSIONS}
    genres = artist_genres(muse)
    vectors = embed(texts(muse, genres))
    reference = unit_f16(vectors)
    APP_VECTORS.write_bytes(reference.tobytes())
    keys = "\n".join(muse.match_key)
    info = {"count": len(muse), "dimension": int(vectors.shape[1]), "revision": 1, "order": "match_key",
            "k": k, "keys_sha256": hashlib.sha256(keys.encode()).hexdigest()}
    APP_INFO.write_text(json.dumps(info, indent=2) + "\n")

    # Float16 against the Float32 run, on dev (reference without dev and test, as in the evaluation).
    held = set(dev.match_key) | set(test.match_key)
    sub = muse[~muse.match_key.isin(held)].reset_index(drop=True)
    sub_genres = artist_genres(sub)
    # Same texts and order as compute(), so the evaluation's cache is reused.
    sub_v, dev_v, _ = np.split(embed(texts(sub, sub_genres) + texts(dev, sub_genres) + texts(test, sub_genres)),
                               [len(sub), len(sub) + len(dev)])
    check = {}
    for name, ref in (("float32", sub_v), ("float16", unit_f16(sub_v).astype(np.float32))):
        index, similarity = neighbours(dev_v, ref)
        check[name] = {d: spearman(knn_predict(index, similarity, sub[d].to_numpy(), k[d]), dev[d]) for d in DIMENSIONS}

    # Parity fixture: 40 reference rows, 4 queries as the model returns them, expected predictions.
    rng = np.random.default_rng(406)
    rows = np.sort(rng.choice(len(muse), 40, replace=False))
    queries = vectors[rng.choice(len(muse), 4, replace=False)].astype(np.float32)
    ref = reference[rows].astype(np.float32)
    values = {d: muse[d].to_numpy()[rows] for d in DIMENSIONS}
    # The app's definition: unit query against the stored Float16 rows as they are (not renormalized).
    unit_q = queries / np.linalg.norm(queries, axis=1, keepdims=True)
    sims = (unit_q @ ref.T).astype(np.float32)
    index = np.argsort(-sims, axis=1, kind="stable")
    similarity = np.take_along_axis(sims, index, axis=1)
    expected = [{d: float(knn_predict(index[i:i + 1], similarity[i:i + 1], values[d], k[d])[0]) for d in DIMENSIONS}
                for i in range(len(queries))]
    sample = [song_text(r.title, r.artists, genres.get(artist_key(r.match_key))) for r in muse.iloc[rows[:3]].itertuples()]
    fixture = {"k": k, "reference": ref.tolist(), "energy": values["energy"].tolist(),
               "positivity": values["positivity"].tolist(), "queries": queries.tolist(), "expected": expected,
               "texts": sample, "text_vectors": vectors[rows[:3]].astype(np.float32).tolist()}
    FIXTURE.write_text(json.dumps(fixture) + "\n")
    return {"info": info, "dev_spearman": check, "bytes": APP_VECTORS.stat().st_size}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "data" / "muse" / "muse.sqlite")
    ap.add_argument("--figures", action="store_true", help="also draw docs/figures/e3-embeddings")
    ap.add_argument("--redraw", action="store_true",
                    help="only redraw the figure: recomputes from the cached vectors, checks it against the proof")
    ap.add_argument("--export-app", action="store_true",
                    help="write the app's Float16 MuSe vectors, their info file and the Swift fixture")
    args = ap.parse_args()
    if args.export_app:
        print(json.dumps(export_app(args.db), indent=2))
        return
    if args.redraw:
        result, *rest = compute(args.db)
        saved = json.loads(PROOF.read_text())
        if json.loads(json.dumps(result, default=float))["decision"] != saved["decision"]:
            raise SystemExit("the recomputed result differs from the proof")
        figure(*rest, saved)
        return
    kept = {}

    def run():
        result, *rest = compute(args.db)
        kept["rest"] = rest
        return result

    result = write_proof(PROOF, run)
    print(json.dumps(result, indent=2, default=float))
    if args.figures:
        figure(*kept["rest"], result)


if __name__ == "__main__":
    main()

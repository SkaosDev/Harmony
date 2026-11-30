"""Writes ml/fixtures/anchor_cases.json (TODO 7.15, A3): the anchors `song_anchors` gives library
songs that are not in MuSe, against the whole muse.sqlite the app bundles. The app's
`MuseCatalog.anchors` must give the same ones (`MuseCatalogTests`).

Cases: the first artist (in key order) with 1, 2, 3, 4, 5 and 8 MuSe songs, the artist with the most
songs, an artist whose MuSe name holds an apostrophe, a first artist followed by a feat. marker, a second
artist that must not count, an artist MuSe does not know and one whose key is empty.

    python ml/make_anchor_cases.py
"""

import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ml"))

from llm_check import song_anchors          # noqa: E402
from normalize import match_key             # noqa: E402
from phase7_embed import artist_key         # noqa: E402

DB = ROOT / "app" / "Harmony" / "Resources" / "muse.sqlite"
OUT = ROOT / "ml" / "fixtures" / "anchor_cases.json"
TITLE = "Harmony anchor case"


def main():
    with sqlite3.connect(DB) as con:
        songs = pd.read_sql("SELECT title, artists, energy, positivity, match_key FROM songs ORDER BY match_key", con)
    songs["artist"] = songs.match_key.map(artist_key)
    counts = songs[songs.artist != ""].groupby("artist").size().sort_index()
    first_text = songs.drop_duplicates("artist").set_index("artist").artists

    picked = [counts[counts == n].index[0] for n in (1, 2, 3, 4, 5, 8)]
    picked.append(counts.idxmax())
    picked.append(next(key for key in counts.index if "'" in first_text[key] and counts[key] >= 4))
    artists = [[first_text[key]] for key in picked]
    artists.append([first_text[picked[3]] + " feat. Somebody Else"])
    artists.append(["Nobody Known At All 406", first_text[picked[-1]]])
    artists.append(["!!!"])

    cases = pd.DataFrame({
        "title": [f"{TITLE} {i + 1}" for i in range(len(artists))],
        "artists": artists,
    })
    cases["match_key"] = [match_key(title, names[0]) for title, names in zip(cases.title, cases.artists)]
    assert not cases.match_key.isin(set(songs.match_key)).any(), "a case title is in MuSe"
    anchors = song_anchors(cases, songs.drop(columns="artist"))
    assert all(len(a["title"]) <= 200 and len(a["artist"]) <= 100 for rows in anchors for a in rows)
    out = {
        "source": "ml/make_anchor_cases.py (song_anchors of ml/llm_check.py on app/Harmony/Resources/muse.sqlite)",
        "cases": [{"title": t, "artists": names, "anchors": rows}
                  for t, names, rows in zip(cases.title, cases.artists, anchors)],
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(f"{OUT.relative_to(ROOT)}: {len(cases)} cases, anchors per case {[len(rows) for rows in anchors]}")


if __name__ == "__main__":
    main()

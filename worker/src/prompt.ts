// The LLM request, shared with ml/llm_check.py (TODO 2.29): same prompt file, same settings,
// same message format and same parsing rules (cases in ml/fixtures/score_cases.json).
import config from "../../ml/prompts/score_config.json";
import prompt from "../../ml/prompts/score.txt";
import anchorPrompt from "../../ml/prompts/score_anchors.txt";
import type { Anchor, Song } from "./validate";

export { anchorPrompt, config, prompt };

export interface Score {
  energy: number;
  positivity: number;
}

const clean = (text: string) => text.replace(/[\x00-\x1f\x7f]+/g, " ");

// 0..1 to an integer 0-100, half up (as _percent in ml/llm_check.py).
const percent = (value: number) => Math.round(value * 100);

const anchorLine = (anchor: Anchor) =>
  `  ref\t${clean(anchor.title)}\t${clean(anchor.artist)}\te=${percent(anchor.energy)}\tp=${percent(anchor.positivity)}`;

/** One line per song: index, title, artists (control characters become a space), then one
 * indented ref line per anchor of the song (TODO 7.15). */
export function userMessage(songs: Song[]): string {
  return songs
    .map((song, i) => {
      const line = `${i}\t${clean(song.title)}\t${song.artists.map(clean).join(", ")}`;
      return [line, ...(song.anchors ?? []).map(anchorLine)].join("\n");
    })
    .join("\n");
}

/** The shared prompt, plus the paragraph on ref lines when at least one song has an anchor. */
export function systemPrompt(songs: Song[]): string {
  return songs.some((song) => (song.anchors ?? []).length > 0) ? prompt + anchorPrompt : prompt;
}

const isScore = (value: unknown): value is number =>
  Number.isInteger(value) && (value as number) >= 0 && (value as number) <= 100;

const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);

/** Energy and positivity in 0..1 per song, or null when the answer has no single valid item. */
export function parseScores(text: string, count: number): (Score | null)[] {
  let items: unknown;
  try {
    items = (JSON.parse(text) as { s?: unknown })?.s;
  } catch {
    return Array(count).fill(null);
  }
  if (!Array.isArray(items)) return Array(count).fill(null);
  const found = new Map<number, Record<string, unknown>[]>();
  for (const item of items) {
    const i = isObject(item) ? item.i : undefined;
    if (typeof i === "number" && Number.isInteger(i) && i >= 0 && i < count) {
      found.set(i, [...(found.get(i) ?? []), item as Record<string, unknown>]);
    }
  }
  return Array.from({ length: count }, (_, i) => {
    const matches = found.get(i) ?? [];
    const item = matches[0] ?? {};
    const exactKeys = Object.keys(item).sort().join(",") === "e,i,p";
    return matches.length === 1 && exactKeys && isScore(item.e) && isScore(item.p)
      ? { energy: item.e / 100, positivity: item.p / 100 }
      : null;
  });
}

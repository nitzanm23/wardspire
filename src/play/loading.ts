/**
 * WardSpire: what the start-up screen says at each stage, and how far along the bar is.
 *
 * Within the starting bar, each stage owns a share sized by how long it usually takes, so the
 * bar moves at a steady pace instead of jumping at the end. The words for each stage are in
 * src/i18n/play.ts, in English and Hebrew.
 */

import type { Lang } from "../i18n/lang";
import { PLAY } from "../i18n/play";

export type Stage =
  "download" | "downloaded" | "python" | "pygame" | "game" | "ready";

/**
 * Two bars, one after the other. The first fills as the files download, and stays full
 * until the player presses Enter the spire. The second fills as Python, pygame, and the game
 * start, and the game appears once it is full.
 */
const STAGES: Record<Stage, { from: number; to: number }> = {
  download: { from: 0, to: 1 },
  downloaded: { from: 1, to: 1 },
  python: { from: 0, to: 0.6 },
  pygame: { from: 0.6, to: 0.85 },
  game: { from: 0.85, to: 1 },
  ready: { from: 1, to: 1 },
};

/** The label and the bar's value, from 0 to 1, for a stage that is a share done. */
export function readProgress(
  stage: Stage,
  done = 0,
  lang: Lang = "en",
): { label: string; value: number } {
  const { from, to } = STAGES[stage];
  const share = Math.min(1, Math.max(0, done));
  return { label: PLAY[lang].stages[stage], value: from + (to - from) * share };
}

/** A size in bytes as whole megabytes, such as "12 MB". */
export function megabytes(bytes: number): string {
  return `${Math.max(1, Math.round(bytes / 1_000_000))} MB`;
}

/**
 * The media query for a device with only a touch screen, where no keyboard is likely. A laptop
 * with a touch screen can still hover, and keeps the keyboard layout. play.css uses the same
 * query for the layout with touch controls.
 */
export const TOUCH_ONLY = "(pointer: coarse) and (hover: none)";

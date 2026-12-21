/**
 * WardSpire: what the start-up screen says at each stage, and how far along the bar is.
 *
 * Within the starting bar, each stage owns a share sized by how long it usually takes, so the
 * bar moves at a steady pace instead of jumping at the end.
 */

export type Stage =
  "download" | "downloaded" | "python" | "pygame" | "game" | "ready";

/**
 * Two bars, one after the other. The first fills as the files download, and stays full
 * until the player presses Enter the spire. The second fills as Python, pygame and the game
 * start, and the game appears once it is full.
 */
const STAGES: Record<Stage, { label: string; from: number; to: number }> = {
  download: { label: "Downloading the game", from: 0, to: 1 },
  downloaded: { label: "Downloaded. Enter when you're ready", from: 1, to: 1 },
  python: { label: "Starting Python", from: 0, to: 0.6 },
  pygame: { label: "Starting pygame", from: 0.6, to: 0.85 },
  game: { label: "Opening the spire", from: 0.85, to: 1 },
  ready: { label: "Ready", from: 1, to: 1 },
};

/** The label and the bar's value, from 0 to 1, for a stage that is a share done */
export function readProgress(
  stage: Stage,
  done = 0,
): { label: string; value: number } {
  const { label, from, to } = STAGES[stage];
  const share = Math.min(1, Math.max(0, done));
  return { label, value: from + (to - from) * share };
}

/** A size in bytes as whole megabytes, such as "12 MB" */
export function megabytes(bytes: number): string {
  return `${Math.max(1, Math.round(bytes / 1_000_000))} MB`;
}

/**
 * The media query for a device with only a touch screen, where no keyboard is likely. A laptop
 * with a touch screen can still hover, and keeps the keyboard layout. play.css uses the same
 * query for the layout with touch controls.
 */
export const TOUCH_ONLY = "(pointer: coarse) and (hover: none)";

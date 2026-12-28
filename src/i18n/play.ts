/**
 * WardSpire: the game page's own words, in English and Hebrew.
 *
 * Everything inside the game is drawn by the Python game, in its own words (words.py). The page
 * around it has only a few: the start-up screen, the key line above the canvas, the full screen
 * button and the touch controls. The page shows them in the game's language, and changes them
 * when the player picks another language in the game.
 */

import type { Lang } from "./lang";
import type { Stage } from "../play/loading";

export interface PlayMessages {
  title: string;
  stages: Record<Stage, string>;
  /** The first visit's note, with the download's size. */
  note(size: string): string;
  start: string;
  failed: string;
  /** The key line above the canvas, as HTML with each key in a <kbd>. */
  keys: string;
  fullscreen: string;
  canvas: string;
  touch: Record<"jump" | "attack" | "special" | "dash" | "pause", string>;
  rotate: string;
}

const kbd = (key: string) => `<kbd>${key}</kbd>`;

export const PLAY: Record<Lang, PlayMessages> = {
  en: {
    title: "WardSpire | Play in the Browser",
    stages: {
      download: "Downloading the game",
      downloaded: "Downloaded. Enter when you're ready",
      python: "Starting Python",
      pygame: "Starting pygame",
      game: "Opening the spire",
      ready: "Ready",
    },
    note: (size) =>
      `The first visit downloads ${size}, and the wardens' art follows while you climb. Your browser keeps it for next time.`,
    start: "Enter the spire",
    failed: "WardSpire could not start. Reload the page to try again.",
    keys: `Move ${kbd("A")}${kbd("D")}, jump ${kbd("Space")}, attack ${kbd("J")}, special ${kbd("K")}, dash ${kbd("L")}, pause ${kbd("Esc")}`,
    fullscreen: "Full screen",
    canvas: "WardSpire, the game",
    touch: {
      jump: "Jump",
      attack: "Attack",
      special: "Special",
      dash: "Dash",
      pause: "Pause",
    },
    rotate: "Turn your device sideways to play WardSpire.",
  },
  he: {
    title: "WardSpire | משחקים בדפדפן",
    stages: {
      download: "מוריד את המשחק",
      downloaded: "ההורדה הסתיימה. היכנסו כשתהיו מוכנים",
      python: "מפעיל את Python",
      pygame: "מפעיל את pygame",
      game: "פותח את הצריח",
      ready: "מוכן",
    },
    note: (size) =>
      `הביקור הראשון מוריד \u2066${size}\u2069, והציורים של השומרים מגיעים בזמן שאתם מטפסים. הדפדפן שומר את הכול לפעם הבאה.`,
    start: "כניסה לצריח",
    failed: "WardSpire לא הצליח לעלות. טענו את הדף מחדש כדי לנסות שוב.",
    keys: `תנועה ${kbd("A")}${kbd("D")}, קפיצה ${kbd("Space")}, התקפה ${kbd("J")}, מיוחד ${kbd("K")}, זינוק ${kbd("L")}, השהיה ${kbd("Esc")}`,
    fullscreen: "מסך מלא",
    canvas: "WardSpire, המשחק",
    touch: {
      jump: "קפיצה",
      attack: "התקפה",
      special: "מיוחד",
      dash: "זינוק",
      pause: "השהיה",
    },
    rotate: "סובבו את המכשיר לרוחב כדי לשחק ב־WardSpire.",
  },
};

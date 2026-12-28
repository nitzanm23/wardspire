/**
 * WardSpire: the game page in the game's language.
 *
 * The page picks a language as it loads (src/i18n/lang.ts) and writes its own few words in it,
 * right to left for Hebrew. The Python game calls window.wardspireLanguage when the player
 * picks another language in its Settings (python/src/wardspire/web.py), and the page follows.
 * The canvas and the touch controls keep their places: the game draws its own mirrored menus,
 * and the stick stays under the left thumb.
 */

import type { Lang } from "../i18n/lang";
import { PLAY, type PlayMessages } from "../i18n/play";

/** The words shown now, for the parts of main.ts that write as they go. */
let current: PlayMessages = PLAY.en;

/** The words shown now. */
export const words = (): PlayMessages => current;

/** Writes the page's words in a language, and sets its direction. */
export function applyPlayLanguage(doc: Document, lang: Lang): void {
  current = PLAY[lang];
  doc.documentElement.lang = lang;
  doc.documentElement.dir = lang === "he" ? "rtl" : "ltr";
  doc.title = current.title;
  const set = (selector: string, text: string) => {
    const node = doc.querySelector<HTMLElement>(selector);
    if (node) node.textContent = text;
  };
  set("[data-start]", current.start);
  set("[data-fullscreen]", current.fullscreen);
  set("[data-rotate]", current.rotate);
  set("[data-pause]", current.touch.pause);
  const keys = doc.querySelector<HTMLElement>("[data-keys]");
  if (keys) keys.innerHTML = current.keys;
  doc.querySelector("#canvas")?.setAttribute("aria-label", current.canvas);
  // Home is the product page in the same language.
  doc
    .querySelector(".play-home")
    ?.setAttribute("href", lang === "he" ? "../he/" : "../");
  for (const pad of doc.querySelectorAll<HTMLElement>("[data-hold]")) {
    const action = pad.dataset.hold as keyof PlayMessages["touch"];
    if (action in current.touch) pad.textContent = current.touch[action];
  }
}

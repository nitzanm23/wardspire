/**
 * WardSpire: the language machinery the product page and the game page share.
 *
 * The product page is in English at / and in Hebrew at /he/, both built from index.html, so a
 * page's language is its <html lang>. The game page is one page for both languages: it picks
 * one as it loads (playLanguage), shows its own few words in it, and hands it to the Python
 * game, which writes every screen in it. The game saves a language picked in its Settings with
 * its settings, and also under LANG_KEY, which the product page's first visit script reads.
 */

export type Lang = "en" | "he";

/** Where a language picked on the product page or in the game is kept. */
export const LANG_KEY = "wardspire:lang:v1";
/** The game's own settings, saved by the Python game (records.py), with their language. */
export const SETTINGS_KEY = "wardspire:settings:v1";

/** Whether a value is one of the two languages. */
export const isLang = (value: unknown): value is Lang =>
  value === "en" || value === "he";

/** The language a page is written in, read from its <html lang>. */
export const pageLang = (doc: Document): Lang =>
  doc.documentElement.lang === "he" ? "he" : "en";

/** Hebrew for a browser whose first language is Hebrew ("he", or the old code "iw"). */
export const browserLang = (languages: readonly string[]): Lang =>
  /^(he|iw)\b/i.test(languages[0] ?? "") ? "he" : "en";

/** Reads a key, or null where storage is blocked. */
function read(storage: Pick<Storage, "getItem"> | null, key: string) {
  try {
    return storage?.getItem(key) ?? null;
  } catch {
    return null;
  }
}

/**
 * The language the game opens in: a ?lang= in the page's address first (the Hebrew product
 * page's links carry ?lang=he), then the language picked in the game's Settings, then one
 * picked on the product page, then the browser's first language. asked says the address
 * chose it, which the game saves as the player's pick.
 */
export function playLanguage(
  search: string,
  storage: Pick<Storage, "getItem"> | null,
  languages: readonly string[],
): { lang: Lang; asked: boolean } {
  const asked = new URLSearchParams(search).get("lang");
  if (isLang(asked)) return { lang: asked, asked: true };
  let setting: unknown = null;
  try {
    setting = (
      JSON.parse(read(storage, SETTINGS_KEY) ?? "{}") as { language?: unknown }
    ).language;
  } catch {
    // Damaged settings: the game itself falls back to its defaults too.
  }
  if (isLang(setting)) return { lang: setting, asked: false };
  const picked = read(storage, LANG_KEY);
  return {
    lang: isLang(picked) ? picked : browserLang(languages),
    asked: false,
  };
}

/** Stores a picked language. Fails quietly where storage is blocked. */
export function rememberLanguage(
  storage: Pick<Storage, "setItem"> | null,
  lang: Lang,
): void {
  try {
    storage?.setItem(LANG_KEY, lang);
  } catch {
    // Blocked: the pick lasts until the page closes.
  }
}

/** The browser's localStorage, or null where reading it throws (storage blocked). */
export function browserStorage(): Storage | null {
  try {
    return globalThis.localStorage ?? null;
  } catch {
    return null;
  }
}

/** Remembers the language of any language link the visitor follows. */
export function rememberLanguagePicks(
  doc: Document,
  storage: Pick<Storage, "setItem"> | null,
): void {
  doc.addEventListener("click", (event) => {
    const link = (event.target as Element | null)?.closest<HTMLAnchorElement>(
      "a[data-lang]",
    );
    const lang = link?.dataset.lang;
    if (isLang(lang)) rememberLanguage(storage, lang);
  });
}

/**
 * WardSpire: language tests.
 *
 * The Hebrew product page built from index.html and the strings behind it, the first visit
 * script, how the game page picks its language, and its words in both languages. The game's
 * own Hebrew is tested in Python (python/tests/test_hebrew.py).
 */

import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { describe, expect, it } from "vitest";
import {
  localizePage,
  preloadFonts,
  stripMarkers,
} from "../scripts/hebrew-page";
import {
  LANG_KEY,
  SETTINGS_KEY,
  browserLang,
  playLanguage,
} from "../src/i18n/lang";
import { PAGE_HE } from "../src/i18n/page-he";
import { PLAY, type PlayMessages } from "../src/i18n/play";
import { SITE } from "../src/i18n/site";
import { readProgress } from "../src/play/loading";

const source = readFileSync("index.html", "utf8");
const hebrew = localizePage(source, PAGE_HE);
const marker = /\sdata-(?:i18n(?:-attr)?="|en-only[\s=>])/;

/** Every key the page asks for, from data-i18n and data-i18n-attr. */
function pageKeys(html: string): Set<string> {
  const keys = new Set<string>();
  for (const [, key] of html.matchAll(/data-i18n="([^"]+)"/g)) keys.add(key!);
  for (const [, pairs] of html.matchAll(/data-i18n-attr="([^"]+)"/g))
    for (const pair of pairs!.split(",")) keys.add(pair.split(":")[1]!.trim());
  return keys;
}

describe("the Hebrew product page", () => {
  it("has Hebrew for every key the page uses, and no leftover keys", () => {
    expect([...pageKeys(source)].sort()).toEqual(Object.keys(PAGE_HE).sort());
  });

  it("is right to left, with a Hebrew title of up to 60 characters", () => {
    expect(hebrew).toMatch(/<html[^>]*lang="he"[^>]*dir="rtl"/);
    const title = hebrew.match(/<title>([^<]+)<\/title>/)![1]!;
    expect(title).toBe(PAGE_HE["meta.title"]);
    expect(title.length).toBeLessThanOrEqual(60);
    expect(hebrew).toContain(`content="${title}"`);
  });

  it("names itself as the Hebrew page and keeps both alternates", () => {
    expect(hebrew).toContain(
      '<link rel="canonical" href="https://nitzanm23.github.io/wardspire/he/">',
    );
    expect(hebrew).toContain('content="he_IL"');
    for (const page of [source, hebrew]) {
      expect(page).toMatch(
        /hreflang="en"\s+href="https:\/\/nitzanm23.github.io\/wardspire\/"/,
      );
      expect(page).toMatch(
        /hreflang="he"\s+href="https:\/\/nitzanm23.github.io\/wardspire\/he\/"/,
      );
    }
  });

  it("points relative links one folder up, and opens the game in Hebrew", () => {
    expect(hebrew).toContain('href="../favicon.svg"');
    expect(hebrew).toContain('srcset="../brand/mark.svg"');
    expect(hebrew).toMatch(/class="brand" href="\.\/"/);
    expect(hebrew).not.toMatch(/href="(\.\.\/)?play\/"/);
    expect(hebrew.match(/href="\.\.\/play\/\?lang=he"/g)).toHaveLength(3);
  });

  it("keeps the download links, which the release workflow fills", () => {
    const links = (html: string) =>
      [...html.matchAll(/href="(https:\/\/github\.com[^"]+download[^"]+)"/g)]
        .map((m) => m[1])
        .sort();
    expect(links(hebrew)).toEqual(links(source));
  });

  it("links back to English, and leaves out the first visit script", () => {
    expect(hebrew).toMatch(
      /<a class="lang-switch" href="\.\.\/" hreflang="en" lang="en" data-lang="en">English<\/a>/,
    );
    expect(hebrew).not.toContain(LANG_KEY);
    expect(source).toContain(LANG_KEY);
  });

  it("leaves no translation markers on either page", () => {
    expect(source).toMatch(marker);
    expect(hebrew).not.toMatch(marker);
    expect(stripMarkers(source)).not.toMatch(marker);
  });
});

describe("the first visit script", () => {
  const script = source.match(/<script data-en-only>([\s\S]*?)<\/script>/)![1]!;

  function visit(languages: string[], stored: string | null) {
    let sentTo: string | null = null;
    runInNewContext(script, {
      localStorage: {
        getItem: (key: string) => (key === LANG_KEY ? stored : null),
      },
      navigator: { languages, language: languages[0] },
      location: {
        search: "",
        hash: "#download",
        replace: (url: string) => (sentTo = url),
      },
    });
    return sentTo;
  }

  it("sends a browser set to Hebrew to the Hebrew page, unless English was picked", () => {
    expect(visit(["he-IL"], null)).toBe("he/#download");
    expect(visit(["en-US", "he"], null)).toBeNull();
    expect(visit(["he-IL"], "en")).toBeNull();
    expect(visit(["en-GB"], "he")).toBe("he/#download");
  });
});

describe("the game page's language", () => {
  const store = (values: Record<string, string>) => ({
    getItem: (key: string) => values[key] ?? null,
  });

  it("follows the address, then the game's setting, then the product page, then the browser", () => {
    const settings = (language: string) =>
      JSON.stringify({ volume: 0.8, language });
    expect(
      playLanguage("?lang=he", store({ [SETTINGS_KEY]: settings("en") }), [
        "en",
      ]),
    ).toEqual({ lang: "he", asked: true });
    expect(
      playLanguage("", store({ [SETTINGS_KEY]: settings("he") }), ["en"]),
    ).toEqual({ lang: "he", asked: false });
    expect(
      playLanguage(
        "",
        store({ [SETTINGS_KEY]: settings("auto"), [LANG_KEY]: "he" }),
        ["en-US"],
      ).lang,
    ).toBe("he");
    expect(playLanguage("", store({}), ["he-IL"]).lang).toBe("he");
    expect(
      playLanguage("?lang=fr", store({ [LANG_KEY]: "xx" }), ["fr"]),
    ).toEqual({ lang: "en", asked: false });
  });

  it("falls back to the browser when storage throws or the settings are damaged", () => {
    const blocked = {
      getItem: () => {
        throw new Error("SecurityError");
      },
    };
    expect(playLanguage("", blocked, ["iw"]).lang).toBe("he");
    expect(
      playLanguage("", store({ [SETTINGS_KEY]: "{not json" }), ["he"]).lang,
    ).toBe("he");
    expect(browserLang([])).toBe("en");
  });
});

describe("the game page's words", () => {
  /** Every string a catalog makes, calling each function with a sample value. */
  function everyString(messages: PlayMessages): string[] {
    const out: string[] = [];
    const walk = (value: unknown): void => {
      if (typeof value === "string") out.push(value);
      else if (typeof value === "function") out.push(String(value("21 MB")));
      else if (value && typeof value === "object")
        Object.values(value).forEach(walk);
    };
    walk(messages);
    return out;
  }

  it("writes every word in both languages without a gap", () => {
    for (const messages of Object.values(PLAY))
      for (const text of everyString(messages)) {
        expect(text).not.toMatch(/undefined|NaN|\[object/);
        expect(text.trim()).not.toBe("");
      }
  });

  it("names the same keys in the key line in both languages", () => {
    const keys = (html: string) =>
      [...html.matchAll(/<kbd>([^<]+)<\/kbd>/g)].map((m) => m[1]);
    expect(keys(PLAY.he.keys)).toEqual(keys(PLAY.en.keys));
  });

  it("labels the loader in the page's language", () => {
    expect(readProgress("python", 0, "he").label).toBe("מפעיל את Python");
    expect(readProgress("python").label).toBe("Starting Python");
  });

  it("writes the product page's download button in both languages", () => {
    expect(SITE.he.mac.label).toBe("להורדה ל־Mac");
    expect(SITE.en.windows.label).toBe("Download for Windows");
  });
});

describe("the font preloads", () => {
  const css = [
    "@font-face{font-family:Display;font-style:normal;src:url(/x/assets/display-latin-wght-normal-a1.woff2) format('woff2-variations')}",
    "@font-face{font-family:Display;font-style:normal;src:url(/x/assets/display-latin-ext-wght-normal-a2.woff2) format('woff2-variations')}",
    "@font-face{font-family:Hebrew;font-style:normal;src:url(/x/assets/hebrew-hebrew-wght-normal-a3.woff2) format('woff2-variations')}",
    "@font-face{font-family:Hebrew;font-style:normal;src:url(/x/assets/hebrew-latin-wght-normal-a4.woff2) format('woff2-variations')}",
    ':root{--font:"Display","Hebrew",system-ui}body{font-family:var(--font)}',
  ].join("");
  const bundle = {
    "assets/site-a5.css": {
      type: "asset",
      fileName: "assets/site-a5.css",
      source: css,
    },
  } as unknown as Parameters<typeof preloadFonts>[1];
  const html =
    '<head><link rel="stylesheet" crossorigin href="/x/assets/site-a5.css"></head>';
  const preloaded = (page: string) =>
    [...page.matchAll(/rel="preload" href="([^"]+)"/g)].map(([, href]) => href);

  it("preloads the Latin file of the family that leads the stack, ahead of the styles", () => {
    const page = preloadFonts(html, bundle, false);
    expect(preloaded(page)).toEqual([
      "/x/assets/display-latin-wght-normal-a1.woff2",
    ]);
    expect(page.indexOf("preload")).toBeLessThan(page.indexOf("stylesheet"));
  });

  it("adds the Hebrew files on the Hebrew page", () => {
    expect(preloaded(preloadFonts(html, bundle, true))).toEqual([
      "/x/assets/display-latin-wght-normal-a1.woff2",
      "/x/assets/hebrew-hebrew-wght-normal-a3.woff2",
    ]);
  });

  it("leaves a page with no built styles as it is", () => {
    expect(preloadFonts("<head></head>", bundle, true)).toBe("<head></head>");
  });
});

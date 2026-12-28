/**
 * WardSpire: the Hebrew page, made from index.html.
 *
 * index.html is the only page source. An element whose text is translated carries data-i18n with
 * a key, and an element with translated attributes carries data-i18n-attr, such as
 * "content:meta.title" (several pairs joined by commas). localizePage fills those in from the
 * Hebrew strings, sets the page right to left, points its relative links one folder up (the page
 * lives in he/), and drops the elements marked data-en-only. A missing key fails the build.
 *
 * The Vite plugin serves the Hebrew page at /he/ in development, and after a build writes it to
 * dist/he/index.html, made from the built English page so it shares its scripts and styles. Both
 * pages lose the data-i18n markers on the way out, and every built page preloads the font files its
 * first paint needs (preloadFonts).
 */

import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { Window } from "happy-dom";
import type { Plugin, Rollup } from "vite";

export type PageStrings = Record<string, string>;

/** Removes the translation markers, which only the build reads. */
export const stripMarkers = (html: string): string =>
  html
    .replace(/\s+data-i18n(?:-attr)?="[^"]*"/g, "")
    .replace(/\s+data-en-only(?:="")?(?=\s*>)/g, "");

/** Attributes that carry no value, which the parser writes back as name="". */
const BARE = [
  "async",
  "checked",
  "crossorigin",
  "data-menu",
  "data-year",
  "defer",
  "disabled",
  "hidden",
  "muted",
  "open",
  "playsinline",
  "required",
  "reversed",
  "selected",
];

/** Writes the parsed page back the way the source is written: bare flags, no trailing spaces. */
const tidy = (html: string): string =>
  html
    .replace(new RegExp(`\\s(${BARE.join("|")})=""`, "g"), " $1")
    .replace(/[ \t]+$/gm, "");

/** A relative URL as seen from one folder down, for the page in he/. */
function upOneFolder(url: string): string {
  if (url === "./") return url; // the home link stays on the Hebrew home page
  return url.startsWith("./") ? `../${url.slice(2)}` : url;
}

/** The Hebrew page: index.html with the Hebrew strings in place and the layout right to left. */
export function localizePage(html: string, strings: PageStrings): string {
  const window = new Window({
    settings: {
      disableJavaScriptEvaluation: true,
      disableJavaScriptFileLoading: true,
      disableCSSFileLoading: true,
      disableIframePageLoading: true,
    },
  });
  try {
    const doc = new window.DOMParser().parseFromString(html, "text/html");
    const missing = new Set<string>();
    const text = (key: string): string => {
      const value = strings[key];
      if (value === undefined) missing.add(key);
      return value ?? "";
    };

    for (const element of doc.querySelectorAll("[data-en-only]"))
      element.remove();

    for (const element of doc.querySelectorAll("[href], [src], [srcset]")) {
      for (const name of ["href", "src"]) {
        const value = element.getAttribute(name);
        if (value) element.setAttribute(name, upOneFolder(value));
      }
      const srcset = element.getAttribute("srcset");
      if (srcset)
        element.setAttribute(
          "srcset",
          srcset.replace(/(^|,\s*)\.\//g, "$1../"),
        );
    }

    for (const element of doc.querySelectorAll("[data-i18n]"))
      element.innerHTML = text(element.getAttribute("data-i18n") ?? "");

    // After the links above, so a translated href is used as written.
    for (const element of doc.querySelectorAll("[data-i18n-attr]"))
      for (const pair of (element.getAttribute("data-i18n-attr") ?? "").split(
        ",",
      )) {
        const [name, key] = pair.split(":").map((part) => part.trim());
        if (name && key) element.setAttribute(name, text(key));
      }

    if (missing.size)
      throw new Error(
        `The Hebrew page has no text for: ${[...missing].join(", ")}`,
      );

    doc.documentElement.setAttribute("lang", "he");
    doc.documentElement.setAttribute("dir", "rtl");
    return tidy(
      stripMarkers(`<!doctype html>\n${doc.documentElement.outerHTML}\n`),
    );
  } finally {
    void window.happyDOM.close();
  }
}

/** Reads a style sheet out of the build's output, if the page links one Vite built. */
function sheetSource(href: string, bundle: Rollup.OutputBundle): string | null {
  const sheet = Object.values(bundle).find(
    (file) => file.type === "asset" && href.endsWith(`/${file.fileName}`),
  );
  if (sheet?.type !== "asset") return null;
  return typeof sheet.source === "string"
    ? sheet.source
    : new TextDecoder().decode(sheet.source);
}

/**
 * Preloads the font files the first paint needs, so text is set in its own font from the start
 * instead of reflowing when a font arrives. Those are the Latin files of the families that lead a
 * font stack, which carry the spaces and punctuation even in Hebrew text, and on the Hebrew page
 * every Hebrew file.
 * @param html a finished page
 * @param bundle the build's output, which holds the style sheets the page links
 * @param hebrew whether the page is the Hebrew one
 */
export function preloadFonts(
  html: string,
  bundle: Rollup.OutputBundle,
  hebrew: boolean,
): string {
  const links: string[] = [];
  const sheets = html.matchAll(/<link rel="stylesheet"[^>]*\shref="([^"]+)"/g);
  for (const [, href = ""] of sheets) {
    const css = sheetSource(href, bundle);
    if (css === null) continue;
    const faces = css.match(/@font-face\s*\{[^}]*\}/g) ?? [];
    const rules = css.replace(/@font-face\s*\{[^}]*\}/g, "");
    const leading = new Set(
      [...rules.matchAll(/(?:font-family|--font[\w-]*)\s*:\s*([^;,}]+)/g)].map(
        ([, family = ""]) => family.trim().replace(/^["']|["']$/g, ""),
      ),
    );
    const folder = href.replace(/[^/]*$/, "");
    for (const face of faces) {
      if (/font-style\s*:\s*italic/.test(face)) continue;
      const family = /font-family\s*:\s*([^;}]+)/.exec(face)?.[1]?.trim();
      const file = /url\(["']?([^)"']+\.woff2)/.exec(face)?.[1];
      if (!family || !file) continue;
      const latin = /-latin-(?!ext)/.test(file);
      const wanted =
        (hebrew && file.includes("-hebrew-")) ||
        (latin && leading.has(family.replace(/^["']|["']$/g, "")));
      const href = `${folder}${file.replace(/^.*\//, "")}`;
      const link = `<link rel="preload" href="${href}" as="font" type="font/woff2" crossorigin>`;
      if (wanted && !links.includes(link)) links.push(link);
    }
  }
  if (links.length === 0) return html;
  return html.replace(
    /<link rel="stylesheet"/,
    `${links.join("\n")}\n<link rel="stylesheet"`,
  );
}

/**
 * Builds and serves the Hebrew page next to the English one.
 * @param page the English page's path in the build, as Vite names it
 */
export function hebrewPage(strings: PageStrings, page = "/index.html"): Plugin {
  let outDir = "dist";
  let built: string | null = null;

  return {
    name: "hebrew-page",

    configResolved(config) {
      outDir = resolve(config.root, config.build.outDir);
    },

    configureServer(server) {
      server.middlewares.use(async (request, response, next) => {
        const path = request.url?.split(/[?#]/)[0];
        const base = server.config.base;
        if (path !== `${base}he/` && path !== `${base}he/index.html`)
          return next();
        try {
          const source = await readFile(
            join(server.config.root, "index.html"),
            "utf8",
          );
          const html = await server.transformIndexHtml(
            path,
            localizePage(source, strings),
          );
          response.setHeader("Content-Type", "text/html; charset=utf-8");
          response.end(html);
        } catch (error) {
          next(error);
        }
      });
    },

    transformIndexHtml: {
      order: "post",
      handler(html, context) {
        const bundle = context.bundle;
        // In a build this is the finished English page, with its hashed scripts and styles.
        if (
          bundle &&
          context.path === page &&
          !/<html[^>]*\slang="he"/.test(html)
        )
          built = localizePage(preloadFonts(html, bundle, true), strings);
        return bundle
          ? preloadFonts(stripMarkers(html), bundle, false)
          : stripMarkers(html);
      },
    },

    async writeBundle() {
      if (!built) return;
      await mkdir(join(outDir, "he"), { recursive: true });
      await writeFile(join(outDir, "he", "index.html"), built);
    },
  };
}

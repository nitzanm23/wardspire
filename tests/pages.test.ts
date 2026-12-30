// @vitest-environment happy-dom
/**
 * WardSpire: page tests.
 *
 * The two pages' heads, the product page's links, wardens, heroes and footer, the files every
 * site carries, and the version that three files repeat.
 */

import { existsSync, readFileSync, readdirSync } from "node:fs";
import { describe, expect, it } from "vitest";

// The names the game itself uses (python/src/wardspire/catalog.py), in its order.
const catalog = readFileSync("python/src/wardspire/catalog.py", "utf8");
const WARDENS = [...catalog.matchAll(/Warden\(\s*"([^"]+)"/g)].map((m) => m[1]);
const HEROES = [...catalog.matchAll(/Hero\(\s*"([^"]+)"/g)].map((m) => m[1]);

const parse = (file: string) =>
  new DOMParser().parseFromString(readFileSync(file, "utf8"), "text/html");

const pages = {
  site: { file: "index.html", url: "https://nitzanm23.github.io/wardspire/" },
  play: {
    file: "play/index.html",
    url: "https://nitzanm23.github.io/wardspire/play/",
  },
};

describe.each(Object.entries(pages))("the %s page", (_, { file, url }) => {
  const page = parse(file);
  const meta = (name: string) =>
    page
      .querySelector(`meta[name="${name}"], meta[property="${name}"]`)
      ?.getAttribute("content");

  it("has a title in the brand's form, up to 60 characters", () => {
    expect(page.title).toMatch(/^WardSpire \| /);
    expect(page.title.length).toBeLessThanOrEqual(60);
    expect(meta("og:title")).toBe(page.title);
  });

  it("has its description, author, theme color, and canonical address", () => {
    expect(meta("description")?.length).toBeGreaterThan(80);
    expect(meta("author")).toBe("NM Dev · Nitzan Mizrachi");
    expect(meta("theme-color")).toBe("#0b1026");
    expect(
      page.querySelector('link[rel="canonical"]')?.getAttribute("href"),
    ).toBe(url);
    expect(meta("og:url")).toBe(url);
    expect(meta("og:image")).toBe(
      "https://nitzanm23.github.io/wardspire/og-image.jpg",
    );
    expect(meta("twitter:card")).toBe("summary_large_image");
  });

  it("lists the icons in order: ico, SVG, then the touch icon", () => {
    const icons = [
      ...page.querySelectorAll(
        'link[rel="icon"], link[rel="apple-touch-icon"]',
      ),
    ];
    expect(
      icons.map((link) => link.getAttribute("href")?.split("/").pop()),
    ).toEqual(["favicon.ico", "favicon.svg", "apple-touch-icon.png"]);
    expect(icons[0]?.getAttribute("sizes")).toBe("32x32");
  });

  it("opens with the header comment right after the html tag", () => {
    const html = readFileSync(file, "utf8");
    expect(html).toMatch(
      /<html lang="en">\n {2}<!--\n {4}WardSpire: [^\n]+\.\n {4}Sections: /,
    );
  });
});

describe("the product page", () => {
  const page = parse("index.html");

  it("links every installer under its stable name in the latest release", () => {
    const links = [
      ...page.querySelectorAll<HTMLAnchorElement>(
        '.platform a[href*="releases"]',
      ),
    ].map((a) => a.getAttribute("href"));
    const latest =
      "https://github.com/nitzanm23/wardspire/releases/latest/download/";
    expect(links).toEqual([
      `${latest}WardSpire-macOS-AppleSilicon.dmg`,
      `${latest}WardSpire-macOS-Intel.dmg`,
      `${latest}WardSpire-Windows-Setup.exe`,
    ]);
  });

  it("shows the logo in the header with the name on the link, and the footer lines", () => {
    const brand = page.querySelector(".site-header .brand");
    expect(brand?.getAttribute("aria-label")).toBe("WardSpire home");
    expect(brand?.querySelector("img")?.getAttribute("alt")).toBe("");
    expect(
      page.querySelector(".site-footer .footer-logo")?.getAttribute("alt"),
    ).toBe("");
    const footer = [...page.querySelectorAll(".site-footer p")].map((p) =>
      p.textContent?.replace(/\s+/g, " ").trim(),
    );
    expect(footer[0]).toBe(
      "Desktop and browser game · Portfolio demonstration",
    );
    expect(footer[1]).toMatch(/^© \d{4} WardSpire\. Built by NM Dev\.$/);
  });

  it("links only to sections that exist", () => {
    const ids = new Set(
      [...page.querySelectorAll("[id]")].map((element) => element.id),
    );
    for (const link of page.querySelectorAll('a[href^="#"]'))
      expect(ids.has(link.getAttribute("href")!.slice(1))).toBe(true);
  });

  it("lists the twelve wardens as the game names them, from the top of the tower down", () => {
    expect(WARDENS).toHaveLength(12);
    const names = [...page.querySelectorAll(".tower h3")].map(
      (item) => item.textContent,
    );
    expect(names).toEqual([...WARDENS].reverse());
    const gates = [...page.querySelectorAll(".warden-gate span")].map(
      (item) => item.textContent,
    );
    expect(gates[0]).toBe("Gate 300");
    expect(gates.at(-1)).toBe("Gate 25");
  });

  it("lists the six heroes as the game names them, in its order", () => {
    expect(HEROES).toHaveLength(6);
    const names = [...page.querySelectorAll(".heroes h3")].map(
      (item) => item.textContent,
    );
    expect(names).toEqual(HEROES);
  });

  it("opens the web game from its main buttons", () => {
    const play = [...page.querySelectorAll<HTMLAnchorElement>("a")].filter(
      (a) => a.getAttribute("href") === "./play/",
    );
    expect(play.length).toBeGreaterThanOrEqual(3);
  });

  it("gives every image its size and alternative text", () => {
    for (const image of page.querySelectorAll("img")) {
      expect(image.getAttribute("width")).toBeTruthy();
      expect(image.getAttribute("height")).toBeTruthy();
      expect(image.hasAttribute("alt")).toBe(true);
      const src = image.getAttribute("src")!;
      expect(existsSync(`public/${src.replace("./", "")}`)).toBe(true);
    }
  });
});

describe("the site files", () => {
  const visible = (folder: string) =>
    readdirSync(folder).filter((name) => !name.startsWith("."));

  it("include the brand files, icons, and screenshots the pages use", () => {
    expect(visible("public/brand").sort()).toEqual([
      "logo-light.svg",
      "logo.svg",
      "mark.svg",
    ]);
    for (const file of [
      "favicon.ico",
      "favicon.svg",
      "apple-touch-icon.png",
      "og-image.jpg",
      "manifest.webmanifest",
      "sitemap.xml",
    ])
      expect(existsSync(`public/${file}`)).toBe(true);
  });

  it("list every page in the sitemap, the Hebrew one included, and every manifest icon exists", () => {
    const sitemap = readFileSync("public/sitemap.xml", "utf8");
    expect(
      [...sitemap.matchAll(/<loc>(.+)<\/loc>/g)].map((match) => match[1]),
    ).toEqual([pages.site.url, `${pages.site.url}he/`, pages.play.url]);
    const manifest = JSON.parse(
      readFileSync("public/manifest.webmanifest", "utf8"),
    ) as {
      icons: { src: string }[];
      theme_color: string;
      background_color: string;
    };
    for (const icon of manifest.icons)
      expect(existsSync(`public/${icon.src}`)).toBe(true);
    expect(manifest.theme_color).toBe("#0b1026");
    expect(manifest.background_color).toBe(manifest.theme_color);
  });
});

describe("the version", () => {
  it("is the same in the Python package, its pyproject, and package.json", () => {
    const pyproject = /^version = "(.+)"$/m.exec(
      readFileSync("python/pyproject.toml", "utf8"),
    );
    const init = /__version__ = "(.+)"/.exec(
      readFileSync("python/src/wardspire/__init__.py", "utf8"),
    );
    const pkg = JSON.parse(readFileSync("package.json", "utf8")) as {
      version: string;
    };
    expect(pyproject?.[1]).toBe(pkg.version);
    expect(init?.[1]).toBe(pkg.version);
  });
});

describe("the game page", () => {
  const page = parse("play/index.html");

  it("has the canvas at the game's size, and a loader that says what it does", () => {
    const canvas = page.querySelector("canvas#canvas");
    expect(canvas?.getAttribute("width")).toBe("960");
    expect(canvas?.getAttribute("height")).toBe("720");
    expect(canvas?.getAttribute("aria-label")).toBeTruthy();
    expect(page.querySelector("[data-loader]")?.getAttribute("role")).toBe(
      "status",
    );
    expect(page.querySelector("[data-start]")?.hasAttribute("hidden")).toBe(
      true,
    );
  });

  it("has touch controls for every action, and a pause button", () => {
    const actions = [...page.querySelectorAll<HTMLElement>("[data-hold]")].map(
      (button) => button.dataset.hold,
    );
    expect(actions).toEqual(["jump", "attack", "special", "dash"]);
    expect(page.querySelector("[data-stick]")).not.toBeNull();
    expect(page.querySelector("[data-pause]")).not.toBeNull();
  });

  it("links back home and to the downloads", () => {
    expect(page.querySelector(".play-home")?.getAttribute("href")).toBe("../");
    const links = [...page.querySelectorAll("a")].map((a) =>
      a.getAttribute("href"),
    );
    expect(links).toContain("../#download");
  });
});

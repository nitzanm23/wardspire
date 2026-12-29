/**
 * WardSpire: which installer fits the visitor's computer.
 *
 * Phones and tablets get "other": there is no installer for them, and the web game needs a
 * keyboard. iPads say "Macintosh" in their user agent, but also have touch, which the page
 * checks. A Mac gets the Apple silicon build, the one most Macs sold since 2020 need. Intel
 * Macs can't be told apart reliably from a browser, so the download section lists both.
 */

import type { Lang } from "../i18n/lang";
import { SITE } from "../i18n/site";

export type Platform = "mac" | "windows" | "other";

export const RELEASES =
  "https://github.com/nitzanm23/wardspire/releases/latest/download/";

const FILES: Record<Exclude<Platform, "other">, string> = {
  mac: "WardSpire-macOS-AppleSilicon.dmg",
  windows: "WardSpire-Windows-Setup.exe",
};

/** The platform for a user agent and the number of touch points the screen reports. */
export function platformOf(userAgent: string, touchPoints = 0): Platform {
  if (/iPhone|iPad|Android|Mobile/i.test(userAgent)) return "other";
  if (/Macintosh|Mac OS X/i.test(userAgent))
    return touchPoints > 1 ? "other" : "mac";
  if (/Windows/i.test(userAgent)) return "windows";
  return "other";
}

/**
 * The installer, button label, and note for a platform, in the page's language, or null when
 * there is none.
 */
export function downloadFor(
  platform: Platform,
  lang: Lang = "en",
): { url: string; label: string; note: string } | null {
  if (platform === "other") return null;
  return { url: RELEASES + FILES[platform], ...SITE[lang][platform] };
}

/**
 * WardSpire: which installer fits the visitor's computer.
 *
 * Phones and tablets get "other": there is no installer for them, and the web game needs a
 * keyboard. iPads say "Macintosh" in their user agent, but also have touch, which the page
 * checks. A Mac gets the Apple silicon build, the one most Macs sold since 2020 need. Intel
 * Macs can't be told apart reliably from a browser, so the download section lists both.
 */

export type Platform = "mac" | "windows" | "other";

export const RELEASES =
  "https://github.com/nitzanm23/wardspire/releases/latest/download/";

const DOWNLOADS: Record<
  Exclude<Platform, "other">,
  { file: string; label: string; note: string }
> = {
  mac: {
    file: "WardSpire-macOS-AppleSilicon.dmg",
    label: "Download for Mac",
    note: "For Apple silicon. The Intel and Windows versions are in the download section.",
  },
  windows: {
    file: "WardSpire-Windows-Setup.exe",
    label: "Download for Windows",
    note: "Windows 10 or 11, 64-bit. The Mac versions are in the download section.",
  },
};

/** The platform for a user agent and the number of touch points the screen reports */
export function platformOf(userAgent: string, touchPoints = 0): Platform {
  if (/iPhone|iPad|Android|Mobile/i.test(userAgent)) return "other";
  if (/Macintosh|Mac OS X/i.test(userAgent))
    return touchPoints > 1 ? "other" : "mac";
  if (/Windows/i.test(userAgent)) return "windows";
  return "other";
}

/** The installer, button label and note for a platform, or null when there is none */
export function downloadFor(
  platform: Platform,
): { url: string; label: string; note: string } | null {
  if (platform === "other") return null;
  const { file, label, note } = DOWNLOADS[platform];
  return { url: RELEASES + file, label, note };
}

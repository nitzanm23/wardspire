/**
 * WardSpire: what the product page's script writes, in English and Hebrew.
 *
 * The page's fixed text lives in index.html and page-he.ts. The script adds only the main
 * download button and its note for this computer.
 */

import type { Lang } from "./lang";

export interface SiteMessages {
  mac: { label: string; note: string };
  windows: { label: string; note: string };
}

export const SITE: Record<Lang, SiteMessages> = {
  en: {
    mac: {
      label: "Download for Mac",
      note: "For Apple silicon. The Intel and Windows versions are in the download section.",
    },
    windows: {
      label: "Download for Windows",
      note: "Windows 10 or 11, 64-bit. The Mac versions are in the download section.",
    },
  },
  he: {
    mac: {
      label: "להורדה ל־Mac",
      note: "ל־Apple silicon. הגרסאות ל־Intel ול־Windows נמצאות באזור ההורדות.",
    },
    windows: {
      label: "להורדה ל־Windows",
      note: "Windows 10 או 11, 64 סיביות. הגרסאות ל־Mac נמצאות באזור ההורדות.",
    },
  },
};

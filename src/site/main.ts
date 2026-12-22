/**
 * WardSpire: the product page's script.
 *
 * Points the main download button at the installer for this computer, runs the Menu button on
 * narrow screens (menu.ts), and keeps the year in the footer current. Without JavaScript the
 * page still works: the button goes to the download section, and the links wrap under the
 * header.
 */

import "@fontsource/grenze/700.css";
import "@fontsource/barlow-semi-condensed/500.css";
import "@fontsource/barlow-semi-condensed/600.css";
import "../styles/tokens.css";
import "../styles/base.css";
import "../styles/site.css";

import { startMenu } from "./menu";
import { downloadFor, platformOf } from "./platform";

/** Points the main button at this computer's installer, when there is one */
function startDownload(): void {
  const platform = platformOf(navigator.userAgent, navigator.maxTouchPoints);
  const button = document.querySelector<HTMLAnchorElement>(
    "[data-download-main]",
  );
  const note = document.querySelector<HTMLElement>("[data-download-note]");
  document.documentElement.dataset.platform = platform;
  const download = downloadFor(platform);
  if (!download || !button || !note) return;
  button.href = download.url;
  button.textContent = download.label;
  note.textContent = download.note;
}

startDownload();
const header = document.querySelector<HTMLElement>(".site-header");
if (header) startMenu(header, "(max-width: 680px)");
for (const year of document.querySelectorAll("[data-year]"))
  year.textContent = String(new Date().getFullYear());

/**
 * WardSpire: site script tests.
 *
 * Which installer a visitor is offered, and what the game page's loader says at each stage.
 */

import { describe, expect, it } from "vitest";
import { TOUCH_ONLY, megabytes, readProgress } from "../src/play/loading";
import { RELEASES, downloadFor, platformOf } from "../src/site/platform";
import { emptyState, stickDirections } from "../src/play/touch";

const MAC =
  "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15";
const WINDOWS =
  "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36";
const IPHONE =
  "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148";

describe("the platform", () => {
  it("is found from the user agent, and an iPad is not a Mac", () => {
    expect(platformOf(MAC)).toBe("mac");
    expect(platformOf(MAC, 5)).toBe("other");
    expect(platformOf(WINDOWS)).toBe("windows");
    expect(platformOf(IPHONE)).toBe("other");
    expect(platformOf("Mozilla/5.0 (X11; Linux x86_64)")).toBe("other");
  });

  it("gives each computer its installer from the latest release", () => {
    expect(downloadFor("mac")?.url).toBe(
      `${RELEASES}WardSpire-macOS-AppleSilicon.dmg`,
    );
    expect(downloadFor("windows")?.url).toBe(
      `${RELEASES}WardSpire-Windows-Setup.exe`,
    );
    expect(downloadFor("other")).toBeNull();
  });
});

describe("the game page's loader", () => {
  it("fills the download bar to the end, and keeps it full until the click", () => {
    expect(readProgress("download").value).toBe(0);
    expect(readProgress("download", 0.5).value).toBe(0.5);
    expect(readProgress("download", 1).value).toBe(1);
    expect(readProgress("download", 7).value).toBe(1);
    expect(readProgress("downloaded").value).toBe(1);
  });

  it("fills the starting bar from empty to full, through its stages in order", () => {
    const values = [
      readProgress("python").value,
      readProgress("python", 1).value,
      readProgress("pygame", 0.5).value,
      readProgress("game").value,
      readProgress("ready").value,
    ];
    expect(values).toEqual([...values].sort((a, b) => a - b));
    expect(values[0]).toBe(0);
    expect(values.at(-1)).toBe(1);
    expect(readProgress("pygame").label).toBe("Starting pygame");
    expect(megabytes(19_600_000)).toBe("20 MB");
    expect(megabytes(10)).toBe("1 MB");
  });

  it("shows touch controls only where nothing can hover", () => {
    expect(TOUCH_ONLY).toBe("(pointer: coarse) and (hover: none)");
  });
});

describe("the touch controls", () => {
  it("lean the stick past its dead zone to move, both axes at once", () => {
    expect(stickDirections(0, 0)).toEqual({
      left: false,
      right: false,
      up: false,
      down: false,
    });
    expect(stickDirections(0.2, -0.2)).toEqual({
      left: false,
      right: false,
      up: false,
      down: false,
    });
    expect(stickDirections(0.9, -0.5)).toEqual({
      left: false,
      right: true,
      up: true,
      down: false,
    });
    expect(stickDirections(-1, 1).left).toBe(true);
  });

  it("start with nothing held", () => {
    expect(Object.values(emptyState()).every((held) => !held)).toBe(true);
  });
});

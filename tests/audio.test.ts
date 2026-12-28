/** WardSpire: tests for the web game's sound player, with a stand-in for Web Audio. */

import { describe, expect, it } from "vitest";
import { type Context, Player } from "../src/play/audio";

/** A stand-in Web Audio context that records what was started and stopped. */
function fakeContext(decodes = true) {
  const started: { buffer: unknown; loop: boolean }[] = [];
  const stopped: unknown[] = [];
  const param = () => ({
    value: 1,
    setValueAtTime() {},
    linearRampToValueAtTime() {},
    setTargetAtTime() {},
    cancelScheduledValues() {},
  });
  const context = {
    currentTime: 0,
    destination: {},
    state: "running",
    resume: async () => {},
    decodeAudioData: async (data: ArrayBuffer) => {
      if (!decodes) throw new Error("Unsupported");
      return { bytes: data.byteLength };
    },
    createGain: () => ({ gain: param(), connect: (node: unknown) => node }),
    createBufferSource() {
      const source = {
        buffer: null as unknown,
        loop: false,
        connect: (node: unknown) => node,
        start: () => started.push(source),
        stop: () => stopped.push(source.buffer),
      };
      return source;
    },
  };
  return { context: context as unknown as Context, started, stopped };
}

const bytes = (size: number) => new Uint8Array(size);

describe("the web game's sound", () => {
  it("plays a sound once it is decoded, and skips one that isn't", async () => {
    const { context, started } = fakeContext();
    const player = new Player(context);
    player.play("jump", 0.5);
    expect(started).toHaveLength(0);
    expect(await player.add("jump", bytes(4))).toBe(true);
    player.play("jump", 0.5);
    expect(started).toHaveLength(1);
    expect(started[0]).toMatchObject({ buffer: { bytes: 4 }, loop: false });
  });

  it("starts a song asked for before it was decoded, and swaps songs on a new scene", async () => {
    const { context, started, stopped } = fakeContext();
    const player = new Player(context);
    player.music("menu");
    await player.add("music:menu", bytes(8));
    expect(started.at(-1)).toMatchObject({ buffer: { bytes: 8 }, loop: true });
    await player.add("music:climb", bytes(9));
    player.music("menu");
    expect(started).toHaveLength(1);
    player.music("climb");
    expect(stopped).toEqual([{ bytes: 8 }]);
    expect(started.at(-1)).toMatchObject({ buffer: { bytes: 9 }, loop: true });
  });

  it("reports a file the browser can't decode, so the game can use pygame's mixer", async () => {
    const { context } = fakeContext(false);
    expect(await new Player(context).add("jump", bytes(4))).toBe(false);
  });
});

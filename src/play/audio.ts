/**
 * WardSpire: the web game's sound, played with the Web Audio API.
 *
 * The game hands over each sound and song once, as the bytes of its file, and then only names
 * what to play (python/src/wardspire/web.py). Web Audio mixes on its own thread, so a slow
 * frame of the game never makes the sound crackle, and the page needs no audio code from
 * pygame. The context is made in the click on Enter the spire, which lets the browser play.
 */

/** Seconds a song takes to fade in, and the song before it to fade out. */
const FADE_IN = 0.6;
const FADE_OUT = 0.3;

/** The parts of the Web Audio API the player uses, so tests can give it a stand-in. */
export type Context = Pick<
  AudioContext,
  "currentTime" | "destination" | "state" | "decodeAudioData" | "resume"
> & {
  createBufferSource(): AudioBufferSourceNode;
  createGain(): GainNode;
};

interface Playing {
  source: AudioBufferSourceNode;
  gain: GainNode;
}

/** Plays the game's sounds, and one looping song at a time. */
export class Player {
  private readonly buffers = new Map<string, AudioBuffer>();
  private scene = "";
  private level = 1;
  private playing: Playing | null = null;

  constructor(private readonly context: Context) {}

  /** Decodes a file and keeps it under a name. Resolves false if the browser can't decode it. */
  async add(name: string, bytes: Uint8Array): Promise<boolean> {
    try {
      // decodeAudioData takes the buffer over, so it gets a copy of just these bytes.
      const copy = bytes.slice().buffer;
      this.buffers.set(name, await this.context.decodeAudioData(copy));
    } catch {
      return false;
    }
    if (name === `music:${this.scene}` && !this.playing) this.startSong();
    return true;
  }

  /** Plays a sound once, at a volume from 0 to 1. A sound not decoded yet is skipped. */
  play(name: string, volume: number): void {
    const buffer = this.buffers.get(name);
    if (!buffer || this.context.state !== "running") return;
    const source = this.context.createBufferSource();
    const gain = this.context.createGain();
    source.buffer = buffer;
    gain.gain.value = volume;
    source.connect(gain).connect(this.context.destination);
    source.start();
  }

  /** Fades in a scene's song in place of the one playing. It starts once it is decoded. */
  music(scene: string): void {
    if (scene === this.scene) return;
    this.scene = scene;
    this.stopSong();
    if (this.buffers.has(`music:${scene}`)) this.startSong();
  }

  /** Sets the songs' volume, from 0 to 1. */
  volume(level: number): void {
    this.level = level;
    if (!this.playing) return;
    const gain = this.playing.gain.gain;
    gain.cancelScheduledValues(this.context.currentTime);
    gain.setTargetAtTime(level, this.context.currentTime, 0.05);
  }

  /** Lets the browser play again, if it paused the sound until the next tap or key. */
  resume(): void {
    if (this.context.state === "suspended") void this.context.resume();
  }

  private startSong(): void {
    const buffer = this.buffers.get(`music:${this.scene}`)!;
    const now = this.context.currentTime;
    const source = this.context.createBufferSource();
    const gain = this.context.createGain();
    source.buffer = buffer;
    source.loop = true;
    gain.gain.setValueAtTime(0, now);
    gain.gain.linearRampToValueAtTime(this.level, now + FADE_IN);
    source.connect(gain).connect(this.context.destination);
    source.start();
    this.playing = { source, gain };
  }

  private stopSong(): void {
    if (!this.playing) return;
    const { source, gain } = this.playing;
    const now = this.context.currentTime;
    gain.gain.cancelScheduledValues(now);
    gain.gain.setValueAtTime(gain.gain.value, now);
    gain.gain.linearRampToValueAtTime(0, now + FADE_OUT);
    source.stop(now + FADE_OUT);
    this.playing = null;
  }
}

/** Makes the page's player, in a click, and keeps it playing after the browser pauses it. */
export function startAudio(): Player | null {
  if (typeof AudioContext === "undefined") return null;
  const player = new Player(new AudioContext());
  for (const event of ["pointerdown", "keydown"])
    window.addEventListener(event, () => player.resume());
  return player;
}

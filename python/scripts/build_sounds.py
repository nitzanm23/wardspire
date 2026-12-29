"""Compose every sound effect and the four music loops, from code.

Nothing is recorded or sampled: each sound is built from oscillators, noise, envelopes and
filters, so the whole soundtrack is original, small, and can be changed here and rebuilt.
The same seed always gives the same files.

- Effects are short and mono. Hits have a body (a falling sine) and a crack (filtered noise).
  Magic has bells (FM synthesis) and shimmer. Menus have soft wooden ticks and chimes.
- Music is written as chord progressions and patterns on a step grid, played by a few
  instruments (pads, plucks, bass, bells, and drums), with reverb. Each loop's reverb tail is
  folded back onto its start, so the loop repeats with no seam.

Run it from the python folder (needs numpy, scipy, and ffmpeg):
    python scripts/build_sounds.py
"""

from __future__ import annotations

import subprocess
import tempfile
import wave
from collections.abc import Callable
from pathlib import Path

import numpy as np
from scipy import signal

RATE = 44100
OUT = Path(__file__).resolve().parents[1] / "src" / "wardspire" / "assets"
random = np.random.default_rng(7)

Wave = np.ndarray


# --- Building blocks ---
def time(seconds: float) -> Wave:
    """The sample times of a sound of a length."""
    return np.arange(round(seconds * RATE)) / RATE


def tone(frequency: float | Wave, seconds: float, shape: str = "sine") -> Wave:
    """An oscillator. A frequency array sweeps it. Saw and square are softened at the top."""
    t = time(seconds)
    f = np.asarray(frequency, dtype=float)
    if f.ndim:
        # A sweep shorter than the sound holds its last frequency.
        f = np.pad(f[: len(t)], (0, max(0, len(t) - len(f))), mode="edge")
    else:
        f = np.full(t.shape, float(f))
    phase = 2 * np.pi * np.cumsum(f) / RATE
    if shape == "sine":
        return np.sin(phase)
    if shape == "triangle":
        return 2 / np.pi * np.arcsin(np.sin(phase))
    harmonics = 24
    result = np.zeros_like(t)
    for k in range(1, harmonics + 1):
        if shape == "square" and k % 2 == 0:
            continue
        # Harmonics above 16 kHz are left out, so nothing aliases.
        audible = (f * k < 16000).astype(float)
        result += audible * np.sin(k * phase) / k
    return result * (2 / np.pi)


def noise(seconds: float) -> Wave:
    """White noise."""
    return random.uniform(-1, 1, round(seconds * RATE))


def decay(seconds: float, rate: float, attack: float = 0.002) -> Wave:
    """An envelope that rises over the attack and falls exponentially at a rate per second."""
    t = time(seconds)
    rise = np.clip(t / max(attack, 1e-4), 0, 1)
    return rise * np.exp(-rate * t)


def adsr(seconds: float, attack: float, release: float, sustain: float = 1.0) -> Wave:
    """A plain envelope: a rise, a hold at sustain, and a fall at the end."""
    t = time(seconds)
    up = np.clip(t / max(attack, 1e-4), 0, 1)
    down = np.clip((seconds - t) / max(release, 1e-4), 0, 1)
    return np.minimum(up, 1) * sustain * down


def lowpass(x: Wave, cutoff: float, order: int = 2) -> Wave:
    """Keep what is below a frequency."""
    b, a = signal.butter(order, min(cutoff, RATE / 2 - 100) / (RATE / 2), "low")
    return signal.lfilter(b, a, x)


def highpass(x: Wave, cutoff: float, order: int = 2) -> Wave:
    """Keep what is above a frequency."""
    b, a = signal.butter(order, cutoff / (RATE / 2), "high")
    return signal.lfilter(b, a, x)


def bandpass(x: Wave, low: float, high: float) -> Wave:
    """Keep a band of frequencies."""
    b, a = signal.butter(2, [low / (RATE / 2), high / (RATE / 2)], "band")
    return signal.lfilter(b, a, x)


def sweep(start: float, end: float, seconds: float, curve: float = 1.0) -> Wave:
    """A frequency gliding from start to end, exponentially, bent by a curve."""
    t = np.linspace(0, 1, round(seconds * RATE)) ** curve
    return start * (end / start) ** t


def bell(frequency: float, seconds: float, ratio: float = 3.5, depth: float = 2.2) -> Wave:
    """An FM bell: a sine whose phase is moved by another sine, brightest at the strike."""
    t = time(seconds)
    index = depth * np.exp(-6 * t)
    modulator = np.sin(2 * np.pi * frequency * ratio * t) * index
    return np.sin(2 * np.pi * frequency * t + modulator) * decay(seconds, 3.2, 0.001)


def pluck(frequency: float, seconds: float, brightness: float = 1.0) -> Wave:
    """A plucked string: harmonics that fade faster the higher they are."""
    t = time(seconds)
    result = np.zeros_like(t)
    for k in range(1, 14):
        if frequency * k > 12000:
            break
        result += (
            np.sin(2 * np.pi * frequency * k * t) * np.exp(-t * (2.5 + k * 3.2 / brightness)) / k
        )
    return result * np.clip(t / 0.003, 0, 1)


def mix(*parts: tuple[Wave, float] | Wave, length: float | None = None) -> Wave:
    """Sum sounds, each with an optional level, padded to the longest."""
    items = [(p, 1.0) if isinstance(p, np.ndarray) else p for p in parts]
    size = round(length * RATE) if length else max(len(p) for p, _ in items)
    result = np.zeros(size)
    for part, level in items:
        n = min(size, len(part))
        result[:n] += part[:n] * level
    return result


def at(x: Wave, seconds: float, total: float) -> Wave:
    """A sound placed at a time in a longer silence."""
    result = np.zeros(round(total * RATE))
    start = round(seconds * RATE)
    n = min(len(x), len(result) - start)
    result[start : start + n] = x[:n]
    return result


def reverb(x: Wave, size: float = 0.6, wet: float = 0.25, tail: float = 1.2) -> Wave:
    """A small Schroeder reverb: four combs in parallel, then two allpasses."""
    padded = np.concatenate([x, np.zeros(round(tail * RATE))])
    combs = np.zeros_like(padded)
    for delay_ms, gain in ((29.7, 0.773), (37.1, 0.802), (41.1, 0.753), (43.7, 0.733)):
        d = round(delay_ms * size * RATE / 1000 * 1.6)
        a = np.zeros(d + 1)
        a[0], a[d] = 1, -gain * (0.85 + 0.15 * size)
        combs += signal.lfilter([1], a, padded)
    for delay_ms in (5.0, 1.7):
        d = round(delay_ms * RATE / 1000)
        b = np.zeros(d + 1)
        a = np.zeros(d + 1)
        b[0], b[d] = -0.7, 1
        a[0], a[d] = 1, -0.7
        combs = signal.lfilter(b, a, combs)
    combs = lowpass(combs, 6500)
    return padded * (1 - wet) + combs * wet * 0.25


def drive(x: Wave, amount: float) -> Wave:
    """Soft saturation, for weight."""
    return np.tanh(x * amount) / np.tanh(amount)


def note(name: str) -> float:
    """A note's frequency, such as A4 = 440."""
    names = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9}
    names |= {"A#": 10, "B": 11, "Bb": 10, "Eb": 3, "Ab": 8, "Db": 1, "Gb": 6}
    pitch, octave = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((names[pitch] + 12 * (octave + 1) - 69) / 12)


# --- Effects ---
def fx_move() -> Wave:
    """Moving between menu buttons: a soft wooden tick."""
    body = tone(1250, 0.05) * decay(0.05, 90)
    click = bandpass(noise(0.05), 2500, 6000) * decay(0.05, 160)
    return mix((body, 0.5), (click, 0.35))


def fx_confirm() -> Wave:
    """Pressing a button: two rising chimes."""
    return reverb(
        mix(
            at(bell(note("E6"), 0.4, 2.0, 1.2), 0, 0.5),
            at(bell(note("B6"), 0.4, 2.0, 1.2), 0.06, 0.5),
        ),
        0.4,
        0.2,
        0.3,
    )


def fx_back() -> Wave:
    """Going back: the same chimes, falling and softer."""
    return reverb(
        mix(
            (at(bell(note("B5"), 0.3, 2.0, 1.0), 0, 0.4), 0.8),
            (at(bell(note("E5"), 0.3, 2.0, 1.0), 0.05, 0.4), 0.8),
        ),
        0.4,
        0.2,
        0.3,
    )


def fx_toggle() -> Wave:
    """A switch in the settings."""
    return mix(
        (tone(880, 0.06, "triangle") * decay(0.06, 70), 0.5),
        (bandpass(noise(0.03), 3000, 8000) * decay(0.03, 200), 0.3),
    )


def fx_error() -> Wave:
    """A refused choice: a low double buzz."""
    buzz = lowpass(tone(150, 0.09, "square"), 1800) * adsr(0.09, 0.005, 0.03)
    return mix(at(buzz, 0, 0.24), at(buzz, 0.12, 0.24))


def fx_start() -> Wave:
    """Starting a run: a rising swell into a bright chord."""
    swell = lowpass(tone(sweep(110, 220, 0.6), 0.6, "saw"), 900) * adsr(0.6, 0.5, 0.1, 0.5)
    chord = mix(*[bell(note(n), 1.2, 2.0, 1.4) for n in ("A4", "C#5", "E5", "A5")])
    return reverb(mix(at(swell, 0, 1.8), (at(chord, 0.5, 1.8), 0.6)), 0.8, 0.3, 0.8)


def fx_jump() -> Wave:
    """A jump: a quick upward swish."""
    whoosh = bandpass(noise(0.16), 900, 4000) * adsr(0.16, 0.02, 0.12, 0.6)
    chirp = tone(sweep(330, 720, 0.12), 0.12, "triangle") * decay(0.12, 22)
    return mix((whoosh, 0.5), (chirp, 0.35))


def fx_land() -> Wave:
    """Landing on a ledge: a soft thump."""
    thump = tone(sweep(140, 60, 0.12), 0.12) * decay(0.12, 30)
    grit = lowpass(noise(0.08), 1500) * decay(0.08, 60)
    return mix((thump, 0.9), (grit, 0.3))


def fx_wall() -> Wave:
    """Bouncing off a wall."""
    return mix(
        (tone(sweep(260, 120, 0.1), 0.1) * decay(0.1, 40), 0.7),
        (bandpass(noise(0.05), 800, 3000) * decay(0.05, 80), 0.4),
    )


def fx_combo() -> Wave:
    """A combo: a quick rising arpeggio of bells."""
    notes = ("E5", "G#5", "B5", "E6")
    return reverb(
        mix(*[at(bell(note(n), 0.35, 2.0, 1.6), i * 0.045, 0.6) for i, n in enumerate(notes)]),
        0.5,
        0.2,
        0.4,
    )


def fx_perfect() -> Wave:
    """A clean landing or a Perfect slip: a bright shimmer."""
    shimmer = mix(*[bell(note(n), 0.6, 3.0, 1.0) for n in ("B5", "F#6", "B6")])
    sparkle = highpass(noise(0.4), 6000) * decay(0.4, 9)
    return reverb(mix((shimmer, 0.6), (sparkle, 0.12)), 0.7, 0.35, 0.6)


def fx_collect() -> Wave:
    """A skyshard or a pickup: a glassy ping."""
    return reverb(
        mix(
            at(bell(note("A6"), 0.3, 4.0, 1.4), 0, 0.4),
            (at(bell(note("E7"), 0.3, 4.0, 1.0), 0.04, 0.4), 0.6),
        ),
        0.5,
        0.25,
        0.4,
    )


def fx_attack() -> Wave:
    """A hero's attack: a short swish with a small click."""
    swish = bandpass(noise(0.09), 1500, 7000) * adsr(0.09, 0.01, 0.07, 0.7)
    return mix(
        (swish, 0.45), (tone(sweep(900, 500, 0.05), 0.05, "triangle") * decay(0.05, 60), 0.25)
    )


def fx_hit() -> Wave:
    """Landing a hit: a punchy body and a crack."""
    body = tone(sweep(220, 70, 0.14), 0.14) * decay(0.14, 28)
    crack = bandpass(noise(0.06), 1800, 6000) * decay(0.06, 70)
    return drive(mix((body, 0.9), (crack, 0.6)), 2.0)


def fx_hurt() -> Wave:
    """Taking a hit: a heavy thud and a falling, dirty tone."""
    thud = tone(sweep(160, 50, 0.25), 0.25) * decay(0.25, 14)
    fall = lowpass(tone(sweep(420, 140, 0.22), 0.22, "saw"), 2200) * decay(0.22, 12)
    return drive(
        mix((thud, 1.0), (fall, 0.45), (lowpass(noise(0.1), 2500) * decay(0.1, 40), 0.4)), 2.5
    )


def fx_dash() -> Wave:
    """A dash: a fast whoosh that sweeps through the band."""
    n = noise(0.22)
    cut = sweep(600, 5000, 0.22)
    # Filtered in slices, as the band moves.
    out = np.zeros_like(n)
    step = 441
    for i in range(0, len(n), step):
        part = bandpass(n[max(0, i - 2000) : i + step], cut[i] * 0.6, min(cut[i] * 1.6, 18000))
        out[i : i + step] = part[-len(n[i : i + step]) :]
    return out * adsr(0.22, 0.02, 0.16, 0.8) * 0.8


def fx_special() -> Wave:
    """A special: energy gathering, then released."""
    rise = lowpass(tone(sweep(180, 720, 0.3, 0.7), 0.3, "saw"), 3000) * adsr(0.3, 0.25, 0.04, 0.5)
    burst = mix(*[bell(note(n), 0.7, 2.5, 2.0) for n in ("D5", "A5", "D6")])
    boom = tone(sweep(120, 45, 0.4), 0.4) * decay(0.4, 9)
    return reverb(
        mix(at(rise, 0, 1.0), (at(burst, 0.26, 1.0), 0.5), (at(boom, 0.26, 1.0), 0.7)),
        0.8,
        0.3,
        0.6,
    )


def fx_warning() -> Wave:
    """A warden's warning: two low horn notes, the second higher."""

    def horn(f: float) -> Wave:
        return lowpass(tone(f, 0.18, "saw"), 1400) * adsr(0.18, 0.02, 0.06, 0.8)

    return reverb(
        mix(at(horn(note("D3")), 0, 0.42), at(horn(note("A3")), 0.17, 0.42)), 0.6, 0.25, 0.4
    )


def fx_slam() -> Wave:
    """A warden landing from a leap or ending a charge: a deep impact and rubble."""
    boom = tone(sweep(90, 32, 0.6), 0.6) * decay(0.6, 6)
    crunch = lowpass(noise(0.4), 1200) * decay(0.4, 10)
    return drive(reverb(mix((boom, 1.0), (crunch, 0.5)), 0.9, 0.3, 0.6), 2.2)


def fx_level() -> Wave:
    """An arena opening, a realm starting, or a warden's rage: a rising brass swell."""
    voices = [
        lowpass(tone(note(n) * (1 + d), 0.9, "saw"), 1800)
        for n in ("D3", "A3", "D4")
        for d in (-0.004, 0.004)
    ]
    body = mix(*voices) * adsr(0.9, 0.35, 0.3, 0.35)
    return reverb(
        mix((body, 0.6), (tone(sweep(55, 45, 0.9), 0.9) * decay(0.9, 3), 0.6)), 0.9, 0.35, 0.8
    )


def fx_relic() -> Wave:
    """Taking a relic: a magical rising cascade."""
    notes = ("C5", "E5", "G5", "C6", "E6", "G6")
    cascade = mix(*[at(bell(note(n), 0.7, 3.0, 1.2), i * 0.05, 1.0) for i, n in enumerate(notes)])
    return reverb(
        mix((cascade, 0.7), (highpass(noise(1.0), 7000) * decay(1.0, 4), 0.06)), 0.9, 0.4, 0.9
    )


def fx_victory() -> Wave:
    """A trial won or the summit: a short fanfare."""

    def trumpet(f: float, s: float) -> Wave:
        return lowpass(tone(f, s, "saw"), 2600) * adsr(s, 0.02, 0.12, 0.8)

    line = [("C4", 0, 0.14), ("E4", 0.15, 0.14), ("G4", 0.3, 0.14), ("C5", 0.45, 0.6)]
    melody = mix(*[at(trumpet(note(n), s), t, 1.3) for n, t, s in line])
    chord = mix(*[at(bell(note(n), 0.8, 2.0, 1.0), 0.45, 1.3) for n in ("C5", "E5", "G5")])
    return reverb(mix((melody, 0.6), (chord, 0.5)), 0.9, 0.35, 0.9)


def fx_goal() -> Wave:
    """A goal reached on the climb: three quick bells."""
    return reverb(
        mix(
            *[
                at(bell(note(n), 0.4, 2.0, 1.2), i * 0.08, 0.6)
                for i, n in enumerate(("G5", "B5", "D6"))
            ]
        ),
        0.6,
        0.25,
        0.5,
    )


def fx_bank() -> Wave:
    """A combo banked into the score: a coin-like double ring."""
    return mix(
        at(bell(note("B5"), 0.2, 5.0, 1.0), 0, 0.35),
        at(bell(note("E6"), 0.25, 5.0, 1.0), 0.07, 0.35),
    )


def fx_boss_down() -> Wave:
    """A ward breaks: a deep blow, glass, a choir of bells, and a long fall."""
    blow = drive(tone(sweep(110, 30, 1.2), 1.2) * decay(1.2, 3.5), 2.0)
    glass = highpass(noise(0.8), 3500) * decay(0.8, 5)
    choir = mix(*[bell(note(n), 2.0, 2.0, 1.0) for n in ("D4", "A4", "D5", "F#5", "A5")])
    return reverb(mix((blow, 1.0), (glass, 0.25), (at(choir, 0.2, 2.4), 0.5)), 1.0, 0.45, 1.5)


def fx_fall() -> Wave:
    """Falling out of the climb: a long falling whoosh into a low hit."""
    drop = tone(sweep(700, 80, 0.7, 0.6), 0.7, "triangle") * adsr(0.7, 0.02, 0.2, 0.6)
    wind = lowpass(noise(0.7), 2000) * adsr(0.7, 0.2, 0.2, 0.3)
    hit = tone(sweep(90, 40, 0.4), 0.4) * decay(0.4, 8)
    return reverb(mix(at(drop, 0, 1.2), (at(wind, 0, 1.2), 0.5), at(hit, 0.65, 1.2)), 0.8, 0.3, 0.6)


EFFECTS: dict[str, Callable[[], Wave]] = {
    name.removeprefix("fx_"): function
    for name, function in globals().items()
    if name.startswith("fx_") and callable(function)
}


# --- Music ---
def kick(seconds: float = 0.4) -> Wave:
    """A kick drum: a falling sine, driven a little and cut short."""
    return drive(tone(sweep(150, 45, 0.12, 0.5), seconds) * decay(seconds, 9, 0.001), 1.5)


def snare(seconds: float = 0.25) -> Wave:
    """A snare: a short tone under a burst of band-passed noise."""
    return mix(
        (tone(190, seconds) * decay(seconds, 30), 0.4),
        (bandpass(noise(seconds), 1200, 8000) * decay(seconds, 18), 0.7),
    )


def hat(seconds: float = 0.06, open_: bool = False) -> Wave:
    """A hi-hat: high noise, closed and short or open and ringing."""
    return highpass(noise(seconds), 7000) * decay(seconds, 14 if open_ else 70)


def pad(frequencies: list[float], seconds: float, cutoff: float = 1600) -> Wave:
    """A soft chord: detuned saws, filtered, with a slow rise and fall."""
    voices = [tone(f * (1 + d), seconds, "saw") for f in frequencies for d in (-0.006, 0.0, 0.006)]
    return lowpass(mix(*voices), cutoff) * adsr(seconds, seconds * 0.3, seconds * 0.3, 0.25)


def bass(frequency: float, seconds: float, cutoff: float = 700) -> Wave:
    """A bass note: a saw and a sine an octave down, filtered, with a quick attack."""
    return lowpass(
        mix((tone(frequency, seconds, "saw"), 0.6), (tone(frequency / 2, seconds), 0.6)), cutoff
    ) * adsr(seconds, 0.005, 0.04)


CHORDS = {
    "Dm9": ["D3", "F3", "A3", "C4", "E4"],
    "Bbmaj7": ["Bb2", "D3", "F3", "A3"],
    "Fmaj7": ["F3", "A3", "C4", "E4"],
    "C6": ["C3", "E3", "G3", "A3"],
    "Am": ["A2", "C3", "E3"],
    "F": ["F2", "A2", "C3"],
    "C": ["C3", "E3", "G3"],
    "G": ["G2", "B2", "D3"],
    "Dm": ["D3", "F3", "A3"],
    "Bb": ["Bb2", "D3", "F3"],
    "Gm": ["G2", "Bb2", "D3"],
    "A": ["A2", "C#3", "E3"],
    "Em": ["E3", "G3", "B3"],
}


class Song:
    """A loop written on a grid of sixteenth notes, rendered with reverb that wraps around."""

    def __init__(self, tempo: float, bars: int) -> None:
        self.step = 60 / tempo / 4
        self.length = bars * 16 * self.step
        self.left = np.zeros(round(self.length * RATE) + RATE * 3)
        self.right = np.zeros_like(self.left)
        self.dry = np.zeros_like(self.left)

    def add(
        self, sound: Wave, step: float, level: float, pan: float = 0.0, wet: bool = True
    ) -> None:
        """Place a sound at a step, panned from -1 (left) to 1 (right). Dry skips the reverb."""
        start = round(step * self.step * RATE)
        n = min(len(sound), len(self.left) - start)
        if n <= 0:
            return
        if not wet:
            self.dry[start : start + n] += sound[:n] * level
            return
        self.left[start : start + n] += sound[:n] * level * min(1.0, 1 - pan)
        self.right[start : start + n] += sound[:n] * level * min(1.0, 1 + pan)

    def render(self, room: float, wet: float) -> Wave:
        """Both channels with reverb, the tail folded onto the start, and normalized."""
        size = round(self.length * RATE)
        channels = []
        for channel in (self.left, self.right):
            full = reverb(channel, room, wet, 0) + self.dry
            loop = full[:size].copy()
            tail = full[size:]
            loop[: len(tail)] += tail[:size]
            channels.append(loop)
        stereo = np.stack(channels, axis=1)
        stereo = highpass(stereo.T, 30).T
        return stereo / np.max(np.abs(stereo)) * 0.7


def song_menu() -> Wave:
    """The title and the menus: slow, open, and a little mysterious."""
    song = Song(72, 8)
    progression = ["Dm9", "Bbmaj7", "Fmaj7", "C6"] * 2
    melody = {
        0: "A5",
        6: "F5",
        8: "E5",
        16: "D5",
        22: "C5",
        24: "A4",
        32: "A5",
        38: "C6",
        40: "D6",
        48: "E6",
        54: "C6",
        56: "A5",
    }
    for bar, name in enumerate(progression):
        chord = [note(n) for n in CHORDS[name]]
        song.add(pad(chord, 16 * song.step * 1.1, 1300), bar * 16, 0.32)
        song.add(bass(chord[0] / 2, 16 * song.step, 300) * 0.8, bar * 16, 0.35)
        for i in range(8):
            f = chord[(i * 2) % len(chord)] * 2
            song.add(bell(f, 1.2, 2.0, 0.8), bar * 16 + i * 2, 0.07, pan=(i % 2) * 0.8 - 0.4)
    for beat, n in melody.items():
        song.add(bell(note(n), 2.5, 3.0, 1.3), beat * 2, 0.16, pan=0.2)
    return song.render(1.0, 0.45)


def song_climb() -> Wave:
    """The climb: bright, driving, and hopeful."""
    song = Song(126, 16)
    progression = ["Am", "F", "C", "G"] * 4
    for bar, name in enumerate(progression):
        chord = [note(n) for n in CHORDS[name]]
        base = bar * 16
        song.add(pad([f * 2 for f in chord], 16 * song.step, 2200), base, 0.14)
        for s in range(16):
            if s % 2 == 0:
                song.add(bass(chord[0], song.step * 1.8, 900), base + s, 0.28)
            order = [0, 1, 2, 1, 2, 0, 1, 2]
            f = chord[order[s % 8]] * 4
            song.add(pluck(f, 0.35, 1.3), base + s, 0.13, pan=0.5 if s % 2 else -0.5)
            if s % 4 == 0:
                song.add(kick(), base + s, 0.55, wet=False)
            if s % 8 == 4:
                song.add(snare(), base + s, 0.3)
            if s % 2 == 1:
                song.add(hat(), base + s, 0.12, pan=0.3)
        if bar % 4 == 3:
            song.add(hat(0.3, True), base + 14, 0.1, pan=-0.3)
    lead = ["E5", "", "A5", "", "G5", "E5", "", "D5", "C5", "", "D5", "E5", "", "G5", "", ""]
    for bar in range(8, 16):
        for s, n in enumerate(lead):
            if n and s % 2 == 0:
                song.add(bell(note(n), 0.6, 2.0, 1.6), bar * 16 + s * 1, 0.09, pan=0.1)
    return song.render(0.6, 0.25)


def song_combat() -> Wave:
    """A warden fight: dark, fast, and heavy."""
    song = Song(140, 16)
    progression = ["Dm", "Bb", "Gm", "A"] * 4
    for bar, name in enumerate(progression):
        chord = [note(n) for n in CHORDS[name]]
        base = bar * 16
        for s in range(16):
            octave = 2 if s % 4 == 3 else 1
            song.add(bass(chord[0] * octave, song.step * 0.9, 1200), base + s, 0.24)
            if s in (0, 6, 10):
                song.add(kick(), base + s, 0.6, wet=False)
            if s in (4, 12):
                song.add(snare(), base + s, 0.4)
            song.add(hat(), base + s, 0.08 if s % 2 else 0.05, pan=0.4)
        for s in (0, 3, 6):
            stab = lowpass(
                mix(
                    *[
                        tone(f * 2 * (1 + d), song.step * 1.5, "saw")
                        for f in chord
                        for d in (-0.005, 0.005)
                    ]
                ),
                2500,
            )
            song.add(stab * adsr(song.step * 1.5, 0.005, 0.05), base + s, 0.06, pan=-0.3)
        if bar % 2 == 1:
            for s, k in ((12, 0), (13, 1), (14, 2), (15, 1)):
                tom = tone(
                    sweep(note(["D3", "A2", "F2"][k]), note(["D3", "A2", "F2"][k]) * 0.7, 0.2), 0.2
                ) * decay(0.2, 16)
                song.add(tom, base + s, 0.35, pan=(k - 1) * 0.5)
    for bar in range(8, 16):
        chord = [note(n) for n in CHORDS[progression[bar]]]
        song.add(pad([f * 4 for f in chord], 16 * song.step, 3000), bar * 16, 0.1)
    return song.render(0.5, 0.2)


def song_reward() -> Wave:
    """A relic choice and the results: warm and calm, a moment of rest."""
    song = Song(84, 8)
    progression = ["C", "G", "Am", "F"] * 2
    for bar, name in enumerate(progression):
        chord = [note(n) for n in CHORDS[name]]
        base = bar * 16
        song.add(pad([f * 2 for f in chord], 16 * song.step * 1.1, 1800), base, 0.25)
        song.add(bass(chord[0], 16 * song.step, 400), base, 0.28)
        for i, s in enumerate((0, 3, 6, 10, 12)):
            f = chord[i % len(chord)] * 4
            song.add(pluck(f, 1.2, 0.8), base + s, 0.1, pan=0.6 - i * 0.3)
        song.add(kick(0.3), base, 0.25, wet=False)
        song.add(kick(0.3), base + 8, 0.18, wet=False)
    for beat, n in {
        0: "E5",
        4: "G5",
        8: "C6",
        16: "B5",
        24: "A5",
        28: "G5",
        32: "E5",
        40: "G5",
        48: "A5",
        56: "G5",
    }.items():
        song.add(bell(note(n), 2.0, 2.0, 1.0), beat * 2, 0.13)
    return song.render(0.9, 0.4)


SONGS = {"menu": song_menu, "climb": song_climb, "combat": song_combat, "reward": song_reward}


# --- Writing ---
def write_ogg(sound: Wave, path: Path, quality: int) -> None:
    """Write a sound as OGG Vorbis, mono or stereo."""
    data = np.clip(sound, -1, 1)
    channels = 1 if data.ndim == 1 else data.shape[1]
    with tempfile.NamedTemporaryFile(suffix=".wav") as raw:
        with wave.open(raw.name, "wb") as file:
            file.setnchannels(channels)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes((data * 32767).astype("<i2").tobytes())
        subprocess.run(
            [
                *("ffmpeg", "-loglevel", "error", "-y", "-i", raw.name),
                *("-c:a", "libvorbis", "-q:a", str(quality), str(path)),
            ],
            check=True,
        )


def main() -> None:
    """Build every effect and every song."""
    for folder in ("sounds", "music"):
        for old in (OUT / folder).glob("*.ogg"):
            old.unlink()
    for name, make in EFFECTS.items():
        sound = make()
        peak = np.max(np.abs(sound)) or 1
        # A 4 ms fade at the end, so no sound stops with a click.
        fade = np.minimum(1.0, np.arange(len(sound))[::-1] / (RATE * 0.004))
        write_ogg(sound / peak * 0.89 * fade, OUT / "sounds" / f"{name}.ogg", 5)
        print(f"  {name}")
    for name, make in SONGS.items():
        write_ogg(make(), OUT / "music" / f"{name}.ogg", 4)
        print(f"  {name} (music)")


if __name__ == "__main__":
    main()

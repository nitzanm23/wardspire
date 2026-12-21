"""WardSpire: build the game's art and sound from the source sheets.

The source sheets are large, generated images kept outside the repository. This script turns
them into the small files the game ships with, and it is the only place where art is edited:

- Actor sheets lose the faint background squares the generator left, which showed up as a box
  around a warden when it flashed white. The Volt Hydra also loses the grey halo around it.
- Every actor frame is scaled and placed on a fixed canvas once, with the feet at the bottom
  center, so the game never measures or crops a frame while it runs.
- Images become 8-bit PNGs or JPGs, so the web build stays small.

The fonts in assets/fonts are copied by hand from Google Fonts, and the sounds and music are
composed by build_sounds.py, so neither is touched here.

Run it from the python folder with the source assets folder as the argument:
    python scripts/build_assets.py ../../towerbound-recast/assets
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import imagequant
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

OUT = Path(__file__).resolve().parents[1] / "src" / "wardspire" / "assets"

# Canvas size in pixels for each kind of actor. Frames keep one scale per sheet, so a warden
# rearing up is taller than when it crouches, as it should be.
CANVAS = {"hero": 144, "boss": 300, "minion": 104}
GROUP = {"hero": "hero", "boss": "warden", "minion": "helper"}
# Sheets with a solid matte around the figure, removed by flooding in from the edges
HALO = {"boss-volt"}
COLUMNS, ROWS = 8, 6
SCENE = (1040, 800)
PORTRAIT = {"hero": 132, "boss": 150, "minion": 80}
LEDGE_HEIGHT = 40


def clean(image: Image.Image, halo: bool, low: int = 22, high: int = 64) -> Image.Image:
    """Remove the generator's faint background, and on halo sheets the matte around the figure.

    Pixels under `low` alpha become clear and the next band fades in, so soft edges stay soft.
    A halo is found by flooding from the transparent outside through pixels that look like the
    matte: close to the median fringe color, or light and grey. The body is never reached,
    because the flood can only pass through matte-like pixels.
    """
    pixels = np.asarray(image.convert("RGBA")).astype(np.float32)
    rgb, alpha = pixels[..., :3], pixels[..., 3].copy()
    if halo:
        fringe = (alpha > 8) & (alpha < 160)
        matte_color = np.median(rgb[fringe], axis=0)
        distance = np.linalg.norm(rgb - matte_color, axis=-1)
        saturation = rgb.max(-1) - rgb.min(-1)
        matte = ((distance < 58) | ((saturation < 28) & (rgb.mean(-1) > 95))) & (alpha < 254)
        outside = alpha < 24
        reached = ndimage.binary_propagation(outside, mask=outside | matte)
        edge = ndimage.binary_dilation(reached, iterations=2) & ~reached
        alpha[reached] = 0
        alpha[edge] *= np.clip((distance - 29) / 46, 0.35, 1)[edge]
    ramp = np.clip((alpha - low) / (high - low), 0, 1)
    alpha = np.where(alpha < high, alpha * ramp, alpha)
    return Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), "RGBA")


def quantize(image: Image.Image) -> Image.Image:
    """Reduce an RGBA image to 256 colors with alpha, which keeps edges smooth."""
    return imagequant.quantize_pil_image(image, dithering_level=0.8, max_colors=256)


def cover(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Scale an image to fill a size without stretching it, and crop the overflow evenly."""
    scale = max(size[0] / image.width, size[1] / image.height)
    resized = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    left, top = (resized.width - size[0]) // 2, (resized.height - size[1]) // 2
    return resized.crop((left, top, left + size[0], top + size[1]))


def actors(source: Path) -> list[dict[str, object]]:
    """Bake every actor sheet into an atlas of fixed canvases, and return its manifest rows."""
    manifest = json.loads((source / "actors" / "manifest.json").read_text())
    rows = []
    for entry in manifest["actors"]:
        group = entry["group"]
        canvas = CANVAS[group]
        sheet = clean(Image.open(source / "actors" / entry["file"]), entry["key"] in HALO)
        cell_w, cell_h = entry["cell_size"]
        scale = entry["scale"] * canvas / entry["canvas"]
        pivot_x, pivot_y = entry["pivot"]
        atlas = Image.new("RGBA", (canvas * COLUMNS, canvas * ROWS))
        for row in range(ROWS):
            for column in range(COLUMNS):
                cell = sheet.crop(
                    (column * cell_w, row * cell_h, (column + 1) * cell_w, (row + 1) * cell_h)
                )
                size = (round(cell_w * scale), round(cell_h * scale))
                frame = cell.resize(size, Image.LANCZOS)
                x = round(canvas / 2 - pivot_x * scale)
                y = round(canvas - pivot_y * scale)
                tile = Image.new("RGBA", (canvas, canvas))
                tile.alpha_composite(frame, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))
                atlas.alpha_composite(tile, (column * canvas, row * canvas))
        name = f"{GROUP[group]}-{entry['index']:02d}.png"
        quantize(atlas).save(OUT / "actors" / name, optimize=False)
        # A small portrait from the first idle frame, so menus never load a whole atlas
        idle = atlas.crop((0, 0, canvas, canvas))
        idle = idle.crop(idle.getchannel("A").point(lambda a: 255 if a >= 60 else 0).getbbox())
        height = PORTRAIT[group]
        idle = idle.resize((round(idle.width * height / idle.height), height), Image.LANCZOS)
        quantize(idle).save(OUT / "portraits" / name)
        rows.append(
            {"group": GROUP[group], "index": entry["index"], "file": name, "canvas": canvas}
        )
        print(f"  {name}")
    return rows


def realms(source: Path) -> None:
    """Cut the twelve realm backdrops from the two world sheets."""
    index = 0
    for name in ("worlds.png", "worlds-expansion.png"):
        sheet = Image.open(source / "images" / name).convert("RGB")
        width, height = sheet.width // 2, sheet.height // 3
        for i in range(6):
            cell = sheet.crop(
                (i % 2 * width, i // 2 * height, (i % 2 + 1) * width, (i // 2 + 1) * height)
            )
            backdrop = cover(cell, SCENE)
            if cell.height < SCENE[1] / 2:
                # The wide cells are scaled up a lot, so soften them into a depth of field
                backdrop = backdrop.filter(ImageFilter.GaussianBlur(1.6))
            backdrop.save(OUT / "realms" / f"realm-{index:02d}.jpg", quality=84, optimize=True)
            index += 1
    print("  12 realm backdrops")


def ledges(source: Path) -> None:
    """Cut the twelve ledge strips from the platform sheets, trimmed to their opaque part."""
    index = 0
    for name in ("platforms.png", "platforms-expansion.png"):
        sheet = Image.open(source / "images" / name).convert("RGBA")
        for i in range(6):
            band = sheet.crop((0, i * sheet.height // 6, sheet.width, (i + 1) * sheet.height // 6))
            mask = band.getchannel("A").point(lambda value: 255 if value >= 100 else 0)
            strip = band.crop(mask.getbbox())
            width = round(strip.width / strip.height * LEDGE_HEIGHT)
            strip = strip.resize((width, LEDGE_HEIGHT), Image.LANCZOS)
            quantize(strip).save(OUT / "ledges" / f"ledge-{index:02d}.png")
            index += 1
    print("  12 ledges")


def main() -> None:
    """Rebuild the assets folder from a source folder."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path, help="the source assets folder")
    source = parser.parse_args().source.resolve()
    for folder in ("actors", "portraits", "realms", "ledges"):
        shutil.rmtree(OUT / folder, ignore_errors=True)
        (OUT / folder).mkdir(parents=True)
    print("Building assets")
    rows = actors(source)
    (OUT / "actors" / "actors.json").write_text(json.dumps({"actors": rows}, indent=2) + "\n")
    realms(source)
    ledges(source)
    (OUT / "images").mkdir(exist_ok=True)
    cover(Image.open(source / "images" / "title-riftguard.png").convert("RGB"), SCENE).save(
        OUT / "images" / "cover.jpg", quality=86, optimize=True
    )
    print(f"Done: {sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file()) // 1024} KB")


if __name__ == "__main__":
    main()

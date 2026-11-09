"""Generate standard favicon assets from the Kuri logo mark."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
SOURCE = PUBLIC / "k-logo1.png"


def yellow_plate_bbox(img: Image.Image) -> tuple[int, int, int, int]:
    """Bounding box of the mustard-yellow logo plate (excludes tagline)."""
    rgba = img.convert("RGBA")
    pixels = rgba.load()
    w, h = rgba.size
    left, top, right, bottom = w, h, 0, 0
    found = False
    # Mustard plate is ~#FBAE17; ignore white tagline and teal mark fill.
    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if a > 200 and r > 200 and g > 130 and b < 80:
                found = True
                left = min(left, x)
                top = min(top, y)
                right = max(right, x)
                bottom = max(bottom, y)
    if not found:
        raise RuntimeError("Yellow logo plate not found")
    return left, top, right, bottom


def make_square_icon(src: Image.Image, pad_ratio: float = 0.1) -> Image.Image:
    """Crop to yellow mark only and pad into a square on black."""
    left, top, right, bottom = yellow_plate_bbox(src)
    cropped = src.crop((left, top, right + 1, bottom + 1)).convert("RGBA")

    # Composite onto black so transparent logo corners become solid.
    flat = Image.new("RGBA", cropped.size, (0, 0, 0, 255))
    flat.paste(cropped, (0, 0), cropped)

    cw, ch = flat.size
    side = max(cw, ch)
    pad = int(side * pad_ratio)
    canvas_side = side + pad * 2
    canvas = Image.new("RGBA", (canvas_side, canvas_side), (0, 0, 0, 255))
    canvas.paste(flat, (pad + (side - cw) // 2, pad + (side - ch) // 2))
    return canvas


def save_png(icon: Image.Image, size: int, path: Path) -> None:
    resized = icon.resize((size, size), Image.Resampling.LANCZOS)
    # Flatten onto black for browsers that mishandle alpha in favicons
    out = Image.new("RGBA", (size, size), (0, 0, 0, 255))
    out.paste(resized, (0, 0), resized)
    out.convert("RGB").save(path, format="PNG", optimize=True)
    print(f"wrote {path.relative_to(ROOT)} ({size}x{size})")


def save_ico(icon: Image.Image, path: Path, sizes: list[int]) -> None:
    # Pillow builds multi-size ICOs from the source via the sizes= argument.
    largest = max(sizes)
    resized = icon.resize((largest, largest), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (largest, largest), (0, 0, 0, 255))
    out.paste(resized, (0, 0), resized)
    out.save(path, format="ICO", sizes=[(s, s) for s in sizes])
    with Image.open(path) as verify:
        print(f"wrote {path.relative_to(ROOT)} sizes={sorted(verify.info.get('sizes', set()))}")


def main() -> None:
    src = Image.open(SOURCE)
    print(f"source {SOURCE.name}: {src.size}")
    icon = make_square_icon(src)
    print(f"icon square: {icon.size}")

    # Preview for verification
    preview = PUBLIC / "_favicon-kuri-preview.png"
    icon.resize((256, 256), Image.Resampling.LANCZOS).save(preview)
    print(f"wrote {preview.relative_to(ROOT)}")

    # Google recommends multiples of 48px; also ship common browser sizes
    save_png(icon, 48, PUBLIC / "favicon-48x48.png")
    save_png(icon, 192, PUBLIC / "favicon-192x192.png")
    save_png(icon, 512, PUBLIC / "favicon-512x512.png")
    save_png(icon, 180, PUBLIC / "apple-touch-icon.png")

    # Multi-resolution ICO used by Google / legacy browsers at /favicon.ico
    save_ico(icon, PUBLIC / "favicon.ico", [16, 32, 48])

    # Web app manifest for installable / richer crawlers
    manifest = PUBLIC / "site.webmanifest"
    manifest.write_text(
        """{
  "name": "Kuri Mothers Health Solution",
  "short_name": "Kuri",
  "icons": [
    {
      "src": "/favicon-192x192.png",
      "sizes": "192x192",
      "type": "image/png"
    },
    {
      "src": "/favicon-512x512.png",
      "sizes": "512x512",
      "type": "image/png"
    }
  ],
  "theme_color": "#000000",
  "background_color": "#000000",
  "display": "standalone"
}
""",
        encoding="utf-8",
    )
    print(f"wrote {manifest.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

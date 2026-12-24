#!/usr/bin/env python3
"""Prepare Ayush's GitHub profile photo into a silver-on-dark etched ASCII SVG."""
from __future__ import annotations

import html
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "source-photo.png"
PREPPED = ROOT / "assets" / "source-prepped.png"
ASCII_OUT = ROOT / "assets" / "ayush-ascii.svg"

COLS = 180
ART_W_TARGET = 800
CELL_W = ART_W_TARGET / COLS
CELL_H = CELL_W * 15 / 8
ROWS = round(COLS * 8 / 15)
# Sparse -> dense silver characters on obsidian #0d1016
RAMP = " .`:-=+*cs#%@"


def prep_photo() -> Image.Image:
    im = Image.open(SRC).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)

    # Crop tightly around Ayush inside the 439x439 GitHub avatar
    y_min, y_max = 175, 378
    x_min, x_max = 104, 290
    crop = arr[y_min:y_max, x_min:x_max, :]
    r, g, b = crop[:, :, 0], crop[:, :, 1], crop[:, :, 2]
    gray = 0.299 * r + 0.587 * g + 0.114 * b

    yy_full = np.arange(y_min, y_max)[:, None].astype(np.float32)
    xx_full = np.arange(x_min, x_max)[None, :].astype(np.float32)
    dist_circle = np.sqrt((xx_full - 219.5) ** 2 + (yy_full - 237.5) ** 2)
    in_circle = dist_circle < 139.0

    warmth = r - b
    in_head_zone = (((xx_full - 218.0) / 56.0) ** 2 + ((yy_full - 241.0) / 58.0) ** 2) <= 1.0
    head_fg = in_head_zone & ((gray < 178.0) | ((warmth > 16.0) & (gray < 215.0)))

    t_shirt = np.clip((yy_full - 270.0) / 85.0, 0.0, 1.0)
    left_bound = 166.0 - 58.0 * t_shirt
    right_bound = 224.0 + 26.0 * t_shirt
    in_shirt_zone = (yy_full >= 266.0) & (xx_full >= left_bound) & (xx_full <= right_bound) & in_circle
    shirt_fg = in_shirt_zone & (gray < 236.0)

    raw_mask = ((head_fg | shirt_fg) & in_circle).astype(np.uint8) * 255
    mask_im = Image.fromarray(raw_mask, mode="L")
    mask_im = mask_im.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    mask_im = mask_im.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    mask = np.asarray(mask_im, dtype=np.float32) / 255.0

    bust_fade = np.clip((368.0 - yy_full) / 38.0, 0.0, 1.0)
    circle_fade = np.clip((139.0 - dist_circle) / 9.0, 0.0, 1.0)
    keep_mask = mask * bust_fade * circle_fade

    gray_im = Image.fromarray(np.clip(gray, 0, 255).astype(np.uint8), mode="L")
    smooth_im = gray_im.filter(ImageFilter.MedianFilter(size=3))
    smooth = np.asarray(smooth_im, dtype=np.float32)

    # Stretch luminance over subject: dark hair/beard -> low, lit face & white shirt -> high
    subj_vals = smooth[keep_mask > 0.5]
    lo, hi = np.percentile(subj_vals, [3, 96])
    lum = np.clip((smooth - lo) / max(hi - lo, 1.0), 0.0, 1.0)

    # Subtle edge/highlight enhancement so profile nose, lips, ear, collar folds, and hair outline read crisply
    fine = np.asarray(smooth_im.filter(ImageFilter.GaussianBlur(radius=1.0)), dtype=np.float32)
    coarse = np.asarray(smooth_im.filter(ImageFilter.GaussianBlur(radius=4.5)), dtype=np.float32)
    # Bright highlights + crisp dark creases
    detail = np.clip((fine - coarse) / 38.0, -0.35, 0.35)
    lum = np.clip(lum + 0.35 * detail, 0.0, 1.0)

    # Give dark hair inside the foreground mask a subtle silver floor (0.20) so the full head silhouette
    # reads cleanly against obsidian #0d1016, while face/shirt shine up to 1.0!
    # Keep eyes/beard/collar-shadow dark (~0.10-0.18) for sculptural contrast.
    sil_edge = np.asarray(
        mask_im.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(radius=1.0)),
        dtype=np.float32,
    ) / 255.0
    lum = np.clip(0.16 + 0.84 * np.power(lum, 0.92) + 0.22 * sil_edge, 0.0, 1.0)

    # Composite onto pure black (0) outside the feathered subject mask
    mask_soft = np.asarray(
        Image.fromarray(np.clip(keep_mask * 255, 0, 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(radius=1.8)),
        dtype=np.float32,
    ) / 255.0
    comp = (lum * 255.0) * mask_soft

    # Crop square around non-zero subject pixels
    ys, xs = np.where(comp > 12)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    side = max(x1 - x0, y1 - y0) + 26
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    canvas = np.zeros((side, side), dtype=np.uint8)
    bx0, by0 = cx - side // 2, cy - side // 2
    sx0, sy0 = max(bx0, 0), max(by0, 0)
    sx1, sy1 = min(bx0 + side, comp.shape[1]), min(by0 + side, comp.shape[0])
    canvas[sy0 - by0 : sy1 - by0, sx0 - bx0 : sx1 - bx0] = comp[sy0:sy1, sx0:sx1].astype(np.uint8)

    res = Image.fromarray(canvas, mode="L")
    res.save(PREPPED)
    print(f"Wrote {PREPPED} ({res.size})")
    return res


def make_ascii(im: Image.Image) -> None:
    im = ImageEnhance.Contrast(im).enhance(1.12)
    im = im.resize((COLS, ROWS), Image.LANCZOS)
    px = im.load()

    dark_floor = 0.08
    art_top = 37.0

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="840" height="860" viewBox="0 0 840 860" '
        f'font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace">'
    ]
    for y in range(ROWS):
        chars = []
        for x in range(COLS):
            lum = px[x, y] / 255.0
            if lum <= dark_floor:
                chars.append(" ")
            else:
                norm = (lum - dark_floor) / (1.0 - dark_floor)
                idx = int(norm * (len(RAMP) - 1) + 0.5)
                idx = max(1, min(len(RAMP) - 1, idx))
                chars.append(RAMP[idx])
        txt = html.escape("".join(chars))
        yy = art_top + (y + 1) * CELL_H
        lines.append(
            f'<text xml:space="preserve" x="20" y="{yy:.2f}" fill="#dce2ee" '
            f'font-size="7.2" textLength="800" lengthAdjust="spacing">{txt}</text>'
        )
    lines.append("</svg>")
    ASCII_OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {ASCII_OUT} ({ROWS} rows x {COLS} cols)")


if __name__ == "__main__":
    prepped = prep_photo()
    make_ascii(prepped)

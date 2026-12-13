#!/usr/bin/env python3
"""
Pure-Python anti-aliased SDF renderer for the custom geometric Resume Matcher app icon.
Zero external dependencies (uses only math, os, struct, zlib).
Generates:
  - assets/icon.png (512x512 master icon)
  - public/app-icon.png (512x512 web/touch icon)
  - assets/android-icons/mipmap-{mdpi,hdpi,xhdpi,xxhdpi,xxxhdpi}/ic_launcher*.png
"""

import math
import os
import struct
import zlib

# Exact brand palette matching #rm-logo-mark
BG_TOP = (255, 255, 255, 255)
BG_BOT = (241, 245, 249, 255)
BACK_FILL = (226, 232, 240, 255)   # #E2E8F0
BACK_STROKE = (148, 163, 184, 255) # #94A3B8
FRONT_FILL = (255, 255, 255, 255)  # #FFFFFF
FRONT_STROKE = (15, 23, 42, 255)   # #0F172A
NOTCH_FILL = (239, 246, 255, 255)  # #EFF6FF
COBALT = (37, 99, 235, 255)        # #2563EB


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else (hi if v > hi else v)


def sd_rounded_box(px, py, cx, cy, hw, hh, r):
    qx = abs(px - cx) - (hw - r)
    qy = abs(py - cy) - (hh - r)
    outside = math.hypot(max(qx, 0.0), max(qy, 0.0))
    inside = min(max(qx, qy), 0.0)
    return outside + inside - r


def sd_segment(px, py, ax, ay, bx, by):
    pax, pay = px - ax, py - ay
    bax, bay = bx - ax, by - ay
    h = clamp((pax * bax + pay * bay) / (bax * bax + bay * bay + 1e-12))
    return math.hypot(pax - bax * h, pay - bay * h)


def blend(dst, src, alpha):
    if alpha <= 0.0:
        return dst
    if alpha >= 1.0 and src[3] == 255:
        return src
    sa = (src[3] / 255.0) * alpha
    da = dst[3] / 255.0
    out_a = sa + da * (1.0 - sa)
    if out_a <= 1e-6:
        return (0, 0, 0, 0)
    r = (src[0] * sa + dst[0] * da * (1.0 - sa)) / out_a
    g = (src[1] * sa + dst[1] * da * (1.0 - sa)) / out_a
    b = (src[2] * sa + dst[2] * da * (1.0 - sa)) / out_a
    return (int(r + 0.5), int(g + 0.5), int(b + 0.5), int(out_a * 255.0 + 0.5))


def render_icon(size, mode="square"):
    """
    mode:
      - 'square': crisp white-to-alabaster full square icon (ic_launcher.png / master)
      - 'round': circular clipped icon (ic_launcher_round.png)
      - 'foreground': transparent background with 62% safe-zone icon (ic_launcher_foreground.png)
    """
    # Coordinate space maps normalized canvas [0..36] inside padding
    if mode == "foreground":
        scale_box = 0.58
    elif mode == "round":
        scale_box = 0.72
    else:
        scale_box = 0.76

    aa = 1.25 / (size * scale_box / 36.0)
    half_s = size / 2.0
    inv_scale = 36.0 / (size * scale_box)

    raw = bytearray()
    for y in range(size):
        raw.append(0)  # PNG filter type 0
        ny = y / max(1, size - 1)
        vy = (y + 0.5 - half_s) * inv_scale + 18.0
        for x in range(size):
            vx = (x + 0.5 - half_s) * inv_scale + 18.0

            # Base background
            if mode == "foreground":
                col = (0, 0, 0, 0)
            else:
                bg_r = int(BG_TOP[0] + (BG_BOT[0] - BG_TOP[0]) * ny)
                bg_g = int(BG_TOP[1] + (BG_BOT[1] - BG_TOP[1]) * ny)
                bg_b = int(BG_TOP[2] + (BG_BOT[2] - BG_TOP[2]) * ny)
                col = (bg_r, bg_g, bg_b, 255)

            # 1) Back Job Spec card: x=4..22, y=4..26 (center 13, 15, hw 9, hh 11, r 4.5)
            d_back = sd_rounded_box(vx, vy, 13.0, 15.0, 9.0, 11.0, 4.5)
            a_back_fill = clamp(0.5 - d_back / aa)
            if a_back_fill > 0.0:
                col = blend(col, BACK_FILL, a_back_fill)

            a_back_stroke = clamp(0.5 - (abs(d_back) - 0.78) / aa)
            if a_back_stroke > 0.0:
                col = blend(col, BACK_STROKE, a_back_stroke)

            # Back card micro-lines
            d_l1 = sd_segment(vx, vy, 8.0, 10.0, 15.0, 10.0) - 0.78
            d_l2 = sd_segment(vx, vy, 8.0, 14.5, 13.0, 14.5) - 0.78
            a_lines = clamp(0.5 - min(d_l1, d_l2) / aa)
            if a_lines > 0.0:
                col = blend(col, BACK_STROKE, a_lines)

            # 2) Subtle drop shadow behind front card
            d_shadow = sd_rounded_box(vx, vy, 22.5, 22.0, 9.5, 11.0, 4.5)
            if d_shadow < 2.6:
                sh_a = clamp(1.0 - max(d_shadow, 0.0) / 2.6) * 0.14
                col = blend(col, (15, 23, 42, 255), sh_a)

            # 3) Front Candidate CV card: x=13..32, y=10..32 (center 22.5, 21, hw 9.5, hh 11, r 4.5)
            d_front = sd_rounded_box(vx, vy, 22.5, 21.0, 9.5, 11.0, 4.5)
            a_front_fill = clamp(0.5 - d_front / aa)
            if a_front_fill > 0.0:
                col = blend(col, FRONT_FILL, a_front_fill)

            # Soft cobalt notch inside front card: x=15.5..29.5, y=14.5..27 (center 22.5, 20.75, hw 7, hh 6.25, r 3)
            d_notch = sd_rounded_box(vx, vy, 22.5, 20.75, 7.0, 6.25, 3.0)
            a_notch = clamp(0.5 - d_notch / aa)
            if a_notch > 0.0:
                col = blend(col, NOTCH_FILL, a_notch)

            # Front card crisp obsidian border
            a_front_stroke = clamp(0.5 - (abs(d_front) - 0.9) / aa)
            if a_front_stroke > 0.0:
                col = blend(col, FRONT_STROKE, a_front_stroke)

            # 4) Crisp Cobalt Alignment Checkmark: (18.6, 20.9) -> (21.1, 23.4) -> (26.4, 17.8)
            d_c1 = sd_segment(vx, vy, 18.6, 20.9, 21.1, 23.4) - 1.15
            d_c2 = sd_segment(vx, vy, 21.1, 23.4, 26.4, 17.8) - 1.15
            a_check = clamp(0.5 - min(d_c1, d_c2) / aa)
            if a_check > 0.0:
                col = blend(col, COBALT, a_check)

            # Circular mask for ic_launcher_round
            if mode == "round":
                dist_c = math.hypot(x + 0.5 - half_s, y + 0.5 - half_s) - (half_s - 1.0)
                mask = clamp(0.5 - dist_c / 1.2)
                col = (col[0], col[1], col[2], int(col[3] * mask + 0.5))

            raw.extend(col)

    return encode_png(size, size, bytes(raw))


def png_chunk(chunk_type, data):
    chunk = chunk_type + data
    return struct.pack("!I", len(data)) + chunk + struct.pack("!I", zlib.crc32(chunk) & 0xFFFFFFFF)


def encode_png(width, height, raw_scanlines):
    ihdr = struct.pack("!IIBBBBB", width, height, 8, 6, 0, 0, 0)  # 8-bit RGBA
    idat = zlib.compress(raw_scanlines, level=9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", ihdr)
        + png_chunk(b"IDAT", idat)
        + png_chunk(b"IEND", b"")
    )


def save(path, png_bytes):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png_bytes)
    print(f"Generated {path} ({len(png_bytes):,} bytes)")


def main():
    master = render_icon(512, "square")
    save("assets/icon.png", master)
    save("public/app-icon.png", master)

    densities = [
        ("mipmap-mdpi", 48, 108),
        ("mipmap-hdpi", 72, 162),
        ("mipmap-xhdpi", 96, 216),
        ("mipmap-xxhdpi", 144, 324),
        ("mipmap-xxxhdpi", 192, 432),
    ]

    for folder, legacy_px, fg_px in densities:
        base = os.path.join("assets", "android-icons", folder)
        save(os.path.join(base, "ic_launcher.png"), render_icon(legacy_px, "square"))
        save(os.path.join(base, "ic_launcher_round.png"), render_icon(legacy_px, "round"))
        save(os.path.join(base, "ic_launcher_foreground.png"), render_icon(fg_px, "foreground"))


if __name__ == "__main__":
    main()

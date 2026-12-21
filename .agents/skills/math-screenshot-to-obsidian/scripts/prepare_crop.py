#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Crop, scale or tile screenshots before vision recognition.

Requires Pillow:  pip install pillow
Examples:
    python prepare_crop.py page.png --info
    python prepare_crop.py page.png --out crop.png --box 120,80,1520,860 --scale 2
    python prepare_crop.py page.png --outdir tiles --grid 2x2 --scale 1.5
--box uses source-image pixels: x0,y0,x1,y1 (origin at top-left).
Prints a JSON summary; writes files only where told.
"""
import argparse
import json
import os
import re
import sys


def require_pillow():
    try:
        from PIL import Image
        return Image
    except ImportError:
        print('ERROR: Pillow is not installed. Install it with: pip install pillow', file=sys.stderr)
        sys.exit(2)


def parse_box(value, width, height):
    parts = [p.strip() for p in value.split(',')]
    if len(parts) != 4:
        raise ValueError('--box needs four integers: x0,y0,x1,y1')
    try:
        x0, y0, x1, y1 = [int(float(p)) for p in parts]
    except ValueError:
        raise ValueError('--box coordinates must be numbers')
    if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
        raise ValueError('--box %s is outside image bounds %dx%d or not ordered x0<x1, y0<y1' % (value, width, height))
    return x0, y0, x1, y1


def parse_grid(value):
    m = re.match(r'^\s*(\d+)\s*[xX×]\s*(\d+)\s*$', value)
    if not m:
        raise ValueError('--grid must look like ROWSxCOLS, e.g. 2x2')
    rows, cols = int(m.group(1)), int(m.group(2))
    if rows < 1 or cols < 1 or rows > 12 or cols > 12:
        raise ValueError('--grid rows/cols must be between 1 and 12')
    return rows, cols


def resize_image(Image, img, scale):
    if abs(scale - 1.0) < 1e-9:
        return img
    w, h = img.size
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    resample = getattr(getattr(Image, 'Resampling', Image), 'LANCZOS')
    return img.resize((nw, nh), resample)


def save_image(img, path):
    parent = os.path.dirname(os.path.abspath(path))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    ext = os.path.splitext(path)[1].lower()
    if ext in ('.jpg', '.jpeg') and img.mode in ('RGBA', 'LA', 'P'):
        img = img.convert('RGB')
    img.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Crop/scale/tile screenshots for vision recognition.')
    ap.add_argument('input', help='source image path')
    ap.add_argument('--info', action='store_true', help='print image size and exit')
    ap.add_argument('--out', help='output file for a single crop/scale')
    ap.add_argument('--box', help='crop box x0,y0,x1,y1 in source pixels (default: full image)')
    ap.add_argument('--outdir', help='output directory for --grid tiles')
    ap.add_argument('--grid', help='ROWSxCOLS equal tiles, e.g. 2x2 (requires --outdir)')
    ap.add_argument('--scale', type=float, default=1.0, help='scale factor after crop (default 1.0, max 4.0)')
    args = ap.parse_args(argv)

    Image = require_pillow()
    if not os.path.isfile(args.input):
        print('ERROR: input not found: %s' % args.input, file=sys.stderr)
        return 2
    if not (0.1 <= args.scale <= 4.0):
        print('ERROR: --scale must be between 0.1 and 4.0', file=sys.stderr)
        return 2

    try:
        img = Image.open(args.input)
        img.load()
    except Exception as e:
        print('ERROR: cannot open image %s: %s' % (args.input, e), file=sys.stderr)
        return 2
    width, height = img.size

    if args.info:
        print(json.dumps({
            'path': os.path.abspath(args.input), 'width': width, 'height': height,
            'mode': img.mode, 'format': img.format,
        }, ensure_ascii=False, indent=2))
        return 0

    if args.grid and args.out:
        print('ERROR: use either --out (single crop) or --outdir + --grid (tiles), not both', file=sys.stderr)
        return 2
    if args.grid and not args.outdir:
        print('ERROR: --grid requires --outdir', file=sys.stderr)
        return 2
    if args.outdir and not args.grid:
        print('ERROR: --outdir requires --grid ROWSxCOLS', file=sys.stderr)
        return 2
    if not args.out and not args.outdir:
        print('ERROR: give --info, --out or --outdir + --grid', file=sys.stderr)
        return 2

    outputs = []
    try:
        if args.grid:
            rows, cols = parse_grid(args.grid)
            os.makedirs(args.outdir, exist_ok=True)
            stem = os.path.splitext(os.path.basename(args.input))[0]
            for r in range(rows):
                y0 = int(round(r * height / rows))
                y1 = int(round((r + 1) * height / rows))
                for c in range(cols):
                    x0 = int(round(c * width / cols))
                    x1 = int(round((c + 1) * width / cols))
                    if x1 <= x0 or y1 <= y0:
                        continue
                    tile = img.crop((x0, y0, x1, y1))
                    tile = resize_image(Image, tile, args.scale)
                    out = os.path.join(args.outdir, '%s_r%dc%d.png' % (stem, r + 1, c + 1))
                    save_image(tile, out)
                    outputs.append({'path': os.path.abspath(out), 'box': [x0, y0, x1, y1], 'size': list(tile.size)})
        else:
            box = parse_box(args.box, width, height) if args.box else (0, 0, width, height)
            result = img.crop(box)
            result = resize_image(Image, result, args.scale)
            save_image(result, args.out)
            outputs.append({'path': os.path.abspath(args.out), 'box': list(box), 'size': list(result.size)})
    except ValueError as e:
        print('ERROR: %s' % e, file=sys.stderr)
        return 2

    print(json.dumps({
        'input': os.path.abspath(args.input), 'source_size': [width, height],
        'scale': args.scale, 'outputs': outputs,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())

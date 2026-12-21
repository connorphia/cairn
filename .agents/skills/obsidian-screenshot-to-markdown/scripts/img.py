#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""img.py —— 截图识别用的放大镜与尺子。

只依赖 Pillow（pip install pillow）。每个子命令输出一行 JSON，方便任何 harness 解析。

子命令
  info    IMAGE                            尺寸、模式，并建议是否需要切分或放大
  clip    --out OUT.png                    把剪贴板里的图片存成 PNG
  grid    IMAGE --out OUT.png [--step N]   叠加带坐标标签的网格，帮助读出像素坐标
  tile    IMAGE --outdir DIR [--n N] [--overlap PX] [--max-height PX]
                                          切成带重叠的横条（大图被模型降采样会丢小字，逐条读更准）
  upscale IMAGE --out OUT.png [--factor F] 放大（Lanczos）
  crop    IMAGE --out OUT.png --box x0,y0,x1,y1 [--nbox x0,y0,x1,y1]
                                          [--factor F] [--trim] [--pad PX] [--tol N]

不指定输出位置时，结果写到系统临时目录下的 obsidian-screenshot-to-markdown/<原图名>/。
--out 只给文件名（如 --out r3.png）时也写到这里，不落到当前目录——当前目录往往就是笔记库根目录，
中间产物落进去会被 Obsidian 当附件索引；要在原图旁边生成文件更不可能（原图可能就在笔记库的附件目录里）。
要放到别处，--out 写出目录。每个子命令的 JSON 输出里，out 是实际写入的绝对路径。

坐标一律是像素 [x0, y0, x1, y1]：左上角为原点，右下角不包含在内。
--nbox 接受 0~1 的归一化坐标（x 乘宽、y 乘高）。
--trim 会按四角的颜色判定背景并裁掉多余的白边，再加 --pad（默认 12）像素的留白——
模型给出的坐标通常有百分之几的误差，所以裁图时宁可把框放大一点，再让 --trim 收边。
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFont
except ImportError:  # pragma: no cover - 取决于环境
    sys.exit("缺少 Pillow。安装：pip install pillow（或 uv pip install pillow）")

# 多数视觉模型会把长边压到 1600px 左右；超过这个尺寸，小字号和上下标就容易糊
RECOMMENDED_LONG_EDGE = 1600
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}


def emit(**kw) -> None:
    print(json.dumps(kw, ensure_ascii=False))


def open_flat(path: str) -> Image.Image:
    """打开图片并铺平透明通道（截图可能带 alpha），统一成 RGB。返回的图片与原文件句柄无关。"""
    with Image.open(path) as src:
        im = src.convert("RGBA") if src.mode in ("RGBA", "LA", "P") else src.convert("RGB")
    if im.mode == "RGBA":
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    return im



def workdir(image: str) -> Path:
    """中间产物的默认目录：系统临时目录下按原图名分文件夹。绝不往原图旁边写文件——
    原图可能就在用户的笔记库附件目录里。"""
    d = Path(tempfile.gettempdir()) / "obsidian-screenshot-to-markdown" / Path(image).stem
    d.mkdir(parents=True, exist_ok=True)
    return d



def resolve_out(a_out: str, image: str = "") -> Path:
    """把 --out 解析成实际写入的路径。只给文件名（不带目录）时放进工作目录，而不是当前目录——
    harness 的当前目录通常就是笔记库根目录。带了目录的路径（包括相对路径）照给定的写法。"""
    out = Path(a_out)
    if out.parent != Path("."):
        return out
    if image:
        return workdir(image) / out.name
    d = Path(tempfile.gettempdir()) / "obsidian-screenshot-to-markdown"
    d.mkdir(parents=True, exist_ok=True)
    return d / out.name


def load_font(size: int):
    for cand in ("C:/Windows/Fonts/arial.ttf",
                 "/System/Library/Fonts/Helvetica.ttc",
                 "/System/Library/Fonts/Supplemental/Arial.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "/usr/share/fonts/TTF/DejaVuSans.ttf"):
        if os.path.exists(cand):
            try:
                return ImageFont.truetype(cand, size)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size=size)  # Pillow >= 10.1
    except TypeError:
        return ImageFont.load_default()


def autotrim(im: Image.Image, pad: int, tol: int):
    """返回内容包围盒 (x0, y0, x1, y1)。背景色取自四角中出现最多的颜色。"""
    w, h = im.size
    corners = [im.getpixel((x, y)) for x, y in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
    bg = max(set(corners), key=corners.count)
    diff = ImageChops.difference(im, Image.new("RGB", im.size, bg))
    r, g, b = diff.split()
    diff = ImageChops.lighter(ImageChops.lighter(r, g), b)  # 任一通道差异明显即视为内容
    bbox = diff.point(lambda p: 255 if p > tol else 0).getbbox()
    if not bbox:
        return 0, 0, w, h
    l, t, r_, b_ = bbox
    return max(0, l - pad), max(0, t - pad), min(w, r_ + pad), min(h, b_ + pad)


def parse_box(s: str) -> list:
    parts = [float(v) for v in s.split(",")]
    if len(parts) != 4:
        raise SystemExit("--box / --nbox 需要 4 个数字：x0,y0,x1,y1")
    return parts


def clamp_box(im: Image.Image, box) -> list:
    x0, y0, x1, y1 = box
    if x1 <= x0 or y1 <= y0:
        raise SystemExit(f"坐标框无效（需要 x1 > x0 且 y1 > y0）：{box}")
    return [max(0, math.floor(x0)), max(0, math.floor(y0)),
            min(im.width, math.ceil(x1)), min(im.height, math.ceil(y1))]


# ---------------------------------------------------------------- 子命令

def cmd_info(a) -> int:
    with Image.open(a.image) as im:
        w, h = im.size
        mode, fmt, dpi = im.mode, im.format, im.info.get("dpi")
    long_edge = max(w, h)
    if long_edge > RECOMMENDED_LONG_EDGE:
        advice = "tile"
        note = (f"长边 {long_edge}px 超过 {RECOMMENDED_LONG_EDGE}px，模型多半会降采样；"
                "建议 tile 后逐条读，密集区域再 crop 放大")
    elif long_edge < 800:
        advice = "upscale"
        note = f"长边 {long_edge}px 偏小；建议 upscale --factor 2"
    else:
        advice = "ok"
        note = "尺寸适中，可直接读；公式、表格等密集区域按需 crop 放大"
    emit(path=str(Path(a.image).resolve()), width=w, height=h, mode=mode,
         format=fmt, dpi=[round(float(d)) for d in dpi] if dpi else None,
         long_edge=long_edge, advice=advice, note=note)
    return 0


def cmd_clip(a) -> int:
    out = resolve_out(a.out)
    got, err = None, None
    try:
        from PIL import ImageGrab
        got = ImageGrab.grabclipboard()
    except Exception as exc:  # 平台不支持时抛 NotImplementedError 等
        err = exc
    if isinstance(got, Image.Image):
        out.parent.mkdir(parents=True, exist_ok=True)
        got.save(out, "PNG")
        emit(out=str(out.resolve()), width=got.width, height=got.height, source="clipboard")
        return 0
    if isinstance(got, list) and got:  # 剪贴板里是文件列表：取第一张图片
        for p in got:
            if Path(p).suffix.lower() in IMAGE_EXTS:
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, out)
                emit(out=str(out.resolve()), copied_from=p)
                return 0
        sys.exit("剪贴板里的文件不是图片。")
    # Linux 等平台 ImageGrab 读不到剪贴板：试 wl-paste / xclip
    for cmd in (["wl-paste", "-t", "image/png"], ["xclip", "-selection", "clipboard", "-t", "image/png", "-o"]):
        try:
            data = subprocess.run(cmd, capture_output=True, check=True).stdout
        except (OSError, subprocess.CalledProcessError):
            continue
        if data:
            with Image.open(io.BytesIO(data)) as pic:
                pic = pic.convert("RGB")
            out.parent.mkdir(parents=True, exist_ok=True)
            pic.save(out, "PNG")
            emit(out=str(out.resolve()), width=pic.width, height=pic.height, source="clipboard")
            return 0
    sys.exit(f"剪贴板里没有图片（先截图，再运行本命令）。{f'（{err}）' if err else ''}")


def cmd_grid(a) -> int:
    im = open_flat(a.image)
    draw = ImageDraw.Draw(im, "RGBA")
    step = a.step
    font = load_font(max(12, min(18, step // 5)))
    w, h = im.size
    for x in range(0, w + 1, step):
        major = x % (step * 5) == 0
        draw.line([(x, 0), (x, h)], fill=(230, 30, 30, 95 if major else 55), width=2 if major else 1)
        if x:
            tw, th = draw.textlength(str(x), font=font), 18
            draw.rectangle([x + 3, 3, x + 3 + tw + 6, 3 + th], fill=(255, 255, 255, 205))
            draw.text((x + 6, 3), str(x), fill=(190, 0, 0, 255), font=font)
    for y in range(0, h + 1, step):
        major = y % (step * 5) == 0
        draw.line([(0, y), (w, y)], fill=(230, 30, 30, 95 if major else 55), width=2 if major else 1)
        if y:
            tw, th = draw.textlength(str(y), font=font), 18
            draw.rectangle([3, y + 3, 3 + tw + 6, y + 3 + th], fill=(255, 255, 255, 205))
            draw.text((6, y + 3), str(y), fill=(190, 0, 0, 255), font=font)
    out = resolve_out(a.out, a.image)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "PNG")
    emit(out=str(out.resolve()), width=w, height=h, step=step)
    return 0


def cmd_tile(a) -> int:
    im = open_flat(a.image)
    w, h = im.size
    n = a.n if a.n else max(1, math.ceil(h / a.max_height))
    n = max(1, min(n, h))
    overlap = a.overlap
    # 每条高度 t：n 条覆盖全高且相邻两条各重叠 overlap 像素
    t = math.ceil((h + (n - 1) * overlap) / n)
    outdir = Path(a.outdir) if a.outdir else workdir(a.image) / "tiles"
    outdir.mkdir(parents=True, exist_ok=True)
    stem = Path(a.image).stem
    tiles = []
    for i in range(n):
        s = 0 if n == 1 else round(i * (h - t) / (n - 1))
        e = min(h, s + t)
        if i == n - 1:
            e = h
        box = [0, s, w, e]
        out = outdir / f"{stem}.tile{i + 1}of{n}.png"
        im.crop(tuple(box)).save(out, "PNG")
        tiles.append({"path": str(out.resolve()), "box": box})
    emit(outdir=str(outdir.resolve()), count=n, overlap=overlap, tiles=tiles,
         note="相邻两条有重叠：重叠处的内容只转写一次")
    return 0


def cmd_upscale(a) -> int:
    im = open_flat(a.image)
    size = (round(im.width * a.factor), round(im.height * a.factor))
    out = resolve_out(a.out, a.image) if a.out else workdir(a.image) / f"{Path(a.image).stem}.x{a.factor:g}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    im.resize(size, Image.LANCZOS).save(out, "PNG")
    emit(out=str(out.resolve()), width=size[0], height=size[1], factor=a.factor)
    return 0


def cmd_crop(a) -> int:
    im = open_flat(a.image)
    w, h = im.size
    if a.nbox:
        x0, y0, x1, y1 = parse_box(a.nbox)
        box = clamp_box(im, [x0 * w, y0 * h, x1 * w, y1 * h])
    elif a.box:
        box = clamp_box(im, parse_box(a.box))
    else:
        raise SystemExit("需要 --box x0,y0,x1,y1 或 --nbox x0,y0,x1,y1")
    region = im.crop(tuple(box))
    if a.trim:
        l, t, r_, b_ = autotrim(region, a.pad, a.tol)
        region = region.crop((l, t, r_, b_))
        box = [box[0] + l, box[1] + t, box[0] + r_, box[1] + b_]
    if a.factor != 1:
        region = region.resize((round(region.width * a.factor), round(region.height * a.factor)),
                               Image.LANCZOS)
    out = (resolve_out(a.out, a.image) if a.out else
           workdir(a.image) / f"{Path(a.image).stem}.crop-{box[0]}-{box[1]}-{box[2]}-{box[3]}.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    region.save(out, "PNG")
    emit(out=str(out.resolve()), box=box, width=region.width, height=region.height,
         factor=a.factor, trimmed=bool(a.trim))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="截图识别用的放大镜与尺子（只依赖 Pillow）。")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("info", help="尺寸与处理建议")
    s.add_argument("image")
    s.set_defaults(func=cmd_info)

    s = sub.add_parser("clip", help="把剪贴板里的图片存成 PNG")
    s.add_argument("--out", required=True)
    s.set_defaults(func=cmd_clip)

    s = sub.add_parser("grid", help="叠加坐标网格")
    s.add_argument("image")
    s.add_argument("--out", required=True)
    s.add_argument("--step", type=int, default=100, help="网格间距（像素），默认 100")
    s.set_defaults(func=cmd_grid)

    s = sub.add_parser("tile", help="切成带重叠的横条")
    s.add_argument("image")
    s.add_argument("--outdir")
    s.add_argument("--n", type=int, default=0, help="切几条；省略则按 --max-height 自动算")
    s.add_argument("--overlap", type=int, default=80, help="相邻两条的重叠像素，默认 80")
    s.add_argument("--max-height", type=int, default=1400, help="每条的最大高度，默认 1400")
    s.set_defaults(func=cmd_tile)

    s = sub.add_parser("upscale", help="放大")
    s.add_argument("image")
    s.add_argument("--out")
    s.add_argument("--factor", type=float, default=2.0)
    s.set_defaults(func=cmd_upscale)

    s = sub.add_parser("crop", help="裁出一个区域（可放大、可自动去白边）")
    s.add_argument("image")
    s.add_argument("--out")
    s.add_argument("--box", help="像素坐标 x0,y0,x1,y1")
    s.add_argument("--nbox", help="归一化坐标 x0,y0,x1,y1（0~1）")
    s.add_argument("--factor", type=float, default=1.0)
    s.add_argument("--trim", action="store_true", help="裁掉多余的白边")
    s.add_argument("--pad", type=int, default=12, help="--trim 后保留的留白，默认 12")
    s.add_argument("--tol", type=int, default=12, help="--trim 判定背景的容差（0~255），默认 12")
    s.set_defaults(func=cmd_crop)

    a = p.parse_args(argv)
    if not os.path.isfile(a.image) and a.cmd != "clip":
        raise SystemExit(f"找不到图片：{a.image}")
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())

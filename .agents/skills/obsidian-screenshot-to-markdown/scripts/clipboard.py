#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""clipboard.py —— 跨平台读写系统剪贴板里的文本（把“粘贴块”直接送进剪贴板）。

用法
    python clipboard.py put-file FILE     把文件内容（UTF-8）放入剪贴板
    python clipboard.py put -             从标准输入读取并放入剪贴板
    python clipboard.py get               把剪贴板文本写到标准输出

Windows 走 PowerShell 的 Set-Clipboard / Get-Clipboard 并显式指定 UTF-8，
避免 clip.exe 按本地代码页（GBK）处理时把中文和公式符号弄乱。只依赖标准库。
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def _has(cmd: str) -> bool:
    return subprocess.run(["sh", "-c", f"command -v {cmd}"], capture_output=True).returncode == 0


def _powershell(script: str, env_extra: dict = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-STA", "-Command", script],
        capture_output=True, env={**os.environ, **(env_extra or {})},
    )


def _ps_error(r: subprocess.CompletedProcess, what: str) -> RuntimeError:
    return RuntimeError(r.stderr.decode("utf-8", "replace").strip() or f"{what} 失败（退出码 {r.returncode}）")


def put_text(text: str) -> None:
    if os.name == "nt":
        # 文本经临时文件传递，避免命令行里的引号与中文转义问题
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as fh:
            fh.write(text)
            tmp = fh.name
        try:
            r = _powershell("Set-Clipboard -Value ([IO.File]::ReadAllText($env:CLIP_TEXT_FILE, [Text.Encoding]::UTF8))",
                            {"CLIP_TEXT_FILE": tmp})
            if r.returncode != 0:
                raise _ps_error(r, "Set-Clipboard")
        finally:
            os.unlink(tmp)
    elif sys.platform == "darwin":
        subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=True)
    elif _has("wl-copy"):
        subprocess.run(["wl-copy"], input=text.encode("utf-8"), check=True)
    elif _has("xclip"):
        subprocess.run(["xclip", "-selection", "clipboard"], input=text.encode("utf-8"), check=True)
    else:
        raise RuntimeError("缺少 wl-copy（Wayland）或 xclip（X11）")


def get_text() -> str:
    if os.name == "nt":
        r = _powershell("[Console]::OutputEncoding = [Text.Encoding]::UTF8; Get-Clipboard -Raw")
        if r.returncode != 0:
            raise _ps_error(r, "Get-Clipboard")
        return r.stdout.decode("utf-8", "replace").rstrip("\r\n")
    if sys.platform == "darwin":
        return subprocess.run(["pbpaste"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
    for cmd in (["wl-paste"], ["xclip", "-selection", "clipboard", "-o"]):
        if _has(cmd[0]):
            return subprocess.run(cmd, capture_output=True, check=True).stdout.decode("utf-8", "replace")
    raise RuntimeError("缺少 wl-paste（Wayland）或 xclip（X11）")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="跨平台读写系统剪贴板里的文本。")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("put-file", help="把文件内容放入剪贴板（FILE 为 - 时读标准输入）")
    s.add_argument("file")
    sub.add_parser("put", help="从标准输入读取并放入剪贴板")
    sub.add_parser("get", help="把剪贴板文本写到标准输出")
    a = p.parse_args(argv)

    if a.cmd == "get":
        sys.stdout.write(get_text())
        return 0
    text = sys.stdin.read() if a.cmd == "put" or a.file == "-" else Path(a.file).read_text(encoding="utf-8")
    put_text(text)
    print(f"已放入剪贴板：{len(text)} 个字符")
    return 0


if __name__ == "__main__":
    sys.exit(main())

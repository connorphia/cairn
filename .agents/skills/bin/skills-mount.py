#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""skills-mount.py —— 把本仓库里的技能挂到用户级目录或不读 .agents/skills 的 harness，并校验技能是否合规。

背景
    技能直接放在本目录（<仓库>/.agents/skills/<技能>/SKILL.md）。这是跨工具的工作区级约定目录，
    ZCode、Antigravity、Codex、Copilot CLI 等在仓库里工作时原生读取，不需要挂载。
    目录只扫一层，所以技能不能再放进分类文件夹；分类靠名称前缀（obsidian-…）和 metadata.category。

什么时候用到本脚本
    - 想在别的工作区里也能用这些技能    → 挂到 ~/.agents/skills
    - 用的 harness 不读 .agents/skills   → 挂到它自己的目录（WorkBuddy、Claude Code…）
    - 改完技能后做一次规范校验          → check

用法
    python .agents/skills/bin/skills-mount.py list
    python .agents/skills/bin/skills-mount.py mount   [--mode link|copy] [--harness NAME ...] [--skill NAME ...]
    python .agents/skills/bin/skills-mount.py sync    [--harness NAME ...]
    python .agents/skills/bin/skills-mount.py unmount [--harness NAME ...] [--skill NAME ...]
    python .agents/skills/bin/skills-mount.py check   [SKILL_DIR ...]

    link 模式：Windows 用目录联接（junction，不需要管理员权限），macOS / Linux 用符号链接。
    copy 模式：整目录复制，适合不跟随链接的 harness；之后用 sync 重新复制。
    挂到 ~/.agents/skills 后，ZCode 里用户级会盖过工作区级——但链接指向的就是仓库里的同一份文件，内容没有差别。

安全约定
    只改动“本工具挂载过”的路径（清单在 ~/.agents/.skills-mount-manifest.json，不进仓库），
    或者本身就是指向本仓库技能的链接；遇到同名但来源不明的目录一律跳过，绝不覆盖、绝不删除。

仅依赖 Python 3.9+ 标准库。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:  # Windows 控制台默认不是 UTF-8；输出含中文和符号时统一按 UTF-8 写
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

SKILLS_ROOT = Path(__file__).resolve().parent.parent   # <仓库>/.agents/skills
MANIFEST = Path(os.environ.get("SKILLS_MOUNT_MANIFEST")
                or (Path.home() / ".agents" / ".skills-mount-manifest.json"))
SKILL_FILE = "SKILL.md"
INFRA_DIRS = {"bin", "docs", "template"}  # 库自身的目录，不是技能

# harness 注册表：名称 -> (技能根目录, 默认策略, 说明)
#   always    ：mount 不带 --harness 时一定挂
#   if-parent ：上级配置目录存在才挂（说明该 harness 装过）
#   opt-in    ：只有显式 --harness NAME 才挂
HARNESSES = {
    "agents": (
        "~/.agents/skills", "always",
        "用户级跨工具目录：挂上后在所有工作区都能用（ZCode、Antigravity、Codex、Copilot CLI、opencode…）"),
    "workbuddy": (
        "~/.workbuddy/skills", "if-parent",
        "腾讯 WorkBuddy 用户级技能目录（扁平）"),
    "zcode": (
        "~/.zcode/skills", "opt-in",
        "ZCode 专属目录，优先级高于 .agents/skills；只在需要覆盖同名技能时使用"),
    "gemini": (
        "~/.gemini/config/skills", "opt-in",
        "Antigravity 全局目录，优先级高于 ~/.agents/skills"),
    "claude": (
        "~/.claude/skills", "opt-in",
        "Claude Code 个人技能目录（Claude Code 不读 .agents/skills）"),
    "copilot": (
        "~/.copilot/skills", "opt-in",
        "GitHub Copilot CLI 个人技能目录"),
    "qoder": (
        "~/.qoder-cn/skills", "opt-in",
        "Qoder；路径未经文档证实，挂载后请在 Qoder 的技能列表里确认"),
}

# Agent Skills 规范（agentskills.io/specification）允许的 frontmatter 字段
SPEC_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REF_RE = re.compile(r"(?<![\w/.\-])((?:scripts|references|profiles|assets|evals|tests)/[\w\-./]+)")


# ---------------------------------------------------------------- 通用工具

def expand(path: str) -> Path:
    return Path(path).expanduser()


def is_link(path: Path) -> bool:
    """符号链接，或 Windows 目录联接（junction）。"""
    if path.is_symlink():
        return True
    isjunction = getattr(os.path, "isjunction", None)  # Python 3.12+
    return bool(isjunction and isjunction(path))


def resolves_to(link: Path, source: Path) -> bool:
    try:
        return os.path.samefile(link, source)
    except OSError:
        return False


def looks_like(target: Path, source: Path) -> bool:
    """target 是否是 source 的一份副本。删除“登记过的副本”之前的保险。"""
    t, s = target / SKILL_FILE, source / SKILL_FILE
    if not t.is_file() or not s.is_file():
        return False
    name_re = re.compile(r"(?m)^name:\s*(\S+)\s*$")
    a = name_re.search(t.read_text(encoding="utf-8", errors="replace"))
    b = name_re.search(s.read_text(encoding="utf-8", errors="replace"))
    return bool(a and b and a.group(1).strip("\"'") == b.group(1).strip("\"'"))


def load_manifest() -> dict:
    if MANIFEST.is_file():
        try:
            data = json.loads(MANIFEST.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("mounts"), dict):
                return data
        except (OSError, json.JSONDecodeError):
            pass
    return {"mounts": {}}


def save_manifest(manifest: dict) -> None:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def record(manifest: dict, target: Path, skill: Path, harness: str, mode: str) -> None:
    manifest["mounts"][str(target)] = {
        "source": str(skill), "harness": harness, "mode": mode,
        "created": dt.datetime.now().isoformat(timespec="seconds"),
    }


# ---------------------------------------------------------------- frontmatter

def parse_frontmatter(text: str) -> tuple:
    """解析 SKILL.md 常见的简单 YAML。返回 (顶层键值, 正文起始行号)。失败抛 ValueError。

    嵌套映射（如 metadata 下的 category）收成 dict；块标量（> 或 |）收成字符串。
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("缺少 frontmatter（首行应为 ---）")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise ValueError("frontmatter 没有闭合的 ---")
    data, i = {}, 1
    while i < end:
        m = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", lines[i])
        i += 1
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        if val in (">", "|", ">-", "|-", ">+", "|+"):
            block = []
            while i < end and (lines[i].startswith(" ") or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            data[key] = (" ".join(b for b in block if b) if val.startswith(">")
                         else "\n".join(block))
        elif val == "":
            nested = {}
            while i < end and lines[i][:1] in (" ", "\t"):
                sub = re.match(r"^\s+([\w-]+):\s*(.*)$", lines[i])
                if sub:
                    nested[sub.group(1)] = sub.group(2).strip("\"'")
                i += 1
            data[key] = nested
        else:
            data[key] = val.strip("\"'")
    return data, end + 1


def read_skill(skill_dir: Path) -> tuple:
    """返回 (frontmatter dict, 正文行列表)。缺文件或 frontmatter 不合法时抛 ValueError。"""
    return parse_frontmatter((skill_dir / SKILL_FILE).read_text(encoding="utf-8"))


def category_of(skill_dir: Path) -> str:
    """技能的分类：metadata.category，没有就取名称里第一个连字符之前的部分。"""
    try:
        meta = read_skill(skill_dir)[0].get("metadata")
    except (OSError, ValueError):
        meta = None
    cat = meta.get("category") if isinstance(meta, dict) else None
    return cat or skill_dir.name.split("-", 1)[0]


# ---------------------------------------------------------------- 发现

def discover_skills() -> list:
    """返回 [(分类, 技能目录)]。技能直接放在技能目录下；忽略 . / _ 开头和库自身的目录。"""
    found = []
    if not SKILLS_ROOT.is_dir():
        return found
    for skill in sorted(SKILLS_ROOT.iterdir()):
        if not skill.is_dir() or skill.name.startswith((".", "_")) or skill.name in INFRA_DIRS:
            continue
        if (skill / SKILL_FILE).is_file():
            found.append((category_of(skill), skill))
    return found


def harness_root(name: str) -> Path:
    return expand(HARNESSES[name][0])


def select_harnesses(requested: list) -> list:
    if requested:
        unknown = [h for h in requested if h not in HARNESSES]
        if unknown:
            raise SystemExit(f"未知 harness：{', '.join(unknown)}（可选：{', '.join(HARNESSES)}）")
        return list(dict.fromkeys(requested))
    chosen = []
    for name, (root, policy, _) in HARNESSES.items():
        if policy == "always" or (policy == "if-parent" and expand(root).parent.is_dir()):
            chosen.append(name)
    return chosen


# ---------------------------------------------------------------- 链接操作

def make_link(source: Path, link: Path) -> None:
    if os.name == "nt":
        try:
            import _winapi  # CPython 自带；目录联接不需要管理员权限
            _winapi.CreateJunction(str(source), str(link))
            return
        except (ImportError, AttributeError, OSError) as exc:
            primary = f"{type(exc).__name__}: {exc}"
        result = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(source)],
                                capture_output=True, text=True)
        if result.returncode != 0 or not link.exists():
            detail = (result.stderr or result.stdout).strip()
            raise RuntimeError(f"创建目录联接失败（{primary}；mklink：{detail}）")
    else:
        os.symlink(str(source), str(link), target_is_directory=True)


def remove_link(link: Path) -> None:
    """只删链接本身，不动它指向的技能目录。"""
    if os.name == "nt":
        os.rmdir(link)
    else:
        os.unlink(link)


# ---------------------------------------------------------------- 挂载 / 卸载

def mount_one(skill: Path, harness: str, mode: str, manifest: dict) -> str:
    root = harness_root(harness)
    target = root / skill.name
    rec = manifest["mounts"].get(str(target))

    if is_link(target):
        if not resolves_to(target, skill):
            return f"跳过：{target} 是指向别处的链接，不动它"
        if mode == "link":
            if not rec:  # 是本技能的链接但没登记（例如换过清单），补登记
                record(manifest, target, skill, harness, mode)
            return "已是联接"
        remove_link(target)  # 用户要求改成 copy
    elif target.exists():
        if not (rec and rec.get("source") == str(skill)):
            return f"跳过：{target} 已存在且不是本工具挂载的，不覆盖"
        if not looks_like(target, skill):
            return f"跳过：{target} 登记为本工具的副本，但内容已不像 {skill.name}，不删除"
        shutil.rmtree(target)

    root.mkdir(parents=True, exist_ok=True)
    if mode == "link":
        make_link(skill, target)
        label = "已联接"
    else:
        shutil.copytree(skill, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))
        label = "已复制"
    record(manifest, target, skill, harness, mode)
    return label


def unmount_one(skill: Path, harness: str, manifest: dict) -> str:
    target = harness_root(harness) / skill.name
    rec = manifest["mounts"].get(str(target))
    if is_link(target):
        if not rec and not resolves_to(target, skill):
            return f"跳过：{target} 不是指向本技能的链接，不动它"
        remove_link(target)
        manifest["mounts"].pop(str(target), None)
        return "已卸载（联接）"
    if target.exists():
        if not (rec and rec.get("source") == str(skill)):
            return f"跳过：{target} 不是本工具挂载的，不删除"
        if not looks_like(target, skill):
            return f"跳过：{target} 登记为副本，但内容已不像 {skill.name}，不删除"
        shutil.rmtree(target)
        manifest["mounts"].pop(str(target), None)
        return "已卸载（副本）"
    manifest["mounts"].pop(str(target), None)  # 链接已被手动删掉：清掉过期记录
    return "未挂载"


def pick_skills(names: list) -> list:
    skills = discover_skills()
    if names:
        wanted = set(names)
        skills = [s for s in skills if s[1].name in wanted]
        missing = wanted - {s[1].name for s in skills}
        if missing:
            raise SystemExit(f"仓库里没有这些技能：{', '.join(sorted(missing))}")
    return skills


def run_mount(args, keep_modes: bool) -> int:
    """keep_modes（sync 用）：已登记的挂载沿用原模式，并把当初显式选过的 harness 也纳入。"""
    skills = pick_skills(args.skill)
    if not skills:
        print("仓库里没有技能，无可挂载。")
        return 0
    manifest = load_manifest()
    harnesses = select_harnesses(args.harness)
    mode_for = {}
    if keep_modes:
        mode_for = {t: r["mode"] for t, r in manifest["mounts"].items()}
        if not args.harness:
            extra = [r["harness"] for r in manifest["mounts"].values() if r["harness"] in HARNESSES]
            harnesses = list(dict.fromkeys(harnesses + extra))
    for cat, skill in skills:
        print(f"[{cat}] {skill.name}")
        for h in harnesses:
            mode = mode_for.get(str(harness_root(h) / skill.name), args.mode)
            try:
                print(f"    {h:<10} {mode:<4} {mount_one(skill, h, mode, manifest)}")
            except (RuntimeError, OSError) as exc:
                print(f"    {h:<10} 失败  {exc}")
    save_manifest(manifest)
    return 0


# ---------------------------------------------------------------- check

def check_skill(skill_dir: Path) -> tuple:
    """按 Agent Skills 规范与各 harness 的实际限制校验一个技能。返回 (errors, warnings)。"""
    errors, warns = [], []
    skill_file = skill_dir / SKILL_FILE
    if not skill_file.is_file():
        return [f"缺少 {SKILL_FILE}"], warns
    text = skill_file.read_text(encoding="utf-8")
    try:
        fm, body_start = parse_frontmatter(text)
    except ValueError as exc:
        return [f"frontmatter：{exc}"], warns

    name = fm.get("name", "")
    if not name:
        errors.append("frontmatter 缺少 name")
    else:
        if name != skill_dir.name:
            errors.append(f"name（{name}）与目录名（{skill_dir.name}）不一致")
        if not NAME_RE.match(name):
            errors.append(f"name 不合规（只能小写字母、数字、单个连字符）：{name}")
        if len(name) > 64:
            errors.append(f"name 超过 64 个字符（{len(name)}）")
        meta = fm.get("metadata")
        declared = meta.get("category") if isinstance(meta, dict) else None
        if declared and not name.startswith(declared + "-"):
            warns.append(f"metadata.category 是 {declared}，但名称没有以 {declared}- 开头")

    desc = fm.get("description", "")
    if not desc:
        errors.append("frontmatter 缺少 description")
    else:
        if len(desc) > 1024:
            errors.append(f"description 超过 1024 个字符（{len(desc)}）")
        if re.search(r"(?m)^description:\s*[|>][+-]?\s*$", text):
            warns.append("description 用了多行块（> 或 |）；部分 harness 的简易解析器只读第一行，建议压成一行")

    unknown = set(fm) - SPEC_KEYS
    if unknown:
        warns.append("非规范字段（多数 harness 会忽略；claude.ai / Skills API 会拒绝）："
                     + ", ".join(sorted(unknown)))
    if len(fm.get("compatibility", "")) > 500:
        errors.append("compatibility 超过 500 个字符")

    body = text.splitlines()[body_start:]
    n_lines, n_bytes = len(body), len("\n".join(body).encode("utf-8"))
    if n_lines > 500:
        warns.append(f"SKILL.md 正文 {n_lines} 行，超过建议的 500 行，细节应移到 references/")
    if n_bytes > 24000:
        warns.append(f"SKILL.md 正文 {n_bytes} 字节，超过 Antigravity 预加载上限 24000 字节")

    for m in REF_RE.finditer(text):  # 正文引用的文件必须真的存在
        ref = m.group(1).rstrip(".")
        if "*" not in ref and not (skill_dir / ref).exists():
            errors.append(f"引用了不存在的文件：{ref}")
    return errors, warns


# ---------------------------------------------------------------- 子命令

def cmd_list(args) -> int:
    skills = discover_skills()
    print(f"技能目录：{SKILLS_ROOT}")
    if not skills:
        print("（还没有技能）")
    last = None
    for cat, skill in skills:
        if cat != last:
            print(f"\n[{cat}]")
            last = cat
        desc = ""
        if (skill / SKILL_FILE).is_file():
            try:
                desc = read_skill(skill)[0].get("description", "")
            except ValueError:
                desc = ""
        print(f"  {skill.name:<40} {desc[:70]}{'…' if len(desc) > 70 else ''}")

    print("\nharness 技能目录：")
    for name, (root, _, note) in HARNESSES.items():
        p = expand(root)
        state = "已存在" if p.is_dir() else ("已安装" if p.parent.is_dir() else "未安装")
        print(f"  {name:<10} {root:<34} {state:<6} {note}")

    mounts = load_manifest()["mounts"]
    if mounts:
        print("\n已登记的挂载：")
        for target, rec in sorted(mounts.items()):
            print(f"  [{rec['mode']:<4}] {target}  ->  {rec['source']}")
    return 0


def cmd_mount(args) -> int:
    return run_mount(args, keep_modes=False)


def cmd_sync(args) -> int:
    return run_mount(args, keep_modes=True)


def cmd_unmount(args) -> int:
    harnesses = select_harnesses(args.harness)
    skills = pick_skills(args.skill)
    manifest = load_manifest()
    for cat, skill in skills:
        print(f"[{cat}] {skill.name}")
        for h in harnesses:
            try:
                print(f"    {h:<10} {unmount_one(skill, h, manifest)}")
            except OSError as exc:
                print(f"    {h:<10} 失败  {exc}")
    save_manifest(manifest)
    return 0


def cmd_check(args) -> int:
    targets = [Path(p).resolve() for p in args.paths] if args.paths else [s for _, s in discover_skills()]
    if not targets:
        print("没有可校验的技能。")
        return 0
    failed = 0
    for skill in targets:
        errors, warns = check_skill(skill)
        failed += 1 if errors else 0
        print(f"{'失败' if errors else '通过'}  {skill.name}")
        try:
            desc = read_skill(skill)[0].get("description", "")
            if desc:
                print(f"    触发摘要（前 250 字符）：{desc[:250]}")
        except (ValueError, OSError):
            pass
        for w in warns:
            print(f"    提示  {w}")
        for e in errors:
            print(f"    错误  {e}")
    return 1 if failed else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="把本仓库的技能挂到其他 harness / 用户级目录，并校验技能。")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="列出技能、各 harness 目录状态与已登记的挂载").set_defaults(func=cmd_list)

    p = sub.add_parser("mount", help="挂载技能（默认挂到 ~/.agents/skills 等默认目录）")
    p.add_argument("--mode", choices=("link", "copy"), default="link")
    p.add_argument("--harness", nargs="*", default=None, metavar="NAME")
    p.add_argument("--skill", nargs="*", default=None, metavar="NAME")
    p.set_defaults(func=cmd_mount)

    p = sub.add_parser("sync", help="让各 harness 与仓库保持一致（副本重新复制，新技能补挂）")
    p.add_argument("--mode", choices=("link", "copy"), default="link")
    p.add_argument("--harness", nargs="*", default=None, metavar="NAME")
    p.add_argument("--skill", nargs="*", default=None, metavar="NAME")
    p.set_defaults(func=cmd_sync)

    p = sub.add_parser("unmount", help="卸载本工具挂载的技能（不碰来源不明的目录）")
    p.add_argument("--harness", nargs="*", default=None, metavar="NAME")
    p.add_argument("--skill", nargs="*", default=None, metavar="NAME")
    p.set_defaults(func=cmd_unmount)

    p = sub.add_parser("check", help="按 Agent Skills 规范校验技能（默认校验全部）")
    p.add_argument("paths", nargs="*", help="技能目录；省略则校验全部技能")
    p.set_defaults(func=cmd_check)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

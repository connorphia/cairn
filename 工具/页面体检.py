"""页面体检：把《规则/条目体例》里能机检的几条跑一遍。

用法：python 工具/页面体检.py [学科]
不带参数则全库。只读，不改文件。
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {".git", ".obsidian"}

BAD_SECTIONS = ("摘要", "导语", "理解", "备注", "小结", "总结", "简介")
SECTION_ORDER = ["## 例子", "## 证明", "## 关联"]


def domain_map():
    """知识点名 -> 学科。"""
    m = {}
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for fn in filenames:
            if not fn.endswith(".md"):
                continue
            rel = os.path.relpath(os.path.join(dirpath, fn), ROOT).replace("\\", "/")
            parts = rel.split("/")
            if parts[0] == "单元" and len(parts) > 2:
                m[os.path.splitext(fn)[0]] = parts[1]
    return m


DOMAIN = {}


def md_files(sub=None):
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for fn in filenames:
            if not fn.endswith(".md"):
                continue
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, ROOT).replace("\\", "/")
            if not rel.startswith(("单元", "索引")):
                continue
            if sub and sub not in rel:
                continue
            yield rel, p


def body_of(text):
    parts = text.split("---", 2)
    return parts[2] if len(parts) == 3 and text.startswith("---") else text


def check(rel, text):
    out = []
    body = body_of(text)

    # 1 标题层级 ≤ 3
    if re.search(r"(?m)^#{4,}\s", body):
        out.append("标题层级超过三级")

    # 2 单元只允许 例子/证明/关联 三节，次序固定
    if rel.startswith("单元"):
        heads = [h.strip() for h in re.findall(r"(?m)^##\s+(.+)$", body)]
        for h in heads:
            if any(b in h for b in BAD_SECTIONS):
                out.append(f"出现不该有的小节「{h}」")
        idx = [SECTION_ORDER.index(f"## {h}") for h in heads if f"## {h}" in SECTION_ORDER]
        if idx != sorted(idx):
            out.append("三节次序不是 例子 → 证明 → 关联")

    # 3 同一节内重复链接同一目标（关联节是关系清单，不参与；跨节允许各链一次）
    dup = set()
    for sec in re.split(r"(?m)^##\s+", body)[1:]:
        if sec.startswith(("关联", "证明")):
            continue
        prose = "\n".join(l for l in sec.splitlines() if not l.strip().startswith("|"))
        targets = re.findall(r"\[\[([^\]|#]+)", prose)
        dup |= {t for t in targets if targets.count(t) > 1}
    if dup:
        out.append("同节重复链接：" + "、".join(sorted(dup)[:4]))

    # 4 单元内只链本学科节点（跨学科链接先不建）
    if rel.startswith("单元"):
        subj = rel.split("/")[1]
        for target in re.findall(r"\[\[([^\]|#]+)", body):
            owner = DOMAIN.get(target)
            if owner and owner != subj:
                out.append(f"跨学科链接 [[{target}]]（属 {owner}）")

    # 5 首个正文段落（索引/概览必须有导语）
    if rel.startswith("索引") and "概览" in rel or "-索引.md" in rel:
        first = next((l.strip() for l in body.splitlines()
                      if l.strip() and not l.startswith(("↑", "#", "```", ">", "|"))), "")
        if len(first) < 12:
            out.append("缺首段导语（长度不足 12 字）")

    return out


def main():
    global DOMAIN
    DOMAIN = domain_map()
    sub = sys.argv[1] if len(sys.argv) > 1 else None
    total = 0
    for rel, p in md_files(sub):
        text = open(p, encoding="utf-8").read()
        issues = check(rel, text)
        if issues:
            total += len(issues)
            print(f"{rel}")
            for i in issues:
                print(f"   - {i}")
    print(f"\n共 {total} 条")


if __name__ == "__main__":
    main()

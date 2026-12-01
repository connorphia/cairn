# -*- coding: utf-8 -*-
"""生成 索引/全库/例子索引.md：例子按所属概念分组、按 code 递进排序。"""
import os
import re

ROOT = r"D:\AIWorkSpace\DeepSeekHarness\cairn"
UNIT = os.path.join(ROOT, "单元")
OUT = os.path.join(ROOT, "索引", "全库", "例子索引.md")


def fm_of(text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    d = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line and not line.strip().startswith("#"):
                k, v = line.split(":", 1)
                d[k.strip()] = v.strip()
    return d


units = []
for dp, dn, fn in os.walk(UNIT):
    for f in fn:
        if not f.endswith(".md"):
            continue
        p = os.path.join(dp, f)
        units.append((os.path.splitext(f)[0], fm_of(open(p, encoding="utf-8").read())))

by_name = {n: fm for n, fm in units}
groups = {}
for name, fm in units:
    if fm.get("type") not in {"example", "counterexample"}:
        continue
    parents = re.findall(r"\[\[([^\]|#]+)", fm.get("example_of", "")) or ["（未挂靠）"]
    for parent in parents:
        groups.setdefault(parent, []).append((fm.get("code", ""), name))

lines = ["---", "type: index", "---", "", "# 例子索引", "",
         "> 按所属概念分组；组内按 code 递进。", ""]
for parent in sorted(groups, key=lambda p: by_name.get(p, {}).get("code", "ZZZ")):
    pfm = by_name.get(parent, {})
    label = parent
    lines.append(f"## {label}")
    if pfm.get("code"):
        lines.append(f"（{pfm['code']}）")
    lines.append("")
    for code, name in sorted(groups[parent]):
        lines.append(f"- [[{name}]]")
    lines.append("")

open(OUT, "w", encoding="utf-8").write("\n".join(lines))
print("wrote", OUT, "groups:", len(groups))

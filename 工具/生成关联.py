# -*- coding: utf-8 -*-
"""按 frontmatter 关系生成每篇知识点末尾的「## 关联」小节（自动生成，勿手改）。

用法：python 工具/生成关联.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNIT = os.path.join(ROOT, "单元")
MARK = "## 关联"


def fm_of(text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    d = {}
    if not m:
        return d
    lines = m.group(1).splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if ":" in line and not line.strip().startswith("#"):
            k, v = line.split(":", 1)
            k = k.strip()
            v = v.split("#")[0].strip().strip('"')
            if v == "" and i + 1 < len(lines) and lines[i + 1].strip().startswith("- "):
                items = []
                j = i + 1
                while j < len(lines) and lines[j].strip().startswith("- "):
                    items.append(lines[j].strip()[2:].strip().strip('"'))
                    j += 1
                v = ", ".join(items)
                i = j
                continue
            d[k] = v
        i += 1
    return d


def links(value):
    return re.findall(r"\[\[([^\]|#]+)", value or "")


nodes = {}
for dp, dn, fn in os.walk(UNIT):
    for f in fn:
        if f.endswith(".md"):
            p = os.path.join(dp, f)
            text = open(p, encoding="utf-8").read()
            fm = fm_of(text)
            nodes[os.path.splitext(f)[0]] = {
                "path": p, "fm": fm,
                "rel": {k: links(fm.get(k, "")) for k in
                        ("requires", "depends", "generalizes", "relates",
                         "example_of", "counterexample_of")},
            }

# 反向索引
rev_requires, rev_depends, rev_relates, examples_of = {}, {}, {}, {}
for name, n in nodes.items():
    for t in n["rel"]["requires"]:
        rev_requires.setdefault(t, []).append(name)
    for t in n["rel"]["depends"]:
        rev_depends.setdefault(t, []).append(name)
    for t in n["rel"]["relates"]:
        rev_relates.setdefault(t, []).append(name)
    for t in n["rel"]["example_of"] + n["rel"]["counterexample_of"]:
        examples_of.setdefault(t, []).append(name)

count = 0
for name, n in nodes.items():
    lines = []
    def add(label, items):
        items = [x for x in items if x in nodes]
        if items:
            lines.append("- " + label + "：" + "、".join(f"[[{x}]]" for x in items))

    add("先修", n["rel"]["requires"])
    add("后续", rev_requires.get(name, []))
    add("证明依赖", n["rel"]["depends"])
    add("被依赖", rev_depends.get(name, []))
    add("推广", n["rel"]["generalizes"])
    related = list(dict.fromkeys(n["rel"]["relates"] + rev_relates.get(name, [])))
    add("相关", related)
    add("例子", examples_of.get(name, []))
    add("所属概念", n["rel"]["example_of"] + n["rel"]["counterexample_of"])

    text = open(n["path"], encoding="utf-8").read()
    # 去掉旧「关联」小节，重新追加到末尾
    text = re.split(r"\n## 关联\s*$", text)[0]
    text = re.sub(r"\n## 关联\r?\n.*\Z", "", text, flags=re.S)
    body = text.rstrip() + "\n\n" + MARK + "\n\n"
    if lines:
        body += "\n".join(lines) + "\n"
    else:
        body += "（无）\n"
    body += "\n> 由 `python 工具/生成关联.py` 自动生成，勿手改。\n"
    open(n["path"], "w", encoding="utf-8").write(body)
    count += 1
print("regenerated 关联 for", count, "nodes")

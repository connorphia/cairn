# -*- coding: utf-8 -*-
"""重建知识点正文的两个自动小节（勿手改）：

- 概念节点：`## 例子`（来自 example_of / counterexample_of 的反查）+ `## 关联`（只放知识点之间的关系）
- 例子节点：不生成「关联」；归属关系只体现在概念节点的「例子」小节里

用法：python 工具/生成关联.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNIT = os.path.join(ROOT, "单元")
CONCEPT = {"definition", "theorem", "lemma", "proposition", "corollary", "conjecture"}
REL_MARK = "## 关联"
EX_MARK = "## 例子"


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
                        ("requires", "depends", "generalizes",
                         "example_of", "counterexample_of")},
            }

rev_requires, rev_depends, examples_of = {}, {}, {}
for name, n in nodes.items():
    for t in n["rel"]["requires"]:
        rev_requires.setdefault(t, []).append(name)
    for t in n["rel"]["depends"]:
        rev_depends.setdefault(t, []).append(name)
    for t in n["rel"]["example_of"] + n["rel"]["counterexample_of"]:
        examples_of.setdefault(t, []).append(name)


def code_key(name):
    return nodes.get(name, {}).get("fm", {}).get("code", "ZZZ")


for name, n in nodes.items():
    text = open(n["path"], encoding="utf-8").read()
    # 去掉旧的自动小节
    text = re.sub(r"\n## 关联\r?\n.*\Z", "", text, flags=re.S)
    text = re.sub(r"\n## 例子\r?\n.*?(?=\r?\n## |\Z)", "", text, flags=re.S)

    if n["fm"].get("type") in {"example", "counterexample"}:
        parents = n["rel"]["example_of"] + n["rel"]["counterexample_of"]
        text = re.sub(r"(?m)^> 所属概念：.*\r?\n?", "", text)
        if parents:
            want = "↑ " + "、".join(f"[[{x}]]" for x in parents)
            if re.search(r"(?m)^↑ \[\[[^\n]*\]\]\s*$", text):
                text = re.sub(r"(?m)^↑ \[\[[^\n]*\]\]\s*$", want, text, count=1)
            else:
                m = re.match(r"^---\r?\n.*?\r?\n---\r?\n", text, re.S)
                if m:
                    text = text[:m.end()] + "\n" + want + "\n" + text[m.end():]
                else:
                    text = want + "\n\n" + text
        text = re.sub(r"(?m)^> \[!(example|counterexample)\][ \t]*.*$",
                      lambda mm: f"> [!{mm.group(1)}] {name}", text, count=1)
        text = re.sub(r"(?m)^(↑ \[\[[^\n]*\]\])\r?\n(?!\r?\n)", r"\1\n\n", text)

    if n["fm"].get("type") in CONCEPT:
        # 例子小节
        ex = sorted(examples_of.get(name, []), key=code_key)
        if ex:
            block = EX_MARK + "\n\n" + "\n".join(
                f"{i}. [[{x}]]" for i, x in enumerate(ex, 1)) + "\n"
            m = re.search(r"(?m)^## ", text)
            if m:
                text = text[:m.start()] + block + "\n" + text[m.start():]
            else:
                text = text.rstrip() + "\n\n" + block

        # 关联小节：只放知识点之间的关系
        lines = []

        def add(label, items):
            items = [x for x in items
                     if x in nodes and nodes[x]["fm"].get("type") not in {"example", "counterexample"}]
            if items:
                lines.append("- " + label + "：" + "、".join(f"[[{x}]]" for x in items))

        add("先修", n["rel"]["requires"])
        add("后续", rev_requires.get(name, []))
        add("证明依赖", n["rel"]["depends"])
        add("被依赖", rev_depends.get(name, []))
        add("推广", n["rel"]["generalizes"])
        rel_block = REL_MARK + "\n\n" + ("\n".join(lines) if lines else "（无）") + "\n"
        text = text.rstrip() + "\n\n" + rel_block

    open(n["path"], "w", encoding="utf-8").write(text.rstrip() + "\n")
print("regenerated 例子/关联 for", len(nodes), "nodes")

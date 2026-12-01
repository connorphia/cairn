# -*- coding: utf-8 -*-
"""重建知识点正文的「## 关联」：先修/证明依赖/推广 以正文为准，脚本补全后续/被依赖并生成例子小节。"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNIT = os.path.join(ROOT, "单元")
CONCEPT = {"definition", "theorem", "lemma", "proposition", "corollary", "conjecture"}
FWD = ["先修", "证明依赖", "推广"]
REV = {"先修": "后续", "证明依赖": "被依赖"}
LABELS = ["先修", "后续", "证明依赖", "被依赖", "推广"]
MARK = "## 关联"
EX_MARK = "## 例子"


def fm_of(text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    d = {}
    if not m:
        return {}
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
            nodes[os.path.splitext(f)[0]] = {"path": p, "fm": fm_of(text), "text": text}

known = set(nodes)

# 1) 解析正文已有的前向关系
forward = {}
for name, n in nodes.items():
    sec = re.search(r"(?ms)^## 关联\r?\n(.*?)(?=^## |\Z)", n["text"])
    rel = {k: [] for k in FWD}
    if sec:
        for line in sec.group(1).splitlines():
            m = re.match(r"^- (先修|证明依赖|推广)：(.*)$", line.strip())
            if m:
                rel[m.group(1)] = [x for x in links(m.group(2)) if x in known]
    forward[name] = rel
    n["example_of"] = links(n["fm"].get("example_of", "")) + links(n["fm"].get("counterexample_of", ""))

# 2) 反向索引
rev = {k: {} for k in FWD}
for name, rel in forward.items():
    for k in FWD:
        for t in rel[k]:
            rev[k].setdefault(t, []).append(name)

# 3) 重写正文
for name, n in nodes.items():
    text = n["text"]
    # 删旧自动小节
    text = re.sub(r"(?ms)\n## 关联\r?\n.*\Z", "", text)
    text = re.sub(r"(?ms)\n## 例子\r?\n.*?(?=\r?\n## |\Z)", "", text)

    if n["fm"].get("type") in CONCEPT:
        examples = sorted([e for e in nodes if name in (nodes[e]["example_of"])],
                          key=lambda x: nodes[x]["fm"].get("code", "ZZZ"))
        if examples:
            block = EX_MARK + "\n\n" + "\n".join(f"{i}. [[{x}]]" for i, x in enumerate(examples, 1)) + "\n"
            m = re.search(r"(?m)^## ", text)
            text = (text[:m.start()] + block + "\n" + text[m.start():]) if m else (text.rstrip() + "\n\n" + block)

        lines = []
        for label in LABELS:
            if label == "后续":
                items = rev["先修"].get(name, [])
            elif label == "被依赖":
                items = rev["证明依赖"].get(name, [])
            else:
                items = forward[name].get(label, [])
            items = [x for x in dict.fromkeys(items) if x in known]
            if items:
                lines.append("- " + label + "：" + "、".join(f"[[{x}]]" for x in items))
        text = text.rstrip() + "\n\n" + MARK + "\n\n" + ("\n".join(lines) if lines else "（无）") + "\n"
    open(n["path"], "w", encoding="utf-8").write(text.rstrip() + "\n")

print("regenerated 例子/关联 for", len(nodes), "nodes")

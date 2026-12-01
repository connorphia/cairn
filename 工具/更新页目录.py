"""按范式重建页内小节目录。

用法：
    python 工具/更新页目录.py            # 只报告，不写文件
    python 工具/更新页目录.py --write    # 实际写入

规则来源：规则/范式.md「页面怎么写 · 页内导航」、规则/标号与引用.md §9。
- 阈值：页超过 400 行，或 `##` 超过 8 个，才加目录。
- 收录：只收 `##`，不列 `###`；不收 H1，也不收「小结」「缺口与下一步」。
- 位置：「读者/任务/来源」块之后，第一个 `##` 之前。
- 形式：无序列表一项一行，条目写 `[[#标题|标题]]`。
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = os.path.join(ROOT, "页")

MARK = "本页小节："
SKIP_HEADINGS = ("小结", "缺口与下一步", "待办")
LINE_LIMIT = 400
HEAD_LIMIT = 8


def collect(text):
    """返回 [(层级, 标题)]，只收 ##，跳过收尾类标题。"""
    items = []
    for line in text.split("\n"):
        if line.startswith("## "):
            h = line[3:].strip()
            if any(h.startswith(s) for s in SKIP_HEADINGS):
                continue
            items.append((2, h))
    return items


def build_toc(items):
    out = [MARK, ""]
    for level, h in items:
        indent = "" if level == 2 else "    "
        out.append(f"{indent}- [[#{h}|{h}]]")
    return "\n".join(out)


def replace_toc(text, toc):
    """把已有的目录块替换掉；没有就插在第一个 ## 之前。"""
    lines = text.split("\n")
    start = next((i for i, l in enumerate(lines) if l.startswith(MARK)), None)
    if start is not None:
        end = start + 1
        while end < len(lines):
            l = lines[end]
            if l.startswith("## ") or l.startswith("# "):
                break
            end += 1
        # 回退掉块尾的空行，保留一个分隔空行
        while end > start + 1 and lines[end - 1].strip() == "":
            end -= 1
        out = "\n".join(lines[:start] + toc.split("\n") + [""] + lines[end:])
        while "\n\n\n" in out:
            out = out.replace("\n\n\n", "\n\n")
        return out

    idx = next((i for i, l in enumerate(lines) if l.startswith("## ")), None)
    if idx is None:
        return text
    return "\n".join(lines[:idx] + toc.split("\n") + [""] + lines[idx:])


def main():
    write = "--write" in sys.argv
    changed, warned, skipped = [], [], []

    for dirpath, _, files in os.walk(PAGES):
        for name in sorted(files):
            if not name.endswith(".md"):
                continue
            path = os.path.join(dirpath, name)
            text = open(path, encoding="utf-8").read()
            lines = text.split("\n")
            heads = sum(1 for l in lines if l.startswith("## "))
            need = len(lines) > LINE_LIMIT or heads > HEAD_LIMIT
            has = MARK in text
            rel = os.path.relpath(path, ROOT)

            if not need:
                if has:
                    warned.append(f"{rel}：未达阈值（{len(lines)} 行 / {heads} 个 ##），目录建议删除")
                else:
                    skipped.append(rel)
                continue

            items = collect(text)
            if not items:
                warned.append(f"{rel}：达阈值但找不到可收录的标题")
                continue
            new = replace_toc(text, build_toc(items))
            if new == text:
                skipped.append(rel)
                continue
            changed.append(f"{rel}：{len(lines)} 行 / {heads} 个 ##，收录 {len(items)} 条")
            if write:
                open(path, "w", encoding="utf-8", newline="\n").write(new)

    print(f"达阈值且已{'写入' if write else '待写入'}：{len(changed)} 页")
    for c in changed:
        print("  " + c)
    if warned:
        print("\n需要人看一眼：")
        for w in warned:
            print("  " + w)
    if not write and changed:
        print("\n加 --write 才会真的写文件。")


if __name__ == "__main__":
    main()

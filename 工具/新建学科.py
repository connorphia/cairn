# -*- coding: utf-8 -*-
"""按「概率论模板」新建一个学科的空壳结构。

用法：
    python 工具/新建学科.py 线性代数

生成：
    单元/<学科>/{定义,定理,例子,反例}/      （含 .gitkeep）
    索引/<学科>/<学科>-索引.md               （与概率论索引同样的 Dataview 表）
    门厅「学科」一节追加入口
不会覆盖已存在的文件。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNIT = os.path.join(ROOT, "单元")
IDX = os.path.join(ROOT, "索引")
HALL = os.path.join(ROOT, "门厅.md")

CHOICE = ('choice(type = "definition", "定义", choice(type = "theorem", "定理", '
          'choice(type = "lemma", "引理", choice(type = "proposition", "命题", '
          'choice(type = "corollary", "推论", choice(type = "example", "例子", '
          'choice(type = "counterexample", "反例", type)))))))')


def main():
    if len(sys.argv) != 2:
        print("用法: python 工具/新建学科.py <学科名>")
        sys.exit(1)
    subject = sys.argv[1].strip()
    if not subject or "/" in subject or "\\" in subject:
        print("学科名不合法")
        sys.exit(1)

    unit_root = os.path.join(UNIT, subject)
    for kind in ["定义", "定理", "例子", "反例"]:
        d = os.path.join(unit_root, kind)
        os.makedirs(d, exist_ok=True)
        keep = os.path.join(d, ".gitkeep")
        if not os.listdir(d):
            open(keep, "w", encoding="utf-8").close()
        print("dir:", os.path.relpath(d, ROOT))

    index_dir = os.path.join(IDX, subject)
    os.makedirs(index_dir, exist_ok=True)
    index_file = os.path.join(index_dir, f"{subject}-索引.md")
    if os.path.exists(index_file):
        print("已存在，跳过:", os.path.relpath(index_file, ROOT))
    else:
        content = f"""---
type: moc
---

# {subject} 索引

```dataview
TABLE WITHOUT ID
  code AS 标签, file.link AS 知识点,
  {CHOICE} AS 形态,
  requires AS 先修
FROM "单元"
WHERE contains(domain, "{subject}") AND type != "example" AND type != "counterexample"
SORT code ASC
```
"""
        open(index_file, "w", encoding="utf-8").write(content)
        print("wrote:", os.path.relpath(index_file, ROOT))

    hall = open(HALL, encoding="utf-8").read()
    entry = f"- [[{subject}-索引]]"
    if entry not in hall:
        if "## 学科" in hall:
            hall = hall.replace("## 学科\n\n", f"## 学科\n\n{entry}\n", 1)
        else:
            hall = hall.rstrip() + f"\n\n## 学科\n\n{entry}\n"
        open(HALL, "w", encoding="utf-8").write(hall)
        print("门厅已加入口:", entry)

    print("\n下一步：")
    print("  1. 用 模板/单元-定义、单元-定理、单元-例子 新建节点，放对应目录")
    print("  2. 从 索引/标签总表.md 取下一个全局 code")
    print("  3. 跑 python 工具/生成关系图.py")
    print("  4. 跑 python 工具/校验库.py")


if __name__ == "__main__":
    main()

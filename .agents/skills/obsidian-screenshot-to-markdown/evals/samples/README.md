# 测试样例

- `synthetic/`：合成样例，由 `../../make_samples.py` 离线生成（pandoc 把公式转成 MathML，无头 Edge 截图）。
  每个样例三件套：`NN-名称.png`（识别时的输入）、`NN-名称.expected.md`（理想输出，按 cairn profile）、
  `src/NN-名称.html`（页面源文件，供人眼核对）。

  | 样例 | 考察点 |
  | --- | --- |
  | `01-formulas` | 定义框、定理框、带编号的行间公式、多行对齐推导、证明 |
  | `02-table` | 两级合并表头、单元格内公式、右对齐数字、脚注标记与表注 |
  | `03-function-graph` | 坐标轴、刻度、曲线、虚线与标注 → 重绘 SVG |
  | `04-flowchart` | 分支判断、回路、起止框 → Mermaid |
  | `05-mixed-layout` | 双栏阅读顺序、脚注、代码块、列表、引用、无法重绘的插图 |
  | `06-large-small` | 2560×1440、13px 小字、上下标 → 切条与放大 |
  | `blackboard`（来自 vault `附件/Pasted image 20261215124909.png`） | 手写黑板照片 |

- **真实截图**：把你平时最常截的内容（3–6 张）直接放进本目录（PNG / JPG），
  可选配一份 `<名称>.expected.md` 写明理想输出。评测方法见 `../迭代记录.md` 与 `../评测提示词.md`。

修改合成样例：改 `../../make_samples.py` 里对应样例的 `md` 与 `expected`，然后
`python make_samples.py --only <名称片段>`（需要 pandoc 和 Edge / Chrome）。

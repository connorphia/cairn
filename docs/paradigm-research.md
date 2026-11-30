# 调研报告：数学笔记的 Obsidian 范式

- 日期：2026-11-30
- 方法：检索现有公开 vault、插件文档与笔记方法论，对比四种主流做法后取舍。
- 结论：**没有任何单一公开范式可直接照搬**；最佳做法是「页式文本 + 定型单元」的双层混合，并把纪律写在粒度判据上而不是文件夹结构上。

---

## 一、结论先行

1. 数学笔记有两种互斥的任务：**读**（连续推理）与**找**（复用陈述）。单一结构只能服务其中一种。
2. 决定笔记库质量的是**粒度判据**和**完整性纪律**；文件夹层级只影响手感，不影响正确性。
3. 定理/定义环境应该用 Obsidian **原生 Callout**，不要绑死在任何编号插件上——渲染、导出、迁移都不依赖插件存活。
4. **放弃全局自动编号**，改用"名称即标识"。编号属于页面排版，名称属于全库身份。
5. 索引自动生成，但是非 MOC 必须手写——自动列表给覆盖面，手写入口给阅读顺序。

---

## 二、四种主流做法与代价

| 流派               | 代表                                                                                                                                                                                           | 强项                                                      | 代价                           |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------- | ---------------------------- |
| **A. 卡片数据库**     | 极致 Zettelkasten（每个定义/定理一张卡，Stacks 条目式索引）                                                                                                                                                     | 检索极强，复用干净                                               | 无法连续阅读；卡片数量暴涨后维护成本吞掉收益       |
| **B. 定型原子单元**    | [jeetsukumaran/MathWiki](https://github.com/jeetsukumaran/MathWiki)、[Yaro2709/MathWiki](https://github.com/Yaro2709/MathWiki)                                                                | 每个单元有类型（定义/命题/定理）、有 `proved by` / `used by` 依赖关系，图谱即依赖图 | 强制拆分，叙述性内容无处安放；定理的"为什么这样想"丢失 |
| **C. 作者化文本（页式）** | [Stacks Project](https://stacks.math.columbia.edu/)、[dzackgarza 的 vault steward 技能](https://github.com/dzackgarza/ai/blob/main/opencode/skills/mathematical-obsidian-vault-steward/SKILL.md) | 可从头读到尾；粒度由读者任务决定；"标签服务于导航而非相反"                          | 单页会变长；复用依赖嵌入与链接，需要自律         |
| **D. 工具驱动**      | [Academic Notes](https://github.com/kristal-boltinn/academic-notes)、[Math Booster](https://github.com/RyotaUshio/obsidian-latex-theorem-equation-referencer)                                 | 自动编号、`\ref` 式交叉引用、出版级排版                                 | 编辑器锁死插件；编号随重排漂移；跨工具迁移即断      |

社区讨论（[Obsidian 论坛：数学与 Zettelkasten](https://forum.obsidian.md/t/how-use-obsidian-with-mathematics-at-the-university-zettelkasten-and-or-anything-else/90472)）里的共识偏向折中：**一章一页起步，再拆成小单元，原页退化为索引**。这与双层的页/单元分工一致。

---

## 三、为什么选「双层」而不是纯一种

把 A/B 与 C 的诉求分开安置：

- **页**满足"读"：有读者、有任务、有顺序，允许把定义、例子、证明按叙述需要混排；
- **单元**满足"找"与"引"：有类型、有状态、有依赖，可被多处嵌入而只有一份正文。

关键判断来自 vault steward 技能里的一句话——"定义、定理、例子是**内容**，不是**容器**"：

> A Study Vault Is Authored Literature … Definitions, theorems, and examples are content, not containers.

这句话直接把"每个命题一张卡"判为反模式。但完全照它做，又失去 MathWiki 的依赖检索。双层是唯一能同时满足两者的结构：**页面承载叙述，单元承载事实**。

粒度判据（本库采纳，见 `00-元/范式.md`）：

- 命名了稳定概念/结果/对象/技巧；
- 有实质内部结构；
- 会被多处链接或复用；
- 是某专题页/论文提纲的独立组件。

反面检验：遮住标题、元数据、链接与来源，**还剩多少数学内容**？没有就不独立成篇。

---

## 四、七个关键决策

| # | 决策 | 理由 | 来源 |
|---|---|---|---|
| 1 | 单元文件名带类型后缀 `名称（类型）` | Obsidian 的 `[[链接]]` 只认 basename；全库唯一才能防链接漂移，后缀同时提供类型信息 | MathWiki 的类型化 +
Obsidian 链接机制 |
| 2 | 无全局自动编号 | 编号属于页面阅读顺序，重排即漂移；引用用名称永久有效 | Stacks Project 的标签体系 |
| 3 | 定理环境 = 原生 Callout + CSS 片段 | 零插件依赖，导出/迁移/未来 Obsidian 版本都安全 | 自建，借鉴 [Obsidian Math Callouts](https://github.com/WeMingT/Obsidian-Math-Callouts) 的样式思路 |
| 4 | KaTeX / MathJax 双兼容宏纪律 | 同一份文本要能进网页、进 Overleaf、出 PDF；自定义宏是最容易断的环节 | [Anton Pusch · Math](https://antonpusch.de/latex/math/)、[KaTeX 支持列表](https://katex.org/docs/supported) |
| 5 | 陈述只写一次，页面嵌入 | 两处陈述必然分叉；嵌入让"改一处、全库更新"成立 | 双层模型的直接推论 |
| 6 | INBOX 三段流水线（原料 → 分析版 → 已归并） | 原始素材与成品笔记的读取方式不同；混在一起会污染图谱与检索 | vault steward 的 staged inbox |
| 7 | 索引自动 + MOC 手写 | 自动表负责完整，手写 MOC 负责顺序与取舍 | Diátaxis（页面服务于任务）+ Stacks 的导航分层 |

---

## 五、明确不采纳的做法

| 做法 | 为什么不采纳 |
|---|---|
| 把每个定义剪成一张卡 | 卡片化收益在 3000 篇后转为债务；数学理解需要连续文本 |
| 自动定理编号 / `\ref` 交叉引用作为核心 | 重排即断链；跨工具不兼容。需要时用页面局部编号即可 |
| 用 tags 代替链接 | 标签是筛选元数据，不能表达"依赖""推广""反例"这些有向关系 |
| 用文件夹表达依赖 | 一个定理同时依赖多个领域，文件夹只能放一处 |
| AI 直接补写证明并混入正文 | 必须标注"待审"，否则等于静默改变可信度 |
| 追求命名统一而批量重命名 | 批量改名是静默改义的最高风险操作；先提交、后检查 |

---

## 六、插件取舍

| 插件 | 结论 | 说明 |
|---|---|---|
| [Dataview](https://github.com/blacksmithgu/obsidian-dataview) | 推荐 | `30-索引` 的自动表依赖它；不用时原生 `query` 兜底 |
| [LaTeX Suite](https://github.com/artisticat1/obsidian-latex-suite) | 强烈推荐 | 数学输入效率的第一杠杆：分数、上下标、矩阵、`\left(` 自动配对 |
| Excalidraw | 按需 | 手绘交换图/示意图；不装也能用图片 |
| Citations / Zotero 集成 | 按需 | 文献 >50 条再上；少量手写条目更省事 |
| Academic Notes / Math Booster | 二选一，非必须 | 自动编号能力很强，但与"名称即标识"冲突；若要用，全库统一，不要混用 |
| Spaced Repetition | 按需 | 适合背定义与定理陈述；本库不内置，保持写作工具纯粹 |

---

## 七、来源

- [Stacks Project](https://stacks.math.columbia.edu/) — 页式数学文本、标签导航、可引用可复用。采纳"标签为导航服务"。
- [dzackgarza · mathematical-obsidian-vault-steward](https://github.com/dzackgarza/ai/blob/main/opencode/skills/mathematical-obsidian-vault-steward/SKILL.md) — 粒度判据、INBOX 流水线、数学完整性纪律、"内容是内容不是容器"。本报告纪律部分的主要来源。
- [jeetsukumaran/MathWiki](https://github.com/jeetsukumaran/MathWiki) — 定型原子单元、`proved by` / `used by` 依赖字段。采纳类型化，不采纳彻底原子化。
- [Yaro2709/MathWiki](https://github.com/Yaro2709/MathWiki) — 同类做法的另一实现，用于交叉验证结构选择。
- [Anton Pusch · Math](https://antonpusch.de/latex/math/) — KaTeX/MathJax/LaTeX 兼容、内建宏优先、按需最小语法。本库宏纪律的直接来源。
- [Obsidian 论坛：数学与 Zettelkasten](https://forum.obsidian.md/t/how-use-obsidian-with-mathematics-at-the-university-zettelkasten-and-or-anything-else/90472) — 一章一页、再拆单元、原页退化为索引的实践路径。
- [Obsidian Math Callouts](https://github.com/WeMingT/Obsidian-Math-Callouts) — 中文社区的定理 callout 样式系统，本库 CSS 片段的风格参照。
- [Academic Notes](https://github.com/kristal-boltinn/academic-notes) — 自动编号与出版级排版的代表，用于评估"不采纳"的代价。
- [Math Booster](https://github.com/RyotaUshio/obsidian-latex-theorem-equation-referencer) — 定理环境与公式编号的另一实现，同上。
- [KaTeX 支持列表](https://katex.org/docs/supported)、[Obsidian 帮助](https://help.obsidian.md/) — 语法兼容性的事实依据。
- [Diátaxis](https://diataxis.fr/) — "页面服务于任务"的框架，用于判断页面该写什么。

---

## 八、本库落地映射

| 决策 | 落到哪个文件 |
|---|---|
| 范式模型：页是正文、单元是复用、内联默认 | `00-规则/范式.md` |
| 命名、frontmatter、`code`、链接、收件箱 | `00-规则/约定.md` |
| 页内编号、块锚点、重编号、校验脚本 | `00-规则/标号与引用.md` |
| Stacks 能力映射与可行性 | `00-规则/Stacks 复现.md` |
| 目录职责与移动/改名规则 | `00-规则/目录结构.md` |
| 符号与宏纪律 | `00-规则/符号表.md` |
| 定理环境样式 | `.obsidian/snippets/math-callouts.css` |
| 七种模板 | `90-模板/` |
| 索引：MOC / 单元总表 / 标签总表 | `30-索引/` |
| 写法示例：单元嵌入式 / 内联式 | `10-页/实分析/度量空间.md`、`10-页/概率论/概率论.md` |
| agent 执行约定 | `AGENTS.md` |

---

## 附：关于本次拉取的仓库

`https://github.com/connorphia/cairn.git` 在拉取时是**空仓库**（0 字节、0 提交、无任何 ref）。因此本库的范式不是从该仓库导入的，而是依据上述调研自建，并把 cairn 作为承载它的 vault。

若该仓库原本预期包含内容，可能的解释是：创建后未成功推送、或内容在别的分支/私有仓库。可用 `git ls-remote` 复核。

---

## 九、修订记录

### v2（2026-11-30，用户反馈后）

反馈原话大意：**能不能直接一张文档平铺，比如概率论？有的地方需要引用某个定理、例子，你的好像没有标号规则。**

判断：这是初版的两个真实缺口，不是误读。

1. **布局默认值错了。** 初版把"页 + 单元"当成主结构，但按教材学习时，读者的真实任务是"一章读下来"，平铺才是默认形态。修订：**单页平铺升为默认布局**，单元层改为"被第二篇页面引用时才提升"。
2. **页内编号缺失。** 初版只说"页面里可以有编号"，没给格式、锚点、重编号与校验流程，等于不可执行。修订：新增 `00-元/标号与引用.md`，确定 `类型 章.序` 编号 + 语义锚点 + 块引用的三级规则。

关键取舍没有变：**仍然拒绝全局自动编号**（绑定插件、重排漂移）。变的是承认"页内编号是必需品"，并用两条设计把它的维护成本压到最低：

- 编号带**章**号而不是节号 → 拆章/并章不漂移；
- 锚点**不含编号** → 重编号只改标题文本，所有链接保持有效。

这也解释了为什么"平铺"与"单元"能共存：平铺页内用编号（书本体验），跨页复用时提升为单元（稳定身份）。

### 待验证

- Obsidian 1.x 对 callout 末行块 ID 的支持：已在 `概率论` 页实测过语法，但**渲染效果需在 Obsidian 内确认**；若失效，退回标题链接（见 `标号与引用` §3）。
- 页码/定理号与具体版本的对应（Rudin 各章）：`50-文献/Rudin-PMA.md` 里仍标"待补"。

### v3（2026-11-30，第二次反馈后）

反馈：**不要按平铺，按调研最佳范式为准；Stacks Project 的构建格式在 Obsidian 中能否复现？规则集中到一个目录，目录结构美化。**

三处改动：

1. **撤销"平铺为默认"。** 改为 Stacks 式：页是正文（一章一页），页内结果默认**内联**；单元只在被第二页引用时提升。v2 把"整门课一篇"当默认是过度纠偏——Stacks 本身也不是一门课一篇，而是按章成页。
2. **补永久标签层。** 单元加 `code`（4 位，永不变、不重用），等价于 Stacks 的 `00A1` 标签；新增 `30-索引/标签总表.md` 做 tag lookup。编号只留在页内，永不进入跨页链接。
3. **规则集中 + 目录重排。** 规则全部收进 `00-规则/`；`INBOX` → `98-收件箱/`，`99-附件` → `95-附件/`，`00-元/` 拆掉（门厅升到库根）。移动只改目录不改文件名，`[[链接]]` 按 basename 解析，因此不受影响。

新增评估文档 `00-规则/Stacks 复现.md`：信息结构可复现约八成，构建链（编译期自动编号、单一源出 PDF/网站）不可复现。也记录了一条否定结论：**手写编号与自动编号插件不能并存**，两套计数器必然打架。

# AI 技能库（随仓库走）

本目录（`<仓库根>/.agents/skills/`）存放可被多个 AI / harness 使用的技能，采用 [Agent Skills](https://agentskills.io) 开放格式。
每个技能是一个带 `SKILL.md` 的目录，直接放在本目录下。

- **跟着仓库走**：技能和笔记一起进 git，克隆仓库就带着技能。
- **原生可用，不需要挂载**：`.agents/skills` 是跨工具的工作区级约定目录，ZCode、Antigravity、Codex、Copilot CLI 等
  在这个仓库里工作时会自动读取。
- **不干扰笔记**：Obsidian 忽略以点开头的目录，这些文件不会出现在笔记列表、搜索和关系图谱里。

## 目录结构

```
.agents/
├── .gitignore                 忽略 __pycache__ 与评测中间产物
└── skills/
    ├── README.md
    ├── bin/skills-mount.py    把技能挂到用户级目录或不读 .agents/skills 的 harness；规范校验
    ├── docs/                  调研与设计记录
    ├── template/              新技能模板（SKILL.template.md）
    └── obsidian-screenshot-to-markdown/
        ├── SKILL.md           流程与交付格式
        ├── references/        按需加载的规则：公式 / 表格 / 图表 / Obsidian 语法 / 校对清单
        ├── profiles/          目标库约定：_default、cairn
        ├── scripts/           img.py（放大镜）、lint_md.py（校验）、clipboard.py（剪贴板）
        ├── evals/             合成测试样例、评测提示词、迭代记录
        └── tests/             单元测试
```

## 技能索引

| 分类 | 技能 | 用途 |
| --- | --- | --- |
| `math` | [`math-screenshot-to-obsidian`](math-screenshot-to-obsidian/SKILL.md) | 把数学教材/讲义/板书截图转成 Obsidian Markdown：LaTeX 公式、TikZ 函数/几何图、Mermaid 流程图/统计图，支持任意模型与 harness |
| `obsidian` | [`obsidian-screenshot-to-markdown`](obsidian-screenshot-to-markdown/SKILL.md) | 把截图、照片里的排版、公式、表格、图表、图像精准转成 Obsidian Markdown，交付为一个粘贴块 |

## 为什么是扁平的

ZCode、Antigravity、Claude Code 等 harness **只扫描技能目录的下一层**（`<root>/<skill>/SKILL.md`），
所以技能不能再套一层分类文件夹。分类用两种方式表达：名称以分类开头（`obsidian-…`，在任何 harness 的技能列表里同类都排在一起），
以及 frontmatter 里的 `metadata.category`。

也不在仓库里放目录联接来“既分类又扁平”：git 对 Windows 目录联接的处理不可靠，而本仓库的 obsidian-git 会自动 `add -A`，
联接要么被当成文件提交、要么把目标内容重复提交一遍。

## 让其他 harness、其他工作区也能用

```bash
python .agents/skills/bin/skills-mount.py list      # 技能、各 harness 目录状态、已登记的挂载
python .agents/skills/bin/skills-mount.py mount     # 挂到 ~/.agents/skills（以及已安装的 WorkBuddy）
python .agents/skills/bin/skills-mount.py sync      # copy 模式的副本重新复制
python .agents/skills/bin/skills-mount.py unmount   # 卸载本工具挂载的东西（不碰来源不明的目录）
python .agents/skills/bin/skills-mount.py check     # 按 Agent Skills 规范校验技能
```

| harness | 技能目录 | 用法 |
| --- | --- | --- |
| ZCode、Antigravity、Codex、Copilot CLI、opencode… | `<仓库>/.agents/skills` | **什么都不用做**，在仓库里工作时就生效 |
| 同上，但想在别的仓库里也用 | `~/.agents/skills` | `mount`（默认） |
| WorkBuddy | `~/.workbuddy/skills` | 上级目录存在时 `mount` 默认包含 |
| Claude Code | `~/.claude/skills` | `mount --harness claude`（它不读 `.agents/skills`） |
| GitHub Copilot | `~/.copilot/skills` | `mount --harness copilot` |
| Qoder | `~/.qoder-cn/skills` | `mount --harness qoder`（路径未经文档证实） |
| DeepSeek Harness | — | 技能随市场插件分发，发现路径未查明 |

挂载用目录联接（Windows，不需要管理员权限）或符号链接（macOS / Linux），指向的就是仓库里的这份文件，改了不用重新挂。
挂到 `~/.agents/skills` 后，ZCode 里用户级会盖过工作区级——内容是同一份，没有差别。
某个 harness 不认联接时，对它单独用 `--mode copy`，之后改动技能记得 `sync`。

安全约定：挂载脚本只改动自己登记过的路径（清单在 `~/.agents/.skills-mount-manifest.json`，不进仓库），
或本身就是指向本仓库技能的链接；遇到同名但来源不明的目录一律跳过。

## 新增技能

1. 复制 `template/` 到 `.agents/skills/<分类>-<名称>/`，把 `SKILL.template.md` 改名为 `SKILL.md`。
2. `name` 与目录名一致：小写字母、数字、单个连字符，不超过 64 字符。
3. `description` 只占一行，先写“做什么 + 什么时候用”，触发关键词放在前 250 个字符内（ZCode 只把前 250 个字符给模型看）。
4. 只用规范字段：`name`、`description`、`license`、`compatibility`、`metadata`、`allowed-tools`；`metadata.category` 写分类。
5. SKILL.md 正文不超过 500 行、24000 字节；细节放 `references/`，让模型按需读。
6. `python .agents/skills/bin/skills-mount.py check` 通过后，在 `.agents/skills/README.md` 的技能索引里加一行；
   已经挂载过的话再 `sync`。

## 写技能的约定

- **与 harness 无关**：按“能力”描述（看图 / 跑脚本 / 存文件），不写某个 harness 特有的工具名或子代理机制；
  `<skill>` 指向 SKILL.md 所在目录，文件引用用相对路径。
- **脚本先只用标准库**；确实需要第三方库时在脚本开头说明并给出安装命令。
- **脚本不要往输入文件旁边写东西**：输入可能就在笔记库的附件目录里，中间产物一律放系统临时目录或用户指定的位置。
- **能用规则查出来的问题就交给脚本**：确定性校验比提示词里的“请注意……”可靠得多。
- **给降级路径**：缺脚本能力时怎么办、核心能力（如看图）缺失时明确告知而不是臆造。
- 中文撰写，术语保留英文；description 中英关键词都放，方便中英文请求都能触发。
- 新技能最好带上 `tests/`（`python -m unittest discover -s tests`）和 `evals/`（样例 + 评测提示词 + 迭代记录）。

## 相关文档

- [截图识别技能：调研与设计](docs/2026-12-21-截图识别技能-调研与设计.md)
- [Agent Skills 规范](https://agentskills.io/specification)

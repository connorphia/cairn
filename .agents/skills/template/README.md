# 新技能模板

1. 把本目录复制到 `.agents/skills/<分类>-<名称>/`。
2. 把 `SKILL.template.md` 改名为 `SKILL.md`，按下面的规则填写。
3. `python .agents/skills/bin/skills-mount.py check` 通过后，在 `.agents/skills/README.md` 的技能索引里加一行。

规则：

1. `name` 与目录名完全一致：小写字母、数字、单个连字符，≤ 64 字符，并以分类开头（`obsidian-…`）；
   `metadata.category` 写同一个分类。
2. `description` 只占一行：先写“做什么 + 什么时候用”，触发关键词放在前 250 个字符内。
3. 只使用 Agent Skills 规范字段：`name`、`description`、`license`、`compatibility`、`metadata`、`allowed-tools`。
4. `scripts/` 里的脚本先写成只用标准库；确实需要第三方库时，在脚本开头说明并给出安装命令。
   脚本不要往输入文件旁边写东西——输入可能就在用户的笔记库里。
5. SKILL.md 正文控制在 500 行、24000 字节以内；细节放 `references/`，按需加载。
6. 最好带上 `tests/`（`python -m unittest discover -s tests`）和 `evals/`（样例 + 评测提示词 + 迭代记录）。

目录约定：

```
<分类>-<名称>/
├── SKILL.md        必需：元数据 + 流程
├── scripts/        可选：模型可以调用的脚本
├── references/     可选：按需阅读的规则文档
├── profiles/       可选：按目标环境切换的约定
├── evals/          可选：测试样例与迭代记录
└── tests/          可选：脚本的单元测试
```

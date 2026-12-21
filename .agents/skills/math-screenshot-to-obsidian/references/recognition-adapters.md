# 视觉识别通道（与模型 / harness 无关）

本文件只解决一个问题：怎样把截图变成可靠的文字与图规格。核心原则是**不绑定任何 agent 产品或专有工具**；只要满足“能读图 + 能运行 Python”任一组合就能工作。

## 1. 选择通道

1. **原生视觉**：宿主模型能直接看图（附件、图片读取、`view_image` 类工具、多模态消息）。直接看；长图或小字按第 3 节裁剪放大。
2. **通用视觉桥（纯文本模型 / 无视觉 harness 的默认方案）**：运行 `scripts/vision_bridge.py`，调用任意 **OpenAI 兼容 `/chat/completions`** 的视觉模型（云端网关、自建 vLLM、LM Studio、本地 Ollama 都行）。主模型和 harness 不需要会看图，只要有 Python 3 + 网络/本地服务 + 一个视觉模型配置。
3. **harness 自带视觉工具或视觉子代理**：把第 4 节提示词交给它；要求只返回事实清单或 Markdown，不要解释。
4. **本机 OCR 工具**：宿主没有视觉也没有可用视觉模型时，可用 Pix2Text / Mathpix 等（第 6 节，未内嵌）。
5. **都没有**：停下来告诉用户缺视觉通道，请其换带视觉的模型/配置视觉桥/提供 OCR 文本。不要从文件名或上下文猜图片内容。

## 2. 通用视觉桥：`scripts/vision_bridge.py`

只依赖 Python 3.8+ 标准库（`urllib` / `json` / `base64`），无第三方包。脚本只负责“把本地图片按标准格式发给视觉模型并取回文本”，不绑定具体厂商。

### 配置（只从环境变量或非敏感参数读取；API Key 绝不通过命令行传入）

| 环境变量 | 回退变量 | 说明 |
| --- | --- | --- |
| `MATH_SHOT_VISION_BASE_URL` | `OPENAI_BASE_URL` | OpenAI 兼容 API 根地址；默认 `https://api.openai.com/v1`。若已以 `/chat/completions` 结尾则原样使用；支持 `--base-url` 覆盖（本地地址方便） |
| `MATH_SHOT_VISION_MODEL` | `OPENAI_MODEL` | **必填**，必须是支持图片输入的视觉模型名；支持 `--model` 覆盖 |
| `MATH_SHOT_VISION_API_KEY` | `OPENAI_API_KEY` | 云端端点需要；本地 Ollama/vLLM 可留空。脚本不打印、不写入文件、不接受命令行传入 |

### 示例

```powershell
# 云端 OpenAI 兼容端点（把地址/模型名换成你的；先在本机设置好 API Key 环境变量，不要写进仓库或聊天）
$env:MATH_SHOT_VISION_BASE_URL = 'https://api.example.com/v1'
$env:MATH_SHOT_VISION_MODEL = 'your-vision-model'
# $env:MATH_SHOT_VISION_API_KEY = '...'   # 在本机设置，不要提交、不要发给聊天
python .agents/skills/math-screenshot-to-obsidian/scripts/vision_bridge.py --image C:/path/page.png --mode transcribe

# 本地 Ollama（图片不出本机；无需 API Key；模型名用 ollama list 中已安装的视觉模型）
$env:MATH_SHOT_VISION_BASE_URL = 'http://127.0.0.1:11434/v1'
$env:MATH_SHOT_VISION_MODEL = 'qwen2.5vl:7b'
python .agents/skills/math-screenshot-to-obsidian/scripts/vision_bridge.py --image C:/path/page.png --mode transcribe --out C:/path/page.md
```

macOS / Linux 用 `export NAME=value` 设置同样的环境变量，把 `python` 换成 `python3`。脚本会自动把 `/v1` 与 `/chat/completions` 拼成完整端点。

### 模式与输出

| 参数 | 作用 |
| --- | --- |
| `--image PATH` | 要识别的图片（png/jpg/jpeg/webp/gif/bmp）；可重复传多个，一次请求发送多张 |
| `--mode transcribe` | 默认；逐字转写为 Obsidian Markdown（第一遍） |
| `--mode figure` | 输出某张图的事实清单（第二遍：函数/几何/流程/数据图规格） |
| `--mode data` | 要求模型只返回数据图表 JSON（title/categories/values…） |
| `--mode custom` + `--prompt` / `--prompt-file` | 自定义提示词（例如只识别一个局部公式） |
| `--out FILE` | 模型文本写入 UTF-8 文件，标准输出只打印 JSON 摘要（适合代理继续处理） |
| `--dry-run` | 不发请求，只打印端点/模型/图片数/提示词长度/是否配置 Key，便于检查环境 |
| `--max-tokens`、`--temperature`、`--timeout` | 可选；默认不发送 token/温度参数（部分推理模型拒绝）；超时默认 180 秒 |

- 脚本以标准 `messages[].content` 发送文本 + `image_url`（`data:image/...;base64,...`），兼容 OpenAI Chat Completions 风格的服务。仅支持原生 Anthropic/Gemini 私有协议的端点时，用它们各自的 OpenAI 兼容网关，或用 harness 自带视觉（第 1 节）。
- 退出码：`0` 成功；`1` 网络/HTTP/响应错误（错误信息含 HTTP 状态与响应片段，不含 Key）；`2` 配置或输入错误（缺模型、图片不存在、类型不支持等）。
- 隐私：图片会被发送到 `BASE_URL` 指向的服务。云端即离开本机；本地 Ollama/vLLM 不出本机。用户要求离线/保密时只用本地端点或本机 OCR。
- 测试记录：用本地 mock HTTP 服务验证了请求路径/字段、多图、`--out`、`--dry-run`、列表式 content、401 报错且不泄露 Key、空响应、缺模型、非法图片类型；未对真实第三方视觉端点做联网验证（取决于你配置的模型是否支持图片输入）。

## 3. 裁剪、放大与切片：`scripts/prepare_crop.py`

行高太小（约 < 18px）、长截图、多栏、多图、倾斜或手写时，先裁成“正文块 / 每个图 / 表格”的小图，再分别识别；普通单图无需多此一举。需要 Pillow（缺失时 `pip install pillow`，不自动安装；仅依赖 Pillow，其他脚本纯标准库）。

```powershell
python .agents/skills/math-screenshot-to-obsidian/scripts/prepare_crop.py C:/path/page.png --info
python .agents/skills/math-screenshot-to-obsidian/scripts/prepare_crop.py C:/path/page.png --out C:/path/crop.png --box 120,80,1520,860 --scale 2
python .agents/skills/math-screenshot-to-obsidian/scripts/prepare_crop.py C:/path/page.png --outdir C:/path/tiles --grid 2x2 --scale 1.5
```

- `--box x0,y0,x1,y1` 是原图像素坐标（左上为 `(0,0)`）；脚本打印 JSON 摘要（每个输出的路径、裁剪框、尺寸）。
- `--grid ROWSxCOLS` 生成互不重叠的瓦片；公式或图跨接缝时用 `--box` 按内容重裁，不要硬拼两片结果。
- 裁剪只用于看清和单独分析图；最终正文仍是 Markdown，不把整页原图贴回当结果。

## 4. 两遍识别提示词（可交给任何视觉模型/工具）

### Pass 1：全文转写

```text
逐字转写图片中的数学教材内容，按阅读顺序输出 Obsidian Markdown：
- 正文、标题、定理/例题编号、列表、表头与单元格都保留；忽略页眉、页脚、页码。
- 行内公式用 $...$，独立公式用 $$...$$（$$ 独占行）；LaTeX 保留上下标、极限、分段函数、矩阵、编号。
- 公式内不要写中文；不要把公式改写成等价但不同的含义，不要翻译、不要补解。
- 看不清的字符写 [?]，不要猜。
- 图表位置用 [FIGURE 1: 图题或短描述] 占位，图表细节稍后单独分析。
只输出转写后的 Markdown，不要解释。
```

### Pass 2：逐图规格

```text
你在做“按图重绘”的前期分析。只根据图片中可见内容，输出事实清单；不要补充图里没有的信息。
- 图类型（函数图像 / 几何图 / 流程图 / 数据图表 / 表格 / 其他）
- 图题、编号、图例、单位
- 函数图：印出的函数表达式（若没有印，明确说“未标表达式”）、坐标轴标签与范围、刻度、关键点及坐标、虚线/辅助线、曲线线型与颜色含义
- 几何图：顶点与标签、各边/线段长度、直角与平行标记、虚线、问号或未知量位置
- 流程图：每个节点的类型（矩形/菱形/圆角）与文字、所有有向边、边标签、回边指向
- 数据图表：标题、横纵轴标签与范围、图例、每个类别/系列的精确数值；若图上没有标数值，写“约”并标明是读数估计
- 看不清的地方列在 uncertainties 中
```

### 数据图表：要求纯 JSON

```text
读取这张数据图表，只输出一个 JSON 对象（不要代码围栏、不要解释）：
{"title":"...","x_label":"...","y_label":"...","y_min":0,"y_max":0,"categories":["..."],"values":[0],"uncertainties":["..."]}
保留可见的标题、轴标签、单位、类别与精确数值；图上没标数值时按刻度估读并在 uncertainties 里说明。
```

拿到结果后自己核对类别数与数值个数，再生成 Mermaid 与 Markdown 表；模型编出的数值一律不得直接使用。

## 5. 宿主专用适配器（可选，不是依赖）

### MiniMax Code 的 matrix 视觉工具（本机实测，可选）

只有当运行在带 `mcode-tools` 的 MCode 环境、且不想配置 OpenAI 兼容端点时才用这条通道；其他 harness 直接忽略本节。按 `mcode-tools-master` 的要求，运行 CLI 前先加载该技能；参数用 `--args-file` 传入（Windows 下内联 JSON 易被引号破坏）：

```powershell
# 1. 上传图片，得到临时 HTTPS URL（图片会生成约 24 小时有效的临时云端 URL）
$up = (mcode-tools upload-temp-url "C:/path/crop.png") | ConvertFrom-Json
$up.temp_url

# 2. 写请求 JSON：每个图一个 image_info；prompt 用第 4 节模板
$payload = @{
  image_info = @(
    @{ url = $up.temp_url; mime_type = "image/png"; prompt = "（第 4 节 Pass 1 或 Pass 2 提示词）" }
  )
} | ConvertTo-Json -Depth 6
Set-Content -Path "$env:TEMP\vision-args.json" -Value $payload -Encoding UTF8

# 3. 调用并取 description
$raw = mcode-tools connector call connector__matrix__describe_images --args-file "$env:TEMP\vision-args.json"
$resp = $raw | ConvertFrom-Json
$resp.results | ForEach-Object { $_.success; $_.description }
```

返回结构：`{"code":0,"message":"ok","results":[{"success":true,"description":"...","error":""}]}`。`describe_images` 只接受 HTTPS URL，所以需要先上传；一次可带多张图，Prompts 按“全文”与“图规格”分开更稳；返回若带代码围栏或单行 `$$...$$`，按 `obsidian-output.md` 重新规整。隐私要求高时不要走云端上传，改用本地视觉端点。

### 其他 harness

用其自带的看图工具、图片附件或多模态子代理，把第 4 节提示词交给它即可；工具名和参数以该 harness 的文档为准，本 skill 不依赖任何固定工具名。不自动发现本 skill 的 harness，直接让它读取 `SKILL.md` 文件（或把 `.agents/skills/math-screenshot-to-obsidian/` 放进该 harness 的用户级技能目录）。

## 6. 无视觉时的本机 OCR 兜底（未内嵌，按需）

- **Pix2Text**（开源 Python；版面、表格、数学公式转 Markdown）：https://github.com/breezedeus/Pix2Text 。需自行安装依赖与模型；适合本机/离线批量处理，先小样验证再批量。
- **Mathpix**（商业 API/客户端）：公式、表格、手写识别强；有配额/费用与上传隐私考虑。
- 两者都**没有**打包进本 skill，也不作为默认依赖；OCR 结果同样要过 `validate_obsidian_math.py --strict` 并人工核对关键公式与数值。

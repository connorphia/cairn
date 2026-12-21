#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Call any OpenAI-compatible vision endpoint to read a screenshot.

This is the vendor-neutral recognition fallback: a text-only model or harness
that can run Python but cannot see images can still produce a transcription or
figure spec by calling a vision-capable model behind /chat/completions.

Configuration comes from environment variables (the API key is never logged or
accepted as a command-line argument):
  MATH_SHOT_VISION_BASE_URL   fallback OPENAI_BASE_URL   default https://api.openai.com/v1
  MATH_SHOT_VISION_API_KEY    fallback OPENAI_API_KEY    optional for local endpoints
  MATH_SHOT_VISION_MODEL      fallback OPENAI_MODEL      required; must be a vision-capable model

The request goes to {base_url}/chat/completions unless base_url already ends
with /chat/completions. Images are read locally and sent as base64 data URLs.
For private images, point BASE_URL at a local OpenAI-compatible server such as
Ollama (http://127.0.0.1:11434/v1) with an installed vision model.

Usage:
  python vision_bridge.py --image page.png --mode transcribe
  python vision_bridge.py --image figure.png --mode figure --out figure-spec.txt
  python vision_bridge.py --image chart.png --mode data
  python vision_bridge.py --image page.png --mode custom --prompt-file prompt.txt
  python vision_bridge.py --image page.png --mode transcribe --dry-run

Exit codes: 0 ok, 1 request/response error, 2 usage/config/input error.
Python 3.8+, standard library only.
"""
import argparse
import base64
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request

TRANSCRIBE_PROMPT = """逐字转写图片中的数学教材内容，按阅读顺序输出 Obsidian Markdown：
- 正文、标题、定理/例题编号、列表、表头与单元格都保留；忽略页眉、页脚、页码。
- 行内公式用 $...$，独立公式用 $$...$$（$$ 独占行）；LaTeX 保留上下标、极限、分段函数、矩阵、编号。
- 公式内不要写中文；不要改写、翻译或补解，不要添加原文没有的内容。
- 看不清的字符写 [?]，不要猜。
- 图表位置用 [FIGURE 1: 图题或短描述] 占位，图表细节稍后单独分析。
只输出转写后的 Markdown，不要解释。"""

FIGURE_PROMPT = """你在做“按图重绘”的前期分析。只根据图片中可见内容输出事实清单，不要补充图里没有的信息：
- 图类型（函数图像 / 几何图 / 流程图 / 数据图表 / 表格 / 其他），图题、编号、图例、单位
- 函数图：印出的函数表达式（若没有印，明确写“未标表达式”）、坐标轴标签与范围、刻度、关键点及坐标、虚线/辅助线、曲线线型与颜色含义
- 几何图：顶点与标签、各边/线段长度、直角与平行标记、虚线、问号或未知量位置
- 流程图：每个节点的形状（矩形/菱形/圆角）与文字、所有有向边、边标签、回边指向
- 数据图表：标题、横纵轴标签与范围、图例、每个类别/系列的精确数值；若图上没有标数值，写“约”并标明是读数估计
- 看不清的地方列在 uncertainties 中
只输出清单。"""

DATA_PROMPT = """读取这张数据图表，只输出一个 JSON 对象（不要代码围栏、不要解释）：
{"title": "...", "x_label": "...", "y_label": "...", "y_min": 0, "y_max": 0, "categories": ["..."], "values": [0], "uncertainties": ["..."]}
保留图上可见的标题、轴标签、单位、类别与精确数值；图上没有标数值时按刻度估读并在 uncertainties 中说明。"""

PROMPTS = {'transcribe': TRANSCRIBE_PROMPT, 'figure': FIGURE_PROMPT, 'data': DATA_PROMPT}
MIME_OVERRIDES = {
    '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
    '.webp': 'image/webp', '.gif': 'image/gif', '.bmp': 'image/bmp',
}


def read_prompt(args):
    if args.prompt_file:
        with open(args.prompt_file, 'r', encoding='utf-8-sig') as f:
            return f.read()
    if args.prompt:
        return args.prompt
    if args.mode == 'custom':
        raise ValueError('--mode custom requires --prompt or --prompt-file')
    return PROMPTS[args.mode]


def image_data_url(path):
    if not os.path.isfile(path):
        raise ValueError('image not found: %s' % path)
    ext = os.path.splitext(path)[1].lower()
    mime = MIME_OVERRIDES.get(ext) or mimetypes.guess_type(path)[0]
    if not mime or not mime.startswith('image/'):
        raise ValueError('unsupported image type: %s (use png, jpg, jpeg, webp, gif or bmp)' % path)
    with open(path, 'rb') as f:
        raw = f.read()
    if not raw:
        raise ValueError('image is empty: %s' % path)
    return 'data:%s;base64,%s' % (mime, base64.b64encode(raw).decode('ascii'))


def endpoint_for(base_url):
    base = base_url.strip().rstrip('/')
    if base.endswith('/chat/completions'):
        return base
    return base + '/chat/completions'


def extract_text(data):
    choices = data.get('choices') if isinstance(data, dict) else None
    if not isinstance(choices, list) or not choices:
        err = data.get('error') if isinstance(data, dict) else None
        detail = ''
        if isinstance(err, dict):
            detail = ' (%s)' % (err.get('message') or err.get('code') or 'unknown error')
        raise ValueError('response has no choices%s' % detail)
    first = choices[0] if isinstance(choices[0], dict) else {}
    message = first.get('message') if isinstance(first.get('message'), dict) else {}
    content = message.get('content')
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict) and part.get('type') in ('text', 'output_text') and isinstance(part.get('text'), str):
                parts.append(part['text'])
        content = ''.join(parts)
    if not isinstance(content, str) or not content.strip():
        fallback = first.get('text')
        if isinstance(fallback, str) and fallback.strip():
            content = fallback
    if not isinstance(content, str) or not content.strip():
        raise ValueError('response contained no text content')
    return content.strip(), first.get('finish_reason')


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='Call an OpenAI-compatible vision model to transcribe a math screenshot (stdlib only).')
    ap.add_argument('--image', action='append', required=True, help='image path; repeat to send multiple images in one request')
    ap.add_argument('--mode', choices=sorted(list(PROMPTS) + ['custom']), default='transcribe', help='built-in prompt: transcribe, figure, data or custom (default: transcribe)')
    ap.add_argument('--prompt', help='custom prompt override')
    ap.add_argument('--prompt-file', help='read custom prompt from a UTF-8 file')
    ap.add_argument('--out', help='write model text to this UTF-8 file instead of stdout; prints a JSON summary')
    ap.add_argument('--base-url', help='override MATH_SHOT_VISION_BASE_URL, e.g. http://127.0.0.1:11434/v1')
    ap.add_argument('--model', help='override MATH_SHOT_VISION_MODEL')
    ap.add_argument('--max-tokens', type=int, help='optional max_tokens value; omit for provider default')
    ap.add_argument('--temperature', type=float, help='optional temperature; omit for provider default')
    ap.add_argument('--timeout', type=float, default=180.0, help='HTTP timeout seconds (default 180)')
    ap.add_argument('--dry-run', action='store_true', help='validate config/images and print a request summary without network')
    args = ap.parse_args(argv)

    try:
        prompt = read_prompt(args)
    except (OSError, ValueError) as e:
        print('ERROR: %s' % e, file=sys.stderr)
        return 2
    base_url = (args.base_url or os.environ.get('MATH_SHOT_VISION_BASE_URL') or os.environ.get('OPENAI_BASE_URL') or 'https://api.openai.com/v1').strip()
    model = (args.model or os.environ.get('MATH_SHOT_VISION_MODEL') or os.environ.get('OPENAI_MODEL') or '').strip()
    api_key = (os.environ.get('MATH_SHOT_VISION_API_KEY') or os.environ.get('OPENAI_API_KEY') or '').strip()
    if not model:
        print('ERROR: no vision model configured. Set MATH_SHOT_VISION_MODEL (or OPENAI_MODEL / --model) to a vision-capable model name.', file=sys.stderr)
        return 2
    if not base_url.startswith(('http://', 'https://')):
        print('ERROR: base URL must start with http:// or https:// (got %r)' % base_url, file=sys.stderr)
        return 2
    endpoint = endpoint_for(base_url)
    if not endpoint.lower().startswith(('http://', 'https://')):
        print('ERROR: invalid endpoint URL', file=sys.stderr)
        return 2

    try:
        images = [image_data_url(p) for p in args.image]
    except (OSError, ValueError) as e:
        print('ERROR: %s' % e, file=sys.stderr)
        return 2

    if args.dry_run:
        print(json.dumps({
            'dry_run': True, 'endpoint': endpoint, 'model': model,
            'mode': args.mode, 'images': [os.path.abspath(p) for p in args.image],
            'prompt_chars': len(prompt), 'api_key_configured': bool(api_key),
            'note': 'image bytes are read locally and would be sent as base64 data URLs',
        }, ensure_ascii=False, indent=2))
        return 0

    parts = [{'type': 'text', 'text': prompt}]
    for data_url in images:
        parts.append({'type': 'image_url', 'image_url': {'url': data_url}})
    payload = {
        'model': model,
        'messages': [{'role': 'user', 'content': parts}],
        'stream': False,
    }
    if args.max_tokens is not None:
        if args.max_tokens <= 0:
            print('ERROR: --max-tokens must be positive', file=sys.stderr)
            return 2
        payload['max_tokens'] = args.max_tokens
    if args.temperature is not None:
        payload['temperature'] = args.temperature
    body = json.dumps(payload).encode('utf-8')
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json', 'User-Agent': 'math-screenshot-to-obsidian-vision-bridge/1.0'}
    if api_key:
        headers['Authorization'] = 'Bearer ' + api_key
    req = urllib.request.Request(endpoint, data=body, headers=headers, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=args.timeout) as resp:
            raw = resp.read().decode('utf-8', errors='replace')
    except urllib.error.HTTPError as e:
        detail = ''
        try:
            detail = e.read().decode('utf-8', errors='replace')[:1200]
        except Exception:
            pass
        print('ERROR: vision endpoint returned HTTP %s at %s%s' % (e.code, endpoint, (': ' + detail) if detail else ''), file=sys.stderr)
        return 1
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        print('ERROR: cannot reach vision endpoint %s: %s' % (endpoint, e), file=sys.stderr)
        return 1
    try:
        data = json.loads(raw)
    except ValueError:
        print('ERROR: vision endpoint returned non-JSON response (%d chars)' % len(raw), file=sys.stderr)
        return 1
    try:
        text, finish_reason = extract_text(data)
    except ValueError as e:
        print('ERROR: %s' % e, file=sys.stderr)
        return 1
    if finish_reason == 'length':
        print('WARN: model stopped at the output limit (finish_reason=length); consider a shorter crop or --max-tokens.', file=sys.stderr)
    if args.out:
        try:
            parent = os.path.dirname(os.path.abspath(args.out))
            if parent and not os.path.isdir(parent):
                os.makedirs(parent, exist_ok=True)
            with open(args.out, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text + '\n')
        except OSError as e:
            print('ERROR: cannot write %s: %s' % (args.out, e), file=sys.stderr)
            return 2
        print(json.dumps({'ok': True, 'out': os.path.abspath(args.out), 'chars': len(text), 'model': model, 'finish_reason': finish_reason}, ensure_ascii=False))
    else:
        print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())

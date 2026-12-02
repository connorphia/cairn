# 按固定版本重装 cairn 的 Obsidian 插件
# 用法（在库根目录）：powershell -ExecutionPolicy Bypass -File 工具/安装插件.ps1
# 需要能访问 api.github.com 与 objects.githubusercontent.com；如走本地代理，先设置环境变量：
#   $env:HTTPS_PROXY="http://127.0.0.1:10808"
#
# 只装「当前使用」的 4 个插件。2026-11-30 已卸载并移出本脚本：
#   - obsidian-citation-plugin 0.4.5（2022，无法在 Obsidian 1.12 保持启用）
#   - math-booster 2.2.0（2023，已知加载 bug，且与本库手写编号冲突）
# 版本必须与 规则/插件清单.md 一致。

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$pluginDir = Join-Path $root ".obsidian\plugins"

$plugins = @(
    @{ id = "dataview";                   repo = "blacksmithgu/obsidian-dataview";           tag = "0.5.68"  },
    @{ id = "obsidian-latex-suite";       repo = "artisticat1/obsidian-latex-suite";         tag = "1.14.5"  },
    @{ id = "obsidian-excalidraw-plugin"; repo = "zsviczian/obsidian-excalidraw-plugin";     tag = "2.29.4"  },
    @{ id = "obsidian-style-settings";    repo = "community-archive/obsidian-style-settings"; tag = "1.0.9"   }
)

New-Item -ItemType Directory -Force -Path $pluginDir | Out-Null

foreach ($p in $plugins) {
    Write-Host "==> $($p.id) @ $($p.tag)"
    $rel = Invoke-RestMethod "https://api.github.com/repos/$($p.repo)/releases/tags/$($p.tag)" `
        -Headers @{ "User-Agent" = "cairn-installer" } -TimeoutSec 60

    $dir = Join-Path $pluginDir $p.id
    New-Item -ItemType Directory -Force -Path $dir | Out-Null

    foreach ($name in @("manifest.json", "main.js", "styles.css")) {
        $asset = $rel.assets | Where-Object { $_.name -eq $name }
        if (-not $asset) { Write-Host "    (skip $name, not in release)"; continue }
        Invoke-WebRequest -Uri $asset.browser_download_url -OutFile (Join-Path $dir $name) `
            -UseBasicParsing -TimeoutSec 300
        Write-Host "    $name  $([math]::Round($asset.size / 1KB)) KB"
    }

    $mf = Get-Content -Raw (Join-Path $dir "manifest.json") | ConvertFrom-Json
    if ($mf.id -ne $p.id) { throw "manifest.id=$($mf.id) 与目录名 $($p.id) 不一致" }
}

Write-Host ""
Write-Host "全部装好。启用清单见 .obsidian/community-plugins.json；" -ForegroundColor Green
Write-Host "回到 Obsidian 按 Ctrl+R 重载应用（Academic Notes 默认不启用）。"

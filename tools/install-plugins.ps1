# 按固定版本重装 cairn 的 Obsidian 插件
# 用法（在库根目录）：powershell -ExecutionPolicy Bypass -File tools/install-plugins.ps1
# 需要能访问 api.github.com 与 objects.githubusercontent.com；如走本地代理，先设置环境变量：
#   $env:HTTPS_PROXY="http://127.0.0.1:7897"

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$pluginDir = Join-Path $root ".obsidian\plugins"

# 版本必须与 00-规则/插件清单.md 一致
$plugins = @(
    @{ id = "dataview";                     repo = "blacksmithgu/obsidian-dataview";                 tag = "0.5.70"  },
    @{ id = "obsidian-latex-suite";         repo = "artisticat1/obsidian-latex-suite";               tag = "1.14.5"  },
    @{ id = "obsidian-excalidraw-plugin";   repo = "zsviczian/obsidian-excalidraw-plugin";           tag = "2.29.4"  },
    @{ id = "obsidian-citation-plugin";     repo = "hans/obsidian-citation-plugin";                   tag = "0.4.5"   },
    @{ id = "math-booster";                 repo = "RyotaUshio/obsidian-latex-theorem-equation-referencer"; tag = "2.2.0" },
    @{ id = "academic-notes";               repo = "Kristal-Boltinn/academic-notes";                 tag = "2.15.7"  }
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
Write-Host "回到 Obsidian 按 Ctrl+R 重载应用。"

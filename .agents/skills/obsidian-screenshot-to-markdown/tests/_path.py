"""把技能的 scripts/ 目录和技能库的 bin/ 目录加入 import 路径，供各测试模块使用。"""
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL_DIR / "scripts"
LIB_BIN = SKILL_DIR.parent / "bin"   # .agents/skills/bin

for p in (str(SCRIPTS), str(LIB_BIN)):
    if p not in sys.path:
        sys.path.insert(0, p)

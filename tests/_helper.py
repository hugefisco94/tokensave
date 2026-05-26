"""테스트 공통 헬퍼 — scripts/ 를 import 경로에 추가.

tokensave 스크립트는 표준 라이브러리만 쓰므로 별도 설치/픽스처 불필요.
"""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

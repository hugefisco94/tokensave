# Changelog

## [Unreleased] — `refactor/global-guidelines-ooda` (2026-05-26)

전역 지침(모델 티어 배분 · 결정적 작업의 코드화 · SSOT 정합성) + `agents-best-practices`
하네스 체크리스트 정렬 + OODA 사이버네틱 자가개선 사이클 기반 리팩토링.
독립 검증: Codex(gpt-5.3-codex) 코드 리뷰 + stdlib unittest 46 케이스 + self-audit dogfooding.

### Fixed (버그)

- **`audit.py` 단일 하네스 스캔 버그** — 단일 모드에서 `skill_path.parent.parent` 로 repo
  전체를 스캔하던 문제. 이제 대상 SKILL.md 하나만 평가(`analyze_skill_md` 분리).
  self-audit dogfooding 이 자기 자신을 정상 평가하도록 복원.
- **`audit.py` taxonomy.json 미로드 (데드코드)** — `load_taxonomy()` 경로 후보에 정본
  위치 `references/taxonomy.json` 이 누락돼 항상 빈 dict 반환 + 그나마 결과를 무시.
  이제 taxonomy.json 을 sources/severity/title 의 **SSOT** 로 실제 활용(`build_taxonomy_meta`).
- **`audit.py` R3a UNKNOWN→PASS 왜곡 (H3)** — role-tier mix 검증 불가 시 `True`(met)
  반환하여 mix 부재가 PASS 로 왜곡되던 것을 3상태(True/False/None)로 분리.
  검증 불가(None)는 met 산정에서 제외하고 별도 evidence(`unknown`)로 출력.
- **`audit.py` `render_md` 죽은 로직** — 판정 카운트 루프의 무의미한 덮어쓰기 정리.
- **`audit.py` / `hook_check.py` 한국어 `\b` (L1)** — 한글에 ASCII word boundary 를 사용해
  조사("매핑을", "해시값", "병렬로")가 붙으면 매칭 실패하던 false negative 제거.
  영문 키워드만 `\b` 유지 — `model_selector.py` 의 기존 규칙과 일관.
- **`hook_check.py` stdin 견고성 (H1)** — 무제한 `stdin.read()` + dict 미검증으로 비-dict
  JSON 입력 시 `.get()` 크래시 → "exit 0 보장" 위반. 1MB cap + `isinstance` 격리.
- **`hook_check.py` ReDoS 표면 (M5)** — 대형 입력에 정규식을 먼저 적용하던 순서를
  길이 검사 우선 + 50K truncate 로 변경.
- **`hook_check.py` docstring** — `--self-test` → `self-test` (실제 positional argument 일치).
- **`estimate_cost.py` 입력 검증 (H4)** — 음수 토큰·범위 밖 `cache_hit_ratio` 가 음수 비용/
  왜곡 절감률을 내던 것을 함수 진입부 + CLI 양쪽에서 `ValueError`/exit 2 로 차단.
- **`audit.py` R5 부정 문맥 (L2)** — "캐싱 없음/미사용/미지원" 같은 부정 문맥도 caching
  언급으로 인정해 PASS 처리하던 것을 부정 패턴 차감으로 보정.
- **함수 내부 import 제거** — `audit.py` `discover_paths` 의 `import os, json` 을 모듈 상단으로.

### Added

- **`model_selector.py` 복합 작업 감지 (H2)** — "PDF 추출 후 아키텍처 결정" 같은
  결정적+reasoning 복합 작업에 2-phase 분리 권고 노트.
- **`tests/`** — stdlib `unittest` 46 케이스 (estimate_cost · model_selector · audit ·
  hook_check + 버그별 회귀 테스트). 외부 의존 0.
- **`.github/workflows/ci.yml`** — ubuntu/windows/macos × Python 3.10/3.13 매트릭스,
  pip install 없이(stdlib-only 증명) 테스트 + CLI smoke + self-audit dogfooding.
- **README / README.en** — Windows(`py` 런처) + PowerShell 설치 대안 병기.

### 정직한 한계 (미해결 — 정밀도 트레이드오프)

다음은 Codex 리뷰가 지적한 정밀도 개선 항목이다. 현재도 동작하나 휴리스틱 정교화가
필요하며, 룰 동작을 크게 바꿔 회귀 위험이 있어 본 사이클에서는 보류하고 투명하게 기록한다:

- **M1 (R2 code-split 근접성)** — 결정적 키워드와 code-phase 선언이 동일 section 인지
  미확인(본문 전체 1회 매칭이면 안전 처리). false negative 가능 → heading 범위 근접성 확인 필요.
- **M3 (R4/R9 bloat 면제)** — phase/tree 존재 여부만 검사(비율 아님). actionable 라인 비율 ·
  코드블록/절차 비율 · changelog 섹션 비율 기반 임계로 정교화 필요.
- **M4 (R3 harness 파싱)** — section 고정 3000자 truncation + `**팀 구성**` 단일 heading
  패턴. 팀 구성이 목록형이거나 3000자 뒤에 있으면 5+ 팀 자체를 미감지.
- **M2 (model_selector lookahead)** — `번역(?!.*문학)` 형태의 negative lookahead 가 앞쪽
  high-stake 단어를 못 봄. feature-set 기반 판정으로 전환 시 해소.

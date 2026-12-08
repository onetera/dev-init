# {{project_name}}

{{project_summary}} 스택: {{stack}}. 대상: {{platforms}}.

## 규칙

- 빌드·테스트 통과 전에 작업 완료를 선언하지 않는다. 빌드 `{{build_command}}`, 테스트 `{{test_command}}`.
- 테스트·임시 산출물은 저장소 루트 `tmp/` 아래에만 만든다(git 미추적).
- **완료는 셋으로 나눠 보고한다** — 코드 검증 / 사용자 시나리오 / 참조 대조. 안 한 것은 미검증으로 적고 완료에 합치지 않는다.
- 마일스톤 커밋 시점에 그 마일스톤에서 막히거나 되돌린 것을 `docs/issue_logs.md` 에 건마다 한두 줄로 적는다. 잘 된 것은 적지 않는다.
- 문서는 파일당 200 줄 이내로 유지하고, 넘으면 하위 폴더로 나누고 부모에서 링크한다.

## 에이전트와 토큰

- 편성: 설계 `designer` → 구현 `implementer` → 리뷰 `reviewer`. 팀리드(메인 세션)는 브리핑·병합·커밋만 한다.
- 토큰 절약 규칙은 `.claude/rules/token-efficiency.md` 를 따른다. 핵심: 작업 단위마다 새 에이전트, 컨텍스트 250 K 넘으면 인계 후 교체, 폴링은 4 분 이하, 리뷰는 폴링으로 기다리지 않는다, 브리핑은 경로로, 보고는 20 줄 이내.
- 에이전트 교체 판정: `python3 .claude/tools/token_report.py live`. 기간 측정: `python3 .claude/tools/token_report.py report --days 7`.
- 개발 속도 개선은 `docs/speed_tuning_log.md` 의 방식 키 규칙(같은 키 5 회 상한, 되돌림도 1 회)을 따른다. 매일 자동 점검이 여기에 기록한다.

## 인덱스

| 작업 | 참조 |
|---|---|
| 빌드·테스트 명령 | build 스킬 |
| 에이전트 편성·인계·멈추는 조건 | [에이전트 운용](docs/CLAUDE/agent_ops.md) — 에이전트를 띄우거나 커밋할 때 연다 |
| 속도 개선 기록 | docs/speed_tuning_log.md |
| 구현 중 사건 기록 | docs/issue_logs.md |

## 멈추는 조건 (요약)

- 리뷰 왕복 3 회째가 여전히 차단이면 BLOCKED.
- 같은 결함이 두 번 반려되면 회차와 무관하게 즉시 BLOCKED.
- 에이전트를 같은 일로 세 번째 띄우게 되면 BLOCKED.

BLOCKED 는 실패가 아니라 사람 판단으로 넘기는 것이다. 커밋하지 말고 상태와 산출물 경로를 적고 사용자에게 보고한다.

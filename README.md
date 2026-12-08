# dev-init

새 개발 프로젝트를 토큰 절약 규칙, 설계·구현·리뷰 에이전트 편성, 매일 개발 속도 점검, 토큰 측정 도구와 함께 셋업하는 Claude Code 플러그인이다.

## 설치

```
/plugin marketplace add onetera/dev-init
/plugin install dev@dev-init
```

갱신: `/plugin marketplace update dev-init` 뒤 `/plugin update dev@dev-init`.

## 사용

새 프로젝트 폴더에서:

```
/dev:init app
/dev:init app --time 09:30
/dev:init app --no-timer
```

## 만들어지는 것

| 경로 | 내용 |
|---|---|
| `CLAUDE.md` | 60 줄 이내 골격. 자세한 규정은 `docs/CLAUDE/` 로 |
| `.claude/rules/token-efficiency.md` | 토큰 절약 규칙과 하지 않을 것(측정 근거 포함) |
| `.claude/agents/` | `designer`·`implementer`·`reviewer` |
| `.claude/tools/token_report.py` | `report --days N [--commit-pattern 정규식]` 속도(완료 커밋·간격)·토큰(커밋당 비용·구성) 측정, `live` 에이전트 교체 판정(250 K) |
| `.claude/speed/` | 매일 속도·토큰 점검 스크립트와 프롬프트(두 축 함께, 한 축을 10 % 넘게 나쁘게 하는 안은 적용 안 함) |
| `docs/speed_tuning_log.md` | 방식 키 규칙(같은 키 5 회 상한) 기록 |
| `docs/CLAUDE/agent_ops.md` | 편성·브리핑·인계·커밋·멈추는 조건 |
| `docs/issue_logs.md` | 막힘·되돌림 기록 |

종류(`app` 등)는 `plugins/dev/skills/init/templates/<종류>/` 폴더를 더하면 늘어난다.

## 타이머

Linux 는 systemd 사용자 타이머(`dev-speed-tune-<프로젝트>`), macOS 는 launchd 에이전트로 등록한다. 로그는 `~/.local/state/dev-init/<프로젝트>/`. 점검은 `claude -p` 로 돌아 사용량을 쓴다.

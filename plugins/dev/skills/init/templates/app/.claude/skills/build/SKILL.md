---
name: build
description: {{project_name}} 의 configure·빌드·테스트 명령과 산출물 위치. 빌드, 컴파일, 테스트 실행이 필요할 때 사용한다.
---

# 빌드·테스트

| 할 일 | 명령 |
|---|---|
| 처음 구성 | `{{configure_command}}` |
| 빌드 | `{{build_command}}` |
| 전체 테스트 | `{{test_command}}` |
| 테스트 하나 | `{{single_test_command}}` |

## 규칙

- 루프 중에는 대상 빌드·테스트 하나만 돈다. 전체 테스트는 보고 직전 한 번.
- 오래 걸리는 빌드는 백그라운드로 돌리고 끝 표시 파일(`tmp/<단위>/build.done`)을 4 분 이하 간격으로 확인한다.
- 산출물·로그는 `tmp/` 아래에만 둔다.
- 동시 빌드는 둘까지. 빌드·테스트 명령을 잠금으로 감싼다: `flock tmp/build_slot_$((RANDOM % 2)).lock <명령>` 또는 프로젝트의 슬롯 스크립트.

---
name: init
description: 새 개발 프로젝트를 토큰 절약 규칙·설계/구현/리뷰 에이전트·매일 속도 점검·토큰 측정 도구와 함께 셋업한다. 사용자가 /dev:init app 처럼 프로젝트 종류를 인자로 주거나 "개발 프로젝트 셋업", "dev init" 을 요청할 때 사용한다.
argument-hint: "[app] [--no-timer] [--time HH:MM]"
---

# 개발 프로젝트 셋업

인자: `$ARGUMENTS`. 첫 단어가 템플릿 종류다(없으면 `app`). 이 스킬의 기본 디렉터리를 `<skill>` 이라 부른다. 대상 프로젝트는 현재 작업 디렉터리다.

## 1. 종류 확인

- `<skill>/templates/` 아래 폴더 중 `common` 을 뺀 것이 종류다. 인자가 그중 하나가 아니면 목록을 보여 주고 멈춘다.

## 2. 현재 상태 보기

- 대상에 이미 있는 파일(`CLAUDE.md`, `.claude/agents/*`, `docs/speed_tuning_log.md` 등)을 목록으로 잡는다. 있는 파일은 덮어쓰지 않는다. 겹치는 파일이 있으면 사용자에게 파일별로 "건너뜀 / 덮어씀 / 내용 합침" 을 묻는다.

## 3. 값 채우기

템플릿 자리표시자: `{{project_name}}`, `{{project_summary}}`, `{{stack}}`, `{{platforms}}`, `{{configure_command}}`, `{{build_command}}`, `{{test_command}}`, `{{single_test_command}}`, `{{commit_pattern}}`(완료 단위로 셀 커밋 제목 정규식, 정하지 않으면 `.` 로 모든 커밋).

- 먼저 저장소에서 추론한다: `package.json`, `pyproject.toml`, `CMakeLists.txt`, `Cargo.toml`, `go.mod`, `Makefile`, README.
- 추론하지 못한 것만 한 번에 묻는다(AskUserQuestion, 질문 넷 이하). 빈 저장소면 스택·빌드·테스트·대상 플랫폼을 묻는다.

## 4. 복사

1. `<skill>/templates/common/` 을 대상에 복사한다(숨김 폴더 `.claude` 포함). 이어서 `<skill>/templates/<종류>/` 를 복사한다.
2. `<skill>/rules/token-efficiency.md` → `.claude/rules/token-efficiency.md`
3. `<skill>/tools/token_report.py` → `.claude/tools/token_report.py`
4. 복사한 파일의 자리표시자를 채운다. `.claude/speed/daily_speed_tune_prompt.md` 의 `{{today}}`·`{{state_dir}}` 만 실행 때 채워지므로 남긴다. 그 밖에 `{{` 가 남으면 안 된다: `grep -rn '{{' CLAUDE.md docs .claude --include=*.md | grep -v -e '{{today}}' -e '{{state_dir}}'` 가 비어야 한다.
5. `.gitignore` 에 `tmp/` 가 없으면 넣는다. git 저장소가 아니면 `git init` 할지 묻는다.

## 5. 매일 속도·토큰 점검 타이머

- `--no-timer` 가 없으면 `bash <skill>/scripts/install_speed_timer.sh <대상 절대 경로> <시각>` 을 실행한다. 시각은 `--time` 값, 없으면 `10:00`. Linux 는 systemd 사용자 타이머, macOS 는 launchd 로 등록하고, 그 밖의 OS 는 수동 실행 명령만 알린다.
- 같은 기계에서 여러 프로젝트를 돌리면 시각을 서로 다르게 잡도록 권한다.

## 6. 확인

- `python3 .claude/tools/token_report.py report --days 1` 이 오류 없이 돈다(세션 기록이 없으면 에이전트 0 개로 나오는 것이 정상이다).
- `git status --short` 로 새로 생긴 파일을 보여 준다.

## 7. 보고

사용자의 언어로 짧게 보고한다: 만든 파일 목록, 채운 값, 타이머 등록 결과, 건너뛴 파일, 사용자가 손볼 곳(빌드 스킬의 명령이 맞는지 등). 커밋은 사용자가 요청할 때만 한다.

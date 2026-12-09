# agent-workspace-hardening

한국어 · [English](README.en.md)

개인 Mac에서 코딩 에이전트(Claude Code, Codex)가 셸을 쓰며 일하도록 맡길 때, 에이전트가 닿을 수 있는 범위를 줄이는 설정과 그 시험 기록이다. 실제로 쓰는 macOS 관리 설정(managed settings)·PreToolUse hook·작업공간 규칙을 일반화했다. 단계마다 무엇을 시험했고 어디서 뚫렸으며 무엇으로 막았는지를 함께 남겼다.

설정만 모은 저장소가 아니다. **권한 규칙이 생각대로 동작하지 않은 곳**을 시험으로 찾은 기록([docs/FINDINGS.md](docs/FINDINGS.md))이 핵심이다. 예를 들면 다음과 같다.

- `git -C <경로> push --force` 한 형태로 git deny 규칙이 전부 우회됐다(F1).
- 패턴 가운데의 `:*`는 와일드카드가 아니어서 규칙이 아무것도 막지 못했다(F2).
- 세션 cwd가 자동으로 쓰기 허용되어, 읽기만 막은 폴더에 쓸 수 있었다(F5).
- `Read(…)` 거부가 샌드박스 읽기에도 적용되어 push가 깨졌다(F6).

## 무엇을 막으려 하는가

에이전트는 사람과 같은 사용자 계정으로 셸을 실행한다. 지시를 잘못 이해하거나, 읽은 파일·웹 페이지에 심긴 지시(prompt injection)를 따를 수 있다. 이 구성은 그때의 피해를 다음으로 제한하려 한다.

| 위험 | 통제 |
| --- | --- |
| 개인 자료·키 읽기, 다른 볼륨 훼손 | 샌드박스 파일시스템 deny(읽기·쓰기), 권한 규칙 Read·Edit deny, 홈 전체·`/`·`/Volumes` 검색 금지 |
| 외부로 자료 반출 | 샌드박스 네트워크 도메인 허용 목록(Bash 하위 프로세스) |
| 되돌릴 수 없는 git 작업(force push, 원격 삭제, `reset --hard`, `clean` …) | 권한 deny·ask(기본형 + `git -C` 형) → [git-guard hook](hooks/)(명령 전체 검사) → GitHub 브랜치 보호·토큰 범위 |
| 저장소에 심은 hook·MCP 서버가 다음 세션에서 샌드박스 밖으로 실행 | 관리 설정의 hook·MCP만 허용, 저장소 안 `.claude/`·`.mcp.json` 쓰기 거부 |
| 사람의 GitHub 인증 사용 | 에이전트 전용 gh·git 설정과 범위를 줄인 토큰([docs/GITHUB-AGENT-AUTH.md](docs/GITHUB-AGENT-AUTH.md)) |
| 에이전트가 자기 제한을 푸는 것 | 관리 설정(root 소유), 권한 우회 모드 끔, 샌드박스 탈출 불가, 셸 시작 파일·에이전트 설정 폴더 쓰기 거부 |

권한 규칙과 hook은 "보통 쓰는 형태"를 막는 장치다. 같은 사용자 권한으로 도는 프로그램을 완전히 가두지는 못한다. 그래서 되돌릴 수 없는 일의 마지막 방어는 GitHub 쪽 설정과 토큰 범위에 둔다.

## 구성

| 경로 | 내용 |
| --- | --- |
| [managed-settings/](managed-settings/) | 관리 설정 예시(JSON)와 항목별 설명, 설치본과 다른 점 |
| [hooks/](hooks/) | git-guard PreToolUse hook, 시험 스크립트(70건), 시험 결과 |
| [workspace/](workspace/) | 작업공간 구조(작업·모델·보관 볼륨, repos·labs·records)와 작업 루트 지침 템플릿 |
| [docs/FINDINGS.md](docs/FINDINGS.md) | 시험·운영 중 찾은 동작 F1~F21과 확인하지 못한 것 |
| [docs/HISTORY.md](docs/HISTORY.md) | 관리 설정 v5 → v9h → 설치본 v12.118에서 바꾼 것과 계기(샌드박스 밖 래퍼·사람 설치 한 줄 포함) |
| [docs/TEST-PLAN.md](docs/TEST-PLAN.md) | 설치 뒤 사람이 따라 하는 시험 23단계와 되돌리기 |
| [docs/GITHUB-AGENT-AUTH.md](docs/GITHUB-AGENT-AUTH.md) | 사람·에이전트 GitHub 인증 분리, 원격 없는 저장소 올리기 순서 |

## 쓰는 법

1. [managed-settings/README.md](managed-settings/README.md)를 읽고 예시의 경로를 자기 구성에 맞게 바꾼다. `/Users/YOU`는 반드시 바꾼다.
2. [docs/GITHUB-AGENT-AUTH.md](docs/GITHUB-AGENT-AUTH.md)대로 에이전트 전용 인증을 먼저 만든다.
3. [docs/TEST-PLAN.md](docs/TEST-PLAN.md)의 0~1단계로 hook과 관리 설정을 설치하고, 2단계 시험을 따라 한다. 시작 경고를 꼭 읽는다.
4. [workspace/](workspace/)의 템플릿을 작업 루트에 둔다.

## 시험 환경과 한계

- 설치본은 지금 v12.118이지만 예시 JSON은 v9h를 일반화한 것이다(래퍼 구조는 [HISTORY](docs/HISTORY.md)에 설명만 있다). F1~F12는 2026-11-01, F13~F21은 11-09~12-02 운영 중 관찰이다.
- 2026-11-01, macOS 26.2(Apple Silicon), Claude Code 2.1.309, gh 2.103.3, git 2.56.0(Homebrew). 관찰은 이 판들에서 성립한다. Claude Code의 권한·샌드박스 동작은 판에 따라 바뀔 수 있다.
- v9h의 세션 안 차단 시험 결과는 따로 기록하지 않았다. hook 로컬 시험(70/70)과, 이 저장소를 준비하던 세션에서 hook이 실제로 명령을 막은 관찰이 있다([FINDINGS](docs/FINDINGS.md) "확인하지 못한 것").
- Codex에는 Claude Code 관리 설정이 적용되지 않는다. 이 구성에서 Codex는 네트워크를 끈 샌드박스로 쓰고 push하지 않는다.

## 관련 저장소

- [cairn-harness](https://github.com/midopa-dept/cairn-harness): 에이전트가 장기간 코드를 바꾸는 프로젝트의 권한·작업 상태·검증·인수 계약. 이 저장소가 "에이전트가 닿을 수 있는 범위"라면 Cairn은 "에이전트가 일을 끝냈다고 말할 수 있는 조건"을 다룬다.
- [education-harness](https://github.com/midopa-dept/education-harness): 같은 방식으로 교육자료를 만들며 얻은 규칙.

## 라이선스

[MIT License](LICENSE).

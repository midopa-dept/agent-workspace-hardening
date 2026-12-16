[English](README.md) · 한국어

# agent-workspace-hardening

개인 Mac에서 코딩 에이전트(Claude Code, Codex)가 셸을 쓰며 일하도록 맡길 때, 에이전트가 닿을 수 있는 범위를 줄이는 설정과 그 시험 기록이다. 실제로 쓰는 macOS 관리 설정(managed settings)·PreToolUse hook·작업공간 규칙을 일반화했다. 단계마다 무엇을 시험했고 어디서 뚫렸으며 무엇으로 막았는지를 함께 남겼다.

설정만 모은 저장소가 아니다. **권한 규칙이 생각대로 동작하지 않은 곳**을 시험으로 찾은 기록([docs/FINDINGS.md](docs/FINDINGS.md))이 핵심이다. 예를 들면 다음과 같다.

- `git -C <경로> push --force` 한 형태로 git deny 규칙이 전부 우회됐다(F1).
- 패턴 가운데의 `:*`는 와일드카드가 아니어서 규칙이 아무것도 막지 못했다(F2).
- 세션 cwd가 자동으로 쓰기 허용되어, 읽기만 막은 폴더에 쓸 수 있었다(F5).
- `Read(…)` 거부가 샌드박스 읽기에도 적용되어 push가 깨졌다(F6).

**2판(2026-12)**: 같은 작업공간에서 다른 회사 모델(Gemini)을 쓰는 Antigravity CLI(`agy`)를 총괄·감사관으로 함께 돌린다. 그 CLI는 바깥 Seatbelt 프로필로 가둔다. 감사 파일은 격리 밖 중계만 올린다. 만든 쪽이 아닌 모델의 PASS가 있어야 일이 닫힌다. 구조는 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)에 있다. 예를 들어 다음을 실측했다.

- 그 CLI의 "Auto" 모드는 자기 `sandbox-exec`를 써서 바깥 프로필 안에서 모든 명령이 rc 71로 실패했다(F22).
- 그 CLI는 로그인 토큰을 키체인에서 읽어, 격리로 키체인을 닫을 수 없다(F23).
- 격리 밖 중계는 심볼릭 링크 한 번에 반출 길이 될 수 있다(F25).

**3판(2026-12-11)**: 에이전트 관리자의 채팅 봇을 읽기 전용으로 잠그고, 격리한 감사관의 쓰기를 작업 루트 전체로 넓히면서 안에서 다시 막는 법을 다룬다. 봇 폴더의 프로젝트 설정이 관리 층과 합쳐져 걸리는 것(F32), 경로 규칙이 조상 폴더 옮기기·하드링크로 비껴갈 수 있는 것(F36 — 정적 추론이고, 막는 규칙은 문법 검사와 칸별 출력이 없는 합성 설치 시험으로만 확인), 가운데 와일드카드 규칙(`git * push *`)이 실제로 걸린 것(F38), 시험이 만들기는 되고 지우기는 안 되는 샌드박스에 빈 `.env`를 남긴 일(F37)을 적었다. 다른 모델의 자문과 독립 선별이 라운드마다 놓친 구멍을 찾은 과정도 있다(F41). 이름 바꾸기·옮기기로 봇 잠금을 비껴가는지는 설치 뒤 봇 하나에서 쟀고 막혔다. 나머지 두 봇은 재지 못했다(F39).

**4판(2026-12-12)**: Claude Code 세션 샌드박스 안에는 Metal GPU가 없다(F43). 그래서 샌드박스를 넓히지 않고, 샌드박스 밖 래퍼가 GPU 학습 작업 **하나**를 전용 `deny default` Seatbelt로 다시 가둔다. 이 판은 그 과정을 다룬다. 래퍼가 세션 대신 경로를 걷고 프로세스를 띄우는 일이 새 구멍이 된 자리를 적었다(F44). 점검이 미리 지어진 커널로 통과했는데 실제 학습은 JIT에서 막힌 일도 있다(F45). 오류 경로대로 공유 캐시 쓰기를 열었다가 거두기도 했다. 이번 장애의 원인은 Apple의 Metal 컴파일러 서비스(XPC)에 내주는 샌드박스 확장 토큰 하나였다(F46 — 이 시험 환경의 거부 기록과 설치 뒤 JIT 실측으로 판단). 같은 사용자 부모 프로세스의 인자·환경(`kern.procargs2`)이 세션 샌드박스 안에서도 읽힌다는 것은 새로 찾았다(F47 — 크기만 보고 내용은 보지 않음). 설치 문이 두 번 멈추고 진단 도구가 거부를 놓친 일(F48)도 적었다.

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
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | 2판: 사람·Claude 메인들·다른 모델 총괄/감사관의 층별 구조, 누가 무엇을 쓰나, 원칙. 3판: 채팅 봇 읽기 전용 배치, 쓰기 경계를 넓힐 때 허용 뒤에 다시 막기. 4판: 세션에 없는 GPU를 작업 하나에만 여는 래퍼와 전용 Seatbelt |
| [seatbelt/](seatbelt/) | 다른 에이전트 CLI를 가두는 Seatbelt 프로필 생성기(관리 설정 denyRead에서), 예시 프로필, 자체 시험(미끼), 실행기 예시 |
| [broker/](broker/) | 격리된 에이전트 대신 알림·감사 파일 push만 하는 바깥 중계 |
| [audit/](audit/) | 교차 모델 감사 장부(REQUIRED·HOLD·PASS, 꼬리말 있는 커밋의 PASS만 셈) |
| [tests/](tests/) | 생성기·중계·장부 단위 시험(표준 라이브러리) |
| [docs/FINDINGS.md](docs/FINDINGS.md) | 시험·운영 중 찾은 동작 F1~F48과 확인하지 못한 것 |
| [docs/HISTORY.md](docs/HISTORY.md) | 관리 설정 v5 → v9h → 설치본 v12.137에서 바꾼 것과 계기(샌드박스 밖 래퍼·사람 설치 한 줄 포함) |
| [docs/TEST-PLAN.md](docs/TEST-PLAN.md) | 설치 뒤 사람이 따라 하는 시험 23단계와 되돌리기 |
| [docs/GITHUB-AGENT-AUTH.md](docs/GITHUB-AGENT-AUTH.md) | 사람·에이전트 GitHub 인증 분리, 원격 없는 저장소 올리기 순서 |

## 쓰는 법

1. [managed-settings/README.md](managed-settings/README.md)를 읽고 예시의 경로를 자기 구성에 맞게 바꾼다. `/Users/YOU`는 반드시 바꾼다.
2. [docs/GITHUB-AGENT-AUTH.md](docs/GITHUB-AGENT-AUTH.md)대로 에이전트 전용 인증을 먼저 만든다.
3. [docs/TEST-PLAN.md](docs/TEST-PLAN.md)의 0~1단계로 hook과 관리 설정을 설치하고, 2단계 시험을 따라 한다. 시작 경고를 꼭 읽는다.
4. [workspace/](workspace/)의 템플릿을 작업 루트에 둔다.

## 시험 환경과 한계

- 설치본은 지금 v12.137이지만 예시 JSON은 v9h를 일반화한 것이다(래퍼 구조는 [HISTORY](docs/HISTORY.md)에 설명만 있다). F1~F12는 2026-11-01, F13~F21은 11-09~12-02 운영 중 관찰, F22~F29는 2026-12-10(macOS 26.2, Claude Code 2.1.33x, Antigravity CLI(agy) 1.5.28), F30~F42는 12-10~12-11(Claude Code 2.1.332, Codex 0.175.0)이다. F39·F40의 설치 뒤 칸은 12-11 13:54에 쟀다(재지 못한 봇은 각 항목에). F43~F48은 2026-12-12(macOS 26.2, Apple Silicon, Claude Code 2.1.332, MLX 0.32.4)의 기록이다. 설치 전 검토, 설치 중 시험(멈춘 두 번 포함), v12.136·v12.137 설치 뒤 실측을 함께 적었고, 각 항목에 시점을 나눠 두었다. GPU 래퍼의 코드는 옮기지 않았고 설명과 규칙 조각만 있다.
- seatbelt·broker·audit는 운영 중인 도구를 일반화해 다시 짠 것이다(경로·이름은 자리표시). 단위 시험은 `python3 -I -m unittest discover -s tests`(Python 3.11 이상)로 돌린다. Seatbelt 실측(`seatbelt/selftest.py`)은 macOS에서 사람이 돌린다.
- 2026-11-01, macOS 26.2(Apple Silicon), Claude Code 2.1.309, gh 2.103.3, git 2.56.0(Homebrew). 관찰은 이 판들에서 성립한다. Claude Code의 권한·샌드박스 동작은 판에 따라 바뀔 수 있다.
- v9h의 세션 안 차단 시험 결과는 따로 기록하지 않았다. hook 로컬 시험(70/70)과, 이 저장소를 준비하던 세션에서 hook이 실제로 명령을 막은 관찰이 있다([FINDINGS](docs/FINDINGS.md) "확인하지 못한 것").
- Codex에는 Claude Code 관리 설정이 적용되지 않는다. 이 구성에서 Codex는 네트워크를 끈 샌드박스로 쓰고 push하지 않는다.

## 관련 저장소

- [cairn-harness](https://github.com/midopa-dept/cairn-harness): 에이전트가 장기간 코드를 바꾸는 프로젝트의 권한·작업 상태·검증·인수 계약. 이 저장소가 "에이전트가 닿을 수 있는 범위"라면 Cairn은 "에이전트가 일을 끝냈다고 말할 수 있는 조건"을 다룬다.
- [education-harness](https://github.com/midopa-dept/education-harness): 같은 방식으로 교육자료를 만들며 얻은 규칙.

## 관련 기록

- [블로그: AI 에이전트에게 터미널을 쥐여 주며 만든 최소 권한 울타리](https://midopa-dept.github.io/posts/agent-workspace-hardening/): 이 저장소의 4겹 방어와 권한 규칙이 뚫린 자리를 실측대로 풀어 쓴 해설.
- [블로그: AI가 "다 고쳤습니다" 할 때 뒤에서 치는 사기 3가지, 그리고 PreToolUse 훅으로 채점표 잠그기](https://midopa-dept.github.io/posts/ai-coding-pretooluse-hook/)([영상](https://youtu.be/lvXCOVH92Dk)): 이 저장소가 쓰는 PreToolUse hook의 배경 해설.

## 라이선스

[MIT License](LICENSE).

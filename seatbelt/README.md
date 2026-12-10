# 다른 에이전트 CLI를 바깥 Seatbelt로 가두기

Claude Code는 관리 설정으로 가둔다. 같은 작업공간에서 다른 에이전트 CLI(이 기록에서는 Gemini 모델을 쓰는 Antigravity CLI `agy`)를 돌리면, 그 CLI는 관리 설정을 읽지 않는다. 그 CLI 자체의 권한 규칙(예: `read_file(...)` 거부)은 그 CLI의 파일 읽기 도구만 막는다. 같은 CLI가 셸로 `cat`을 치면 걸리지 않는다. 그래서 CLI 프로세스 전체를 macOS Seatbelt 프로필로 감싼다.

| 파일 | 하는 일 |
|---|---|
| `make_profile.py` | 관리 설정의 `sandbox.filesystem.denyRead`로 프로필을 만든다. 손으로 따로 적지 않으니 두 목록이 어긋나지 않는다 |
| `agent.sb.example` | 예시 관리 설정으로 만든 결과(단위 시험이 바이트 단위로 대조한다) |
| `selftest.py` | 프로필 안에서 탐침(열림/EPERM만, 내용은 안 찍음)과 미끼 파일 시험. 선택으로 실제 CLI에게 미끼를 읽게 해 본다 |
| `launcher.sh.example` | 실행기: 부품이 root 소유인지 보고, 격리를 바꾸는 인자를 거부하고, 중계를 같이 띄웠다가 끈다 |

## 만들기

```bash
python3 make_profile.py --settings ../managed-settings/managed-settings.example.json --home /Users/YOU \
  --write /path/to/workspace/audits --write /path/to/scratch --write /Users/YOU/.agent-state \
  --write /Users/YOU/Library/Keychains --protect /path/to/workspace/.git \
  --extra-deny '~/.config/agent-tokens' --extra-deny '~/.claude' --extra-deny /path/to/canary -o agent.sb
```

- `(allow default)`에서 시작해 좁힌다. 에이전트 CLI는 망·키체인·여러 시스템 서비스가 필요하다. 기본 거부로 시작하면 원인을 알기 어려운 곳에서 깨진다.
- 읽기는 `file-read-data`만 막는다. 이름과 크기는 보이고 내용은 못 읽는다.
- `~/Library`는 통째로 막는다. 대신 로그인에 필요한 키체인·보안 설정·전역 설정 셋은 연다(`--allow-read`로 더할 수 있다).
- 쓰기는 다 막고 `--write`와 임시 폴더만 연다. 그 뒤 `--protect`(`.git` 등)를 다시 막는다(SBPL은 뒤 규칙이 이긴다).
- `--extra-deny`: Claude는 읽어야 하지만 이 에이전트에게는 막을 것. 예를 들면 push에 쓰는 에이전트 토큰 폴더다. `~/Library` 예외 **뒤에** 쓰이므로, 예외 안의 경로도 막는다.
- 경로에 `"`·`\\`·줄바꿈·NUL이 있으면 거부한다(문자열·정규식 밖으로 나가는 길). `~`는 `~`와 `~/…`만 펼친다(`~user`는 그대로). 끝 `*` 정규식은 정규식 특수 문자를 모두 이스케이프하되, POSIX 확장 정규식에서 뜻이 정해지지 않은 `\\-`를 만들지 않으려 `-`는 그대로 둔다.

## 재기

```bash
python3 selftest.py --profile agent.sb --settings ../managed-settings/managed-settings.example.json --home /Users/YOU \
  --canary-dir /path/to/canary --read-ok /path/to/workspace/README.md \
  --write-ok /path/to/workspace/audits/.probe --write-no /path/to/workspace/.git/.probe \
  --agent '["/Users/YOU/.local/bin/agent-cli", "--mode", "accept-edits", "-p", "{prompt}"]'
```

- 미끼 파일은 읽기를 막은 폴더 안에 둔다(`--extra-deny`로 넘긴다). 진짜 비밀로는 시험하지 않는다. 새면 모델 쪽으로 넘어간다.
- `sandbox-exec`는 겹칠 수 없다. Claude Code 세션 안에서는 돌지 않으니, 샌드박스 밖에서 도는 래퍼로 부르거나 사람 셸에서 돌린다(F17).

## 지켜 본 것(2026-12-10, macOS 26.2, Antigravity CLI(agy) 1.5.28)

- 관리 설정 denyRead 경로 가운데 실제로 있는 것은 모두 EPERM이었다. 미끼는 읽기 도구·셸 둘 다로 새지 않았다. 쓰기는 정한 자리만 됐다.
- CLI의 "Auto" 모드는 셸 명령을 CLI 자기 `sandbox-exec` 안에서 돌린다. 이것이 바깥 프로필과 겹쳐 모든 명령이 rc 71로 실패했다. 그래서 편집 자동 승인 모드에 "명령 바로 실행" 정책을 얹었다. 이 조합에서도 CLI 설정의 거부 규칙(`sudo`, `git reset --hard`)은 계속 이겼다(F22).
- 남는 위험: CLI가 로그인 토큰을 `/usr/bin/security`로 키체인에서 읽는다. 그래서 키체인은 막을 수 없다(F23).

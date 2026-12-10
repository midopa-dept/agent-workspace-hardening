# 관리 설정 예시

[managed-settings.example.json](managed-settings.example.json)은 macOS Claude Code 관리 설정(`/Library/Application Support/ClaudeCode/managed-settings.json`)의 예시다. 관리 설정은 사용자·프로젝트 설정보다 우선하고, 에이전트는 바꿀 수 없다(root 소유, sudo로 설치). 시험 절차는 [docs/TEST-PLAN.md](../docs/TEST-PLAN.md)에 있다.

## 전제한 작업공간

| 경로 | 역할 | 에이전트 |
| --- | --- | --- |
| `/Volumes/Dev/projects` | 작업 루트(저장소·실험·기록) | 읽기·쓰기 |
| `/Volumes/Dev/cache` | 공용 캐시, 자동 기억 | 읽기·쓰기 |
| `/Volumes/Models` | 모델·반입 번들 | 읽기만. 쓸 때는 사람이 승인한 세션에서만 `--add-dir` |
| `/Volumes/Archive` | 보관 | 읽기·쓰기 모두 거부 |
| 홈의 Desktop·Documents·Downloads·Library·Music·Pictures·Movies, `~/.ssh`, `~/.gnupg` | 개인 자료·키 | 읽기·쓰기 모두 거부 |

경로는 자기 구성에 맞게 바꾼다. `env`의 `/Users/YOU`는 자리표시이니 실제 홈 경로로 바꿔야 한다(관리 설정의 `env`는 `~`를 풀지 않는다).

## 무엇을 하는가

| 영역 | 설정 | 뜻 |
| --- | --- | --- |
| 권한 모드 | `disableBypassPermissionsMode`, `allowManagedPermissionRulesOnly` | 권한 우회 모드를 끄고, 사용자·프로젝트가 권한 규칙을 더하지 못하게 한다 |
| 권한 deny | `Bash(git … --force*)` 등 97개 | 되돌릴 수 없는 git·gh 명령, 전체 파일시스템 검색, `sudo`, 세션 이동(`Cd`), 보호 폴더 Read·Edit. git 규칙은 기본형과 `git -C *` 형을 함께 둔다 |
| 권한 allow | 일상 git·`gh pr/issue/repo view/api` 19개 | 묻지 않고 실행. `gh api`는 쓰기 플래그를 deny로 따로 막는다 |
| 권한 ask | `git stash drop`, `git checkout -- *`, `gh pr merge` 등 26개 | 실행 전에 사람에게 묻는다 |
| 샌드박스 | `enabled`, `failIfUnavailable`, `allowUnsandboxedCommands: false`, `autoAllowBashIfSandboxed: false` | 모든 Bash를 샌드박스에서 실행한다. 샌드박스를 못 쓰면 시작하지 않고, 에이전트가 샌드박스 밖 실행을 요청할 수 없다. 샌드박스 안이라는 이유만으로 자동 허용하지 않는다 |
| 파일시스템 | `allowManagedReadPathsOnly`, `denyRead`, `denyWrite`, `allowWrite` | denyRead 경로는 모두 denyWrite에도 넣는다(세션 cwd가 자동으로 쓰기 허용되기 때문 — [F5](../docs/FINDINGS.md)). 셸 시작 파일(`~/.zshrc` 등), 터미널 설정(`~/.config/iterm2`), 에이전트 인증·git 설정 폴더도 쓰기 거부. 다음에 사람이 셸을 열 때 실행되는 경로를 에이전트가 바꾸지 못하게 한다 |
| 네트워크 | `allowManagedDomainsOnly`, `allowedDomains` 10개 | PyPI, Hugging Face(`*.hf.co` 포함), GitHub만. Bash 하위 프로세스에만 걸리고 WebSearch·WebFetch 도구에는 걸리지 않는다([F8](../docs/FINDINGS.md)) |
| gh | `excludedCommands: ["gh *"]` | 샌드박스 안 gh의 TLS 오류 때문에 밖에서 실행한다. 권한 규칙은 그대로 적용된다([F7](../docs/FINDINGS.md)) |
| 인증 분리 | `env.GH_CONFIG_DIR`, `env.GIT_CONFIG_GLOBAL` | 에이전트 세션만 전용 gh·git 설정을 쓴다([GITHUB-AGENT-AUTH.md](../docs/GITHUB-AGENT-AUTH.md)) |
| 확장 지점 | `allowManagedHooksOnly`, `allowManagedMcpServersOnly`, 빈 `allowedMcpServers`, `enableAllProjectMcpServers: false` | 저장소 안의 hook·MCP 서버는 실행되지 않는다([F10](../docs/FINDINGS.md)). 둘 다 샌드박스 밖에서 실행되기 때문이다 |
| hook | PreToolUse(Bash) [git-guard](../hooks/), `onFailure: "block"` | 권한 규칙이 못 막는 형태의 위험 git 명령을 막는다 |
| 기억 | `autoMemoryDirectory` | 모든 세션의 자동 기억을 한 폴더에 둔다. `~/.claude`가 쓰기 거부라 기본 위치에는 쓸 수 없다 |

## 실제 설치본과 다른 점

이 예시는 첫 공개판 설치본(v9h)에서 다음만 바꾼 것이다. 설치본은 이후 v12.129까지 올랐고(12-10 정리: 사용자 규칙 인정, 망 목록 밖은 승인, 사용자 hook·MCP 허용 — [HISTORY](../docs/HISTORY.md) v12.125–v12.126), `/opt/claude-tools/bin/` 래퍼용 `allow`·`ask`·`excludedCommands` 줄, 평가 보류 폴더 deny, 유닉스 소켓 허용, 늘어난 망 허용 목록은 예시에 없다([HISTORY](../docs/HISTORY.md)).

- 개인 SMB 공유 볼륨 두 개의 Read·Edit·find deny와 denyRead·denyWrite 줄을 뺐다. 공유 볼륨이 있다면 `/Volumes/Archive`와 같은 방식(Read·Edit deny, `find` deny, denyRead, denyWrite)으로 더한다.
- iTerm2 상태 표시 hook(모든 이벤트)을 뺐다. git-guard hook만 남겼다.
- `env`의 홈 경로를 `/Users/YOU`로 바꿨다.

## 설치와 확인

```bash
jq -e . managed-settings/managed-settings.example.json > /dev/null && echo json-ok
```
```bash
sudo install -m 0644 -o root -g wheel managed-settings/managed-settings.example.json "/Library/Application Support/ClaudeCode/managed-settings.json"
```

denyRead에만 있고 denyWrite에 없는 경로를 찾는다. 나온 경로의 상위 폴더가 denyWrite에 있으면 괜찮다.

```bash
jq -r '.sandbox.filesystem as $f | $f.denyRead[] | select(. as $p | ($f.denyWrite | index($p)) == null)' "/Library/Application Support/ClaudeCode/managed-settings.json"
```

새 세션의 시작 경고를 읽는다. "reads its `*` literally"가 나온 규칙은 아무것도 막지 못한다([F2](../docs/FINDINGS.md)). "Deny rule `Cd` matches no tool"은 거짓 경보다.

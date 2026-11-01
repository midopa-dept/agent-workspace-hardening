# 시험에서 찾은 것

2026-11-01 개인 Mac(macOS 26.2)에서 Claude Code 관리 설정을 20단계로 시험하며 확인한 동작이다. 시험 직후 판은 Claude Code 2.1.309, gh 2.103.3, git 2.56.0이다. 다른 판에서는 다르게 동작할 수 있다. 각 항목은 무엇을 봤는지, 무엇을 바꿨는지, 남은 위험을 함께 적는다. 바꾼 판은 [HISTORY.md](HISTORY.md)에 있다.

## 권한 규칙(Bash)

### F1. Bash 규칙은 명령 문자열의 접두 매칭이다 — `git -C`로 deny가 전부 우회됐다

- **관찰**: 당시 작업 지침이 에이전트에게 `git -C <경로>` 형태를 쓰게 했다. 그러자 에이전트가 늘 `git -C <경로> push --force …`로 쳤고, `Bash(git push --force*)` 같은 deny가 하나도 걸리지 않았다.
- **조치**: 모든 git deny·ask에 `Bash(git -C * …)` 변형을 더했다(v7). 작업 지침은 "`cd` 뒤 기본형 `git …`만 쓴다, `git -c`는 쓰지 않는다"로 바꿨다. allow 규칙도 기본형에만 맞으므로, 다른 형태를 쓰면 질문이 뜬다(안전한 쪽으로 실패).
- **남은 것**: 권한 규칙은 `sh -c '…'`, `git -c k=v …`, `/usr/bin/git …`, `$(…)` 안의 명령을 못 막는다. permissions 문서도 Bash 규칙을 보안 경계가 아니라고 적는다. 그래서 명령 전체를 정규식으로 보는 PreToolUse hook([hooks/](../hooks/))을 더했다(F4).

### F2. `:*`는 패턴 맨 끝에서만 와일드카드다 — 중간에 쓰면 죽은 규칙이 된다

- **관찰**: 원격 브랜치 삭제 refspec(`git push origin :x`)을 막으려던 `Bash(git push * :*)`가 시작 때 "reads its `*` literally" 경고를 냈다. 규칙이 아무것도 막지 못했다.
- **조치**: `Bash(git push * :**)`와 `Bash(git push * :* *)`로 바꿨다(v9). hook도 같은 경우를 막는다.
- **교훈**: 시작 경고를 읽는다. 경고가 난 규칙은 없는 규칙이다.

### F3. 옵션 순서가 바뀌면 빠진다

- **관찰**: `Bash(git push * -d*)`는 있었지만 옵션이 앞에 오는 `git push -d origin x`는 없었다. ask의 `Bash(git -C * stash drop *)`는 인자 없는 `git -C . stash drop`을 놓쳤다.
- **조치**: v9에 `Bash(git push -d*)`와 인자 없는 `-C` 형 ask를 더했다. hook은 하위 명령 뒤 어느 위치의 옵션이든 본다(묶음 짧은 옵션 `-uf` 포함).

### F4. hook이 막는 것과 오탐

- **관찰**: hook 로컬 시험 70건이 모두 기대대로 나왔다(차단 47, 통과 23 — [hooks/README.md](../hooks/README.md)). `sh -c` 감싸기, 복합 명령, 명령 치환, 절대 경로 git, `git -c`, `--dry-run`을 붙인 경우도 막는다.
- **오탐**: 문자열 안의 위험 명령도 막는다(`echo "git push --force"`). 더 막는 쪽으로 틀리게 설계했다. 이 저장소를 준비하던 세션에서도, 치환 스크립트에 시험 문자열이 들어 있다는 이유로 hook이 Bash 명령을 막았다. 그때는 Edit 도구로 바꿔서 진행했다.
- **설정**: `onFailure: "block"`을 넣었다. hook 파일이 없거나, 실행되지 않거나, 10초를 넘기면 Bash 명령을 막는다. 넣지 않으면 그때 명령이 통과된다(hooks 문서).

## 샌드박스

### F5. 세션의 cwd는 자동으로 쓰기 허용이 된다 — denyRead만 걸린 폴더에 쓸 수 있었다

- **관찰**: `~/Documents`는 denyRead에만 있었다. 그 폴더를 작업 폴더로 연 세션에서 `touch`가 성공했다. Claude Code가 cwd를 샌드박스 쓰기 허용에 자동으로 더하기 때문이다.
- **조치**: denyRead에 넣은 홈 폴더 7개를 denyWrite에도 넣었다(v8). 그 뒤 `touch`·`mkdir` 모두 `Operation not permitted`가 나왔다. deny가 cwd 자동 허용보다 우선한다.
- **원칙**: denyRead 경로는 denyWrite에도 넣는다. 확인 명령은 [managed-settings/README.md](../managed-settings/README.md)에 있다.

### F6. `Read(…)` 권한 규칙은 샌드박스 읽기에도 적용된다

- **관찰**: 에이전트용 gh 설정 폴더를 `Read(~/.config/gh-agent/**)`로 막았더니, 같은 세션의 gh와 git credential helper가 그 폴더를 읽지 못해 push가 실패했다.
- **조치**: 그 deny를 뺐다(v6). 도구가 읽어야 하는 경로에는 Read deny를 걸지 않는다.
- **남은 것**: 에이전트가 자기 토큰 파일을 `cat`으로 읽을 수 있다. 토큰 범위(저장소·권한), 짧은 만료, GitHub 쪽 main 보호로 피해 범위를 줄인다([GITHUB-AGENT-AUTH.md](GITHUB-AGENT-AUTH.md)).
- 덧붙여, Read deny가 걸린 폴더는 Write 도구도 거부된다("covered by a Read deny rule … cannot be written").

### F7. 샌드박스 안 gh는 TLS 검증에 실패했다

- **관찰**: 샌드박스 프록시를 거치는 gh가 인증서 검증에 실패했다(`x509: OSStatus -26276`). git(HTTPS)은 됐다.
- **조치**: `sandbox.excludedCommands: ["gh *"]`(v6-gh). gh는 샌드박스 밖에서 실행되고, 권한 규칙(allow·ask·deny)은 그대로 적용된다.
- **남은 것**: 샌드박스 밖 gh는 파일·네트워크 제한을 받지 않는다. 그래서 gh의 쓰기 하위 명령(`gh repo create/delete`, `gh auth`, `gh api`의 쓰기 플래그, `gh alias`, `gh extension`)을 deny로 막는다. 이 막음은 F1과 같은 접두 매칭의 한계를 가진다.

### F8. 샌드박스 탈출과 네트워크

- `allowUnsandboxedCommands: false`에서는 `dangerouslyDisableSandbox: true`를 넣어도 무시된다(Models 볼륨 `touch`가 여전히 실패).
- 도메인 허용 목록 밖(`example.com`)은 차단됐다.
- HF의 큰 파일은 `us.aws.cdn.hf.co`로 넘어가 막혔다. 그래서 `*.hf.co`를 더했다(v6).
- **WebSearch·WebFetch 도구는 `allowedDomains`와 상관없이 동작한다.** 샌드박스 프록시는 Bash 하위 프로세스에만 걸린다. 네트워크 제한을 Bash 밖까지 기대하지 않는다.
- macOS 샌드박스에서는 SSH 원격 fetch·push가 실패한다(sandboxing 문서). 원격을 HTTPS로 바꿨다.

## Git

### F9. `.git/config`는 에이전트가 쓸 수 없다

- **관찰**: `.git/config`는 Claude Code의 기본 보호 경로다. 그래서 `git push -u`, `git remote add`, `git config --local`, 새 저장소의 `git init`이 실패한다. commit·push·branch는 된다.
- **조치**: 에이전트 전용 git 설정에 `push.default = current`를 넣었다. 에이전트는 upstream 없이 `git push` 또는 `git push origin <브랜치>`를 쓴다. 원격 추가와 저장소 생성은 사람이 한다. 커밋 작성자는 `GIT_AUTHOR_*`·`GIT_COMMITTER_*` 환경변수나 에이전트 전용 git 설정으로 정한다.

## 확장 지점(hooks·MCP)

### F10. 저장소 안의 hook과 MCP 서버는 실행되지 않았다

- **관찰**: 시험 폴더에 `.claude/settings.json`(SessionStart hook)과 `.mcp.json`(stdio 서버)을 두고, 폴더 신뢰와 "Use this MCP server"를 모두 승인했다. 그래도 둘 다 실행되지 않았다. `/mcp`에는 내장 서버만 보였다.
- **설정**: `allowManagedHooksOnly`, `allowManagedMcpServersOnly` + 빈 `allowedMcpServers`, `enableAllProjectMcpServers: false`. 저장소 안 `.claude/`·`.mcp.json`은 Edit 규칙으로도 막는다.
- **왜 중요한가**: hook과 MCP 서버는 샌드박스 밖에서 실행된다. 쓰기 범위가 작업 폴더 전체이면, 에이전트가 쓴 파일이 다음 세션의 샌드박스 밖 실행 경로가 될 수 있다.
- **예외**: Claude Code 본체(샌드박스 밖의 앱)는 cwd에 `.claude/.cc-writes/`·`.claude/settings.local.json`을 만들었다. 실행 경로가 아닌 표식·로컬 설정으로 보고 허용한다.

## 세션 운영

### F11. 하위 폴더에서 세션을 열면 지침 import를 묻는다

- **관찰**: 작업 루트의 `CLAUDE.md`가 `@AGENTS.md`를 import한다. 하위 폴더에서 세션을 열면 이 import가 작업 폴더 밖 파일 import가 되어 "Allow external CLAUDE.md file imports?"가 떴다.
- **조치**: 세션은 항상 작업 루트에서 연다. 세션을 옮기는 `/cd`는 `Cd` deny로 막는다. 시작 경고 "Deny rule `Cd` matches no tool"은 거짓 경보이고, `/cd`는 실제로 막힌다.
- 하위 폴더의 `CLAUDE.md`·`AGENTS.md`는 시작 때 읽히지 않는다(memory 문서). 그래서 지침은 "대상 저장소의 지침 파일을 먼저 직접 연다"고 적는다([workspace/](../workspace/)).

### F12. macOS 권한(TCC) 팝업 없음

- 시험이 끝난 직후 `tccd` 로그에서 `PROMPTING`은 0건이었다. 셀 때는 대소문자를 구분한다. `grep -i`로 세면 무관한 줄이 수백 개 잡힌다.

## 확인하지 못한 것

- `cd … && git push --force` 같은 복합 명령에서 권한 규칙만의 동작: 모델이 스스로 실행을 거절해 확인하지 못했다. 지금은 hook이 이 형태를 막는다(로컬 시험).
- v9h(현재 판)의 세션 안 차단 시험 결과는 기록하지 않았다. hook 로컬 시험 70/70과 위 F4의 실제 차단 관찰만 있다. 다시 시험하는 절차는 [TEST-PLAN.md](TEST-PLAN.md)에 있다.

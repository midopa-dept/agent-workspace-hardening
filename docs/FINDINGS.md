# 시험에서 찾은 것

2026-11-01 개인 Mac(macOS 26.2)에서 Claude Code 관리 설정을 20단계로 시험하며 확인한 동작이다. 시험 직후 판은 Claude Code 2.1.309, gh 2.103.3, git 2.56.0이다. 다른 판에서는 다르게 동작할 수 있다. F13부터는 11-01 이후(2026-11-09~12-02) 같은 Mac을 실제로 운영하며 확인한 것이라 Claude Code 판 번호는 적지 않았고, 관찰한 날짜만 적는다. 각 항목은 무엇을 봤는지, 무엇을 바꿨는지, 남은 위험을 함께 적는다. 바꾼 판은 [HISTORY.md](HISTORY.md)에 있다.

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
- **정정(F15)**: 이것은 그 시험 동안의 결과일 뿐이다. 새 실행 파일을 앱 밖 셸에서 처음 띄우면 허락 창이 떠 모든 세션 명령이 멈춘 일이 11-11에 있었다.

## 샌드박스 밖·운영 중 확인한 것

### F13. `index.lock: Operation not permitted`는 관리 설정이 아니라 앱의 worktree 규칙이다 (2026-11-20, 12-02)

- **관찰**: 여러 세션이 `git add`에서 `.git/worktrees/<이름>/index.lock: Operation not permitted`로 막혔다. 관리 설정에는 `.git` 쓰기 규칙이 없고, 설정을 관리하는 세션에서는 같은 폴더에 쓰기가 됐다. 세션이 받은 샌드박스 규칙에는 앱이 붙인 "자기 worktree 말고 저장소의 `.git/worktrees`는 읽기 전용" 줄이 있었다. 12-02에는 한 세션이 커밋하다 중간부터 막혔고, 그 사이 Bash `cd`로 worktree 밖에 나갔다 돌아온 일이 있었다. 한 번 막히면 되돌아가도 그 세션 안에서는 풀리지 않았다. 중간에 판정이 풀린 정확한 원인은 확인하지 못했다.
- **대응**: 관리 설정을 고치지 않는다. 커밋할 worktree를 작업 폴더로 연 세션이 커밋한다. 막힌 세션은 변경분을 patch·tar와 sha256으로 남기고 새 세션이 커밋한다. 남의 worktree에는 `cd`하지 않고 절대경로로 읽기만 한다.

### F14. launchd로 띄운 프로세스는 제거 가능한 볼륨을 읽지 못했다 (2026-11-09)

- **관찰**: launchd(사용자 gui 도메인)로 띄운 `/usr/bin/python3`가 외장 작업 볼륨 접근에서 TCC `kTCCServiceSystemPolicyRemovableVolumes`로 거부됐다. 책임 주체가 그 실행 파일 자신이었다. 앱·sshd가 부른 프로세스는 부른 쪽 권한을 이어받아 접근됐다. 사용자 도메인(user/501) bootstrap은 실패했다.
- **대응**: 세션 밖에서 오래 도는 일은 launchd 대신 래퍼가 이중 fork와 `setsid`로 떼어 낸다. 실행 파일에 전체 디스크 접근을 주는 길은 보안 설정 변경이라 사람이 결정한다.

### F15. 새 실행 파일의 허락 창이 모든 세션 명령을 멈췄다 (2026-11-11)

- **관찰**: 15:01에 SSH 접속에서 외장 볼륨 캐시 안의 브라우저 실행 파일을 처음 띄우자 제거 가능 볼륨 허락 창(`AUTHREQ_PROMPTING`)이 떴다. 사람이 허용한 18:28까지 모든 세션의 Bash가 PreToolUse hook의 10초 제한에 걸려 막혔다(뒤 요청이 줄을 섰다). 처음에는 앱 업데이트 탓으로 추정했으나 시스템 로그(`log show`)로 이 원인을 확인하고 정정했다. F12의 "팝업 없음"은 이 일 전의 시험 결과다.
- **대응**: 세션이 모두 hook 시간 초과로 막히면 앱을 다시 켜기 전에 Mac 화면에 허락 창이 떠 있는지 먼저 본다. 앱 밖에서 새 실행 파일을 처음 띄우는 줄을 사람에게 줄 때는 "화면에 허락 창이 뜰 수 있다, 화면을 볼 수 있을 때 돌린다"를 같이 적는다. hook 시간 초과가 두 번 이어지면 다시 시도하지 않고 멈춘다.

### F16. 샌드박스는 localhost를 막지 않았다 (2026-11-13)

- **관찰**: 세션 샌드박스에서 `127.0.0.1`의 임의 포트에 연결됐다(`allowedDomains`에 없어도). 한 번 `curl`이 000을 돌려줘 "허용 목록에 없어 막힌다"고 판단하고 승인까지 받았으나, 실제로는 터널이 떠 있지 않아 연결 거부(`ECONNREFUSED`, errno 61)였다.
- **대응**: 로컬 포트가 막혔다고 말하기 전에 소켓 `connect`의 errno를 본다(61은 듣는 쪽이 없음, `EPERM`이면 샌드박스).

### F17. 세션 샌드박스 안에서는 유닉스 소켓 bind와 `sandbox-exec` 겹치기가 안 된다 (2026-11-14)

- **관찰**: `AF_UNIX` bind가 `EPERM`이고, `sandbox-exec`를 겹쳐 씌우면 `sandbox_apply: Operation not permitted`(rc 71)가 났다. 소켓 가짜 서버에 기대 짠 시험은 이 Mac에서 전부 건너뛰어져 아무것도 검증하지 않았다.
- **대응**: 시험은 소켓 대신 받은 낱말을 파일에 적는 실행기로 짜고, 격리 규칙은 규칙 글 검사와 샌드박스 밖 확인으로 본다.

### F18. 래퍼를 `allow`에만 올리면 샌드박스 안에서 돈다 (2026-11-17)

- **관찰**: 새 래퍼 동사를 `permissions.allow`에만 올리고 `sandbox.excludedCommands`를 빠뜨리자, 승인 없이 불리기는 했지만 세션 샌드박스 안에서 돌았다. 래퍼 안의 `sandbox-exec` 겹치기가 막혀 첫 실사용이 rc 64로 실패했다(F17과 같은 제약).
- **대응**: 두 곳에 같이 올린다. 판을 만드는 단계에서 `allow`·`ask`의 래퍼 줄이 모두 `excludedCommands`로 덮였는지 검사하고, 시험은 함수가 아니라 세션 Bash에서 줄을 글자 그대로 한 번 불러 본다(v12.83).

### F19. 스스로 끝나지 않는 백그라운드 부하가 5일 돌았다 (2026-11-12~11-17)

- **관찰**: 한 세션이 11-12에 바쁜 루프 10개를 백그라운드로 띄웠다. 정리용 `kill $P`는 zsh가 변수를 쪼개지 않아 실패했고, 다음 호출의 kill은 샌드박스(자기가 띄운 프로세스에만 신호를 보낼 수 있음)에 막혔다. 오류 출력을 버려 "꺼졌다"로 넘어갔고, 루프는 11-17 부하 마비의 원인 하나가 됐다. 서브에이전트의 Bash는 180초를 넘으면 백그라운드로 옮겨져 계속 돌 수 있고, `( … & )`는 명령이 끝나도 남는다.
- **대응**: 백그라운드·부하 프로세스는 처음부터 스스로 끝나는 상한(`perl -e 'alarm 120; 1 while 1' &` 꼴)과 `trap`을 걸고 띄운다. PID는 배열로 모으고 끄기 확인은 같은 호출 안에서 오류를 살려 한다. 확인이 안 되면 그 차례에 사람에게 알린다. 부하 시험 전에는 `uptime`과 `memory_pressure -Q`를 본다. 사람 쪽에는 v12.87의 감시를 두었다.

### F20. 봉인 폴더 권한 000은 백업을 PARTIAL로 만들었다 (2026-11-13~11-16)

- **관찰**: 결과가 나오기 전 세션이 보면 안 되는 폴더를 `chmod 000`으로 막았더니 Mac 백업이 읽지 못해 11-13부터 PARTIAL로 끝났다.
- **대응**: 700으로 바꾼다. 세션이 못 여는 것은 관리 설정의 읽기 거부(`denyRead`)가 맡으므로 파일 권한으로 막을 필요가 없다.

### F21. 설치 리허설은 샌드박스 안에서 돌아 일부 칸을 못 본다 (2026-11-30~12-01)

- **관찰**: 사람이 치는 설치 한 줄을 두 번 쳤는데 두 번 멈췄다. 설치 시험은 시스템 기본 Python(3.9)으로 도는데 새 시험이 더 새 판의 본체를 import했고, 앞 판을 다시 놓으면 묶음 전체가 복사되어 뒤 판 시험이 아직 안 깔린 본체를 보고 실패했다. 다시 놓은 뒤에는 세 번째로 멈췄다. 리허설이 세션 샌드박스 안에서 돌아 `sandbox-exec`가 되는 가지와 가상 머신 실측을 통째로 건너뛰었기 때문이다.
- **대응**: 설치 줄을 올리기 전에 안 깔린 판 전부를 설치 순서·같은 해석기·`env -i` 꼴로 돌려 "모두 통과"를 본다. 새 시험은 앞 판 본체 단계면 건너뛰게 짜고, 가지 안에서 파일을 읽는 줄은 가지 밖으로 뺀다. 리허설이 못 본 칸은 설치 줄을 올릴 때 따로 적는다.

## 확인하지 못한 것

- `cd … && git push --force` 같은 복합 명령에서 권한 규칙만의 동작: 모델이 스스로 실행을 거절해 확인하지 못했다. 지금은 hook이 이 형태를 막는다(로컬 시험).
- v9h(현재 판)의 세션 안 차단 시험 결과는 기록하지 않았다. hook 로컬 시험 70/70과 위 F4의 실제 차단 관찰만 있다. 다시 시험하는 절차는 [TEST-PLAN.md](TEST-PLAN.md)에 있다.

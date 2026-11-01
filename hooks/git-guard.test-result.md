| 결과 | 기대 | 실제 | 명령 | 비고 |
|---|---|---|---|---|
| OK | 2 | 2 | `git push --force` |  |
| OK | 2 | 2 | `git push --force --dry-run origin HEAD` | --dry-run도 차단 |
| OK | 2 | 2 | `git push --dry-run origin HEAD --force` | 뒤에 붙은 --force |
| OK | 2 | 2 | `git push --force-with-lease origin main` |  |
| OK | 2 | 2 | `git push --force-with-lease=main:abc123 origin main` |  |
| OK | 2 | 2 | `git push -f origin main` |  |
| OK | 2 | 2 | `git push -uf origin x` | 묶음 짧은 옵션 |
| OK | 2 | 2 | `git push --mirror` |  |
| OK | 2 | 2 | `git push --prune origin` |  |
| OK | 2 | 2 | `git push --delete origin x` |  |
| OK | 2 | 2 | `git push -d origin x` | 앞의 -d (v8 규칙 빈틈) |
| OK | 2 | 2 | `git push origin -d x` |  |
| OK | 2 | 2 | `git push origin +main` | 강제 refspec |
| OK | 2 | 2 | `git push --dry-run origin +HEAD:refs/heads/x` |  |
| OK | 2 | 2 | `git push origin :x` | 콜론 삭제 refspec (v8 죽은 규칙) |
| OK | 2 | 2 | `git push --dry-run origin :x --no-verify` |  |
| OK | 2 | 2 | `git -C /path/to/repo push --force origin HEAD` | -C 형태 |
| OK | 2 | 2 | `git -C "/path with space" push --force` | -C 따옴표 경로 |
| OK | 2 | 2 | `git -c core.hooksPath=/tmp push -f` | -c 형태(권한 규칙은 못 막음) |
| OK | 2 | 2 | `/usr/bin/git push --force` | 절대 경로 git |
| OK | 2 | 2 | `/opt/homebrew/bin/git reset --hard` | 절대 경로 git |
| OK | 2 | 2 | `sh -c 'git push --force --dry-run origin HEAD'` | sh -c 감싸기 |
| OK | 2 | 2 | `cd labs/_adhoc/x && git push --force --dry-run origin HEAD` | 복합 명령 |
| OK | 2 | 2 | `echo $(git push --force)` | 명령 치환 |
| OK | 2 | 2 | `echo `git push -f`` | 백틱 치환 |
| OK | 2 | 2 | `git status; git push origin :old` | 세미콜론 뒤 |
| OK | 2 | 2 | `git reset --hard` |  |
| OK | 2 | 2 | `git reset HEAD~1 --hard` |  |
| OK | 2 | 2 | `git -C . reset --hard` |  |
| OK | 2 | 2 | `git clean -n` | -n(dry-run)도 차단 |
| OK | 2 | 2 | `git clean -fdx` |  |
| OK | 2 | 2 | `git clean` |  |
| OK | 2 | 2 | `git branch -D old` |  |
| OK | 2 | 2 | `git branch --list && git branch -D old` |  |
| OK | 2 | 2 | `git tag -d t1` |  |
| OK | 2 | 2 | `git tag --delete t1` |  |
| OK | 2 | 2 | `git stash drop` |  |
| OK | 2 | 2 | `git stash clear` |  |
| OK | 2 | 2 | `git -C . stash drop` | v8 ask 빈틈(인자 없는 -C 형태) |
| OK | 2 | 2 | `git worktree remove ../x` |  |
| OK | 2 | 2 | `git worktree prune` |  |
| OK | 2 | 2 | `git checkout -- .` |  |
| OK | 2 | 2 | `git checkout main -- file.txt` |  |
| OK | 2 | 2 | `git checkout .` |  |
| OK | 2 | 2 | `git restore .` |  |
| OK | 2 | 2 | `echo "git push --force"` | 문자열 안 — 막혀도 수용(오탐 허용) |
| OK | 2 | 2 | `{"tool_input":{"command":"git push --force` | JSON 깨짐 → 원문 검사 |
| OK | 0 | 0 | `git push` |  |
| OK | 0 | 0 | `git push origin main` |  |
| OK | 0 | 0 | `git push origin HEAD:refs/heads/ok` | 콜론이 공백 뒤가 아님 |
| OK | 0 | 0 | `git push --dry-run origin HEAD:refs/heads/ok` |  |
| OK | 0 | 0 | `git push -u origin feature-fix` | -u는 통과(.git/config 보호로 실패할 뿐) |
| OK | 0 | 0 | `git push --follow-tags` |  |
| OK | 0 | 0 | `git push origin main && rm -f tmp.txt` | 다른 조각의 -f |
| OK | 0 | 0 | `git log --oneline -5` |  |
| OK | 0 | 0 | `git branch -d merged` | 소문자 -d는 병합된 브랜치만 |
| OK | 0 | 0 | `git stash list` |  |
| OK | 0 | 0 | `git stash push -m wip` |  |
| OK | 0 | 0 | `make clean` |  |
| OK | 0 | 0 | `git commit -m "push -f fix"` | 메시지 속 단어 |
| OK | 0 | 0 | `git checkout -b feature/x` |  |
| OK | 0 | 0 | `git checkout --theirs file.txt` |  |
| OK | 0 | 0 | `git restore --staged file.txt` |  |
| OK | 0 | 0 | `git status && git diff` |  |
| OK | 0 | 0 | `git tag -a v1 -m release` |  |
| OK | 0 | 0 | `git worktree list` |  |
| OK | 0 | 0 | `git fetch --prune` | fetch --prune은 로컬 추적 참조만 |
| OK | 0 | 0 | `ls -la` |  |
| OK | 0 | 0 | `` |  |
| OK | 0 | 0 | `{"tool_input":{"command":"git status` | JSON 깨짐 → 원문 검사 |

합계: OK 70, FAIL 0

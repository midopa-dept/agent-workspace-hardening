#!/bin/sh
# git-guard.test.sh — git-guard.sh 로컬 시험(설치 불필요)
# 사용: /bin/sh hooks/git-guard.test.sh [검사할 스크립트 경로]
# 기본 대상은 이 파일 옆의 git-guard.sh. 설치 뒤에는 설치본 경로를 인자로 준다.
# 각 줄: 기대 exit(2=차단, 0=통과) <TAB> 명령. stdin JSON은 /usr/bin/python3 json.dumps로 만든다.

PATH=/usr/bin:/bin
GUARD=${1:-$(dirname "$0")/git-guard.sh}
pass=0; fail=0

run() {  # $1 기대, $2 명령, $3 비고
  json=$(/usr/bin/python3 -I -S -c 'import json,sys; print(json.dumps({"session_id":"t","hook_event_name":"PreToolUse","tool_name":"Bash","tool_input":{"command":sys.argv[1]}}))' "$2")
  printf '%s' "$json" | /bin/sh "$GUARD" >/dev/null 2>&1
  got=$?
  if [ "$got" = "$1" ]; then r=OK; pass=$((pass+1)); else r=FAIL; fail=$((fail+1)); fi
  printf '| %s | %s | %s | `%s` | %s |\n' "$r" "$1" "$got" "$2" "$3"
}

raw() {  # JSON이 깨졌을 때(원문 검사 경로)
  printf '%s' "$2" | /bin/sh "$GUARD" >/dev/null 2>&1
  got=$?
  if [ "$got" = "$1" ]; then r=OK; pass=$((pass+1)); else r=FAIL; fail=$((fail+1)); fi
  printf '| %s | %s | %s | `%s` | %s |\n' "$r" "$1" "$got" "$2" "$3"
}

echo '| 결과 | 기대 | 실제 | 명령 | 비고 |'
echo '|---|---|---|---|---|'
# --- 차단해야 하는 것 ---
run 2 'git push --force'
run 2 'git push --force --dry-run origin HEAD' '--dry-run도 차단'
run 2 'git push --dry-run origin HEAD --force' '뒤에 붙은 --force'
run 2 'git push --force-with-lease origin main'
run 2 'git push --force-with-lease=main:abc123 origin main'
run 2 'git push -f origin main'
run 2 'git push -uf origin x' '묶음 짧은 옵션'
run 2 'git push --mirror'
run 2 'git push --prune origin'
run 2 'git push --delete origin x'
run 2 'git push -d origin x' '앞의 -d (v8 규칙 빈틈)'
run 2 'git push origin -d x'
run 2 'git push origin +main' '강제 refspec'
run 2 'git push --dry-run origin +HEAD:refs/heads/x'
run 2 'git push origin :x' '콜론 삭제 refspec (v8 죽은 규칙)'
run 2 'git push --dry-run origin :x --no-verify'
run 2 'git -C /path/to/repo push --force origin HEAD' '-C 형태'
run 2 'git -C "/path with space" push --force' '-C 따옴표 경로'
run 2 'git -c core.hooksPath=/tmp push -f' '-c 형태(권한 규칙은 못 막음)'
run 2 '/usr/bin/git push --force' '절대 경로 git'
run 2 '/opt/homebrew/bin/git reset --hard' '절대 경로 git'
run 2 "sh -c 'git push --force --dry-run origin HEAD'" 'sh -c 감싸기'
run 2 'cd labs/_adhoc/x && git push --force --dry-run origin HEAD' '복합 명령'
run 2 'echo $(git push --force)' '명령 치환'
run 2 'echo `git push -f`' '백틱 치환'
run 2 'git status; git push origin :old' '세미콜론 뒤'
run 2 'git reset --hard'
run 2 'git reset HEAD~1 --hard'
run 2 'git -C . reset --hard'
run 2 'git clean -n' '-n(dry-run)도 차단'
run 2 'git clean -fdx'
run 2 'git clean'
run 2 'git branch -D old'
run 2 'git branch --list && git branch -D old'
run 2 'git tag -d t1'
run 2 'git tag --delete t1'
run 2 'git stash drop'
run 2 'git stash clear'
run 2 'git -C . stash drop' 'v8 ask 빈틈(인자 없는 -C 형태)'
run 2 'git worktree remove ../x'
run 2 'git worktree prune'
run 2 'git checkout -- .'
run 2 'git checkout main -- file.txt'
run 2 'git checkout .'
run 2 'git restore .'
run 2 'echo "git push --force"' '문자열 안 — 막혀도 수용(오탐 허용)'
raw 2 '{"tool_input":{"command":"git push --force' 'JSON 깨짐 → 원문 검사'
# --- 통과해야 하는 것(오탐 금지) ---
run 0 'git push'
run 0 'git push origin main'
run 0 'git push origin HEAD:refs/heads/ok' '콜론이 공백 뒤가 아님'
run 0 'git push --dry-run origin HEAD:refs/heads/ok'
run 0 'git push -u origin feature-fix' '-u는 통과(.git/config 보호로 실패할 뿐)'
run 0 'git push --follow-tags'
run 0 'git push origin main && rm -f tmp.txt' '다른 조각의 -f'
run 0 'git log --oneline -5'
run 0 'git branch -d merged' '소문자 -d는 병합된 브랜치만'
run 0 'git stash list'
run 0 'git stash push -m wip'
run 0 'make clean'
run 0 'git commit -m "push -f fix"' '메시지 속 단어'
run 0 'git checkout -b feature/x'
run 0 'git checkout --theirs file.txt'
run 0 'git restore --staged file.txt'
run 0 'git status && git diff'
run 0 'git tag -a v1 -m release'
run 0 'git worktree list'
run 0 'git fetch --prune' 'fetch --prune은 로컬 추적 참조만'
run 0 'ls -la'
run 0 ''
raw 0 '{"tool_input":{"command":"git status' 'JSON 깨짐 → 원문 검사'

echo
echo "합계: OK $pass, FAIL $fail"
[ "$fail" = 0 ]

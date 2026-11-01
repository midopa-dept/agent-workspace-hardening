#!/bin/sh
# git-guard.sh — Claude Code 관리 설정 PreToolUse(matcher "Bash") hook
# 설치 위치: /Library/Application Support/ClaudeCode/hooks/git-guard.sh (root:wheel 755)
# 원본: 이 저장소의 hooks/git-guard.sh
#
# 동작: stdin JSON의 tool_input.command를 꺼내, 되돌릴 수 없는 git 명령이 있으면
#       stderr에 한 줄 사유를 쓰고 exit 2(차단). 없으면 exit 0.
# 기준: 관리 설정 deny·ask 규칙과 같은 대상. 단 문자열 접두 매칭이 아니라,
#       명령 전체(복합 명령·sh -c·$(…)·절대 경로 git·git -C/-c 포함)를 정규식으로 본다.
#       --dry-run이 붙어 있어도 막는다.
# 의존: /bin/sh, /usr/bin/grep, /usr/bin/tr, /usr/bin/python3(CLT가 있을 때), /usr/bin/plutil
#       — 모두 root 소유 시스템 경로. Homebrew 바이너리를 쓰지 않는다.

PATH=/usr/bin:/bin
export PATH
LC_ALL=C
export LC_ALL

input=$(/bin/cat)

# 1) JSON에서 명령 꺼내기: python3(json) → plutil → 원문 그대로
cmd=""
if [ -x /Library/Developer/CommandLineTools/usr/bin/python3 ] || [ -d /Applications/Xcode.app ]; then
  cmd=$(printf '%s' "$input" | /usr/bin/python3 -I -S -c 'import json,sys
try:
    d=json.load(sys.stdin)
    c=(d.get("tool_input") or {}).get("command") or ""
    sys.stdout.write(c if isinstance(c,str) else "")
except Exception:
    sys.exit(3)' 2>/dev/null) || cmd=""
fi
if [ -z "$cmd" ]; then
  cmd=$(printf '%s' "$input" | /usr/bin/plutil -extract tool_input.command raw -o - - 2>/dev/null) || cmd=""
fi
if [ -z "$cmd" ]; then
  # 파싱 실패: JSON 원문을 그대로 검사한다(이스케이프 \" \n 이 남으므로 덜 정확 — 더 막는 쪽으로 틀린다)
  cmd=$input
fi
[ -n "$cmd" ] || exit 0

# 2) 복합 명령을 조각으로 나눈다: ; | & 와 줄바꿈을 줄바꿈으로 (&& || 도 여기서 나뉜다)
segments=$(printf '%s\n' "$cmd" | /usr/bin/tr ';|&' '\n\n\n')

# 3) 정규식 (POSIX ERE, /usr/bin/grep -E)
S='[[:space:]]'
# git 실행: 앞이 글자가 아니면(줄 처음, 공백, /, 따옴표, $( 등) git. 그 뒤 하위 명령 전까지는 전역 옵션만 허용
#   -C <경로>, -c <키=값>(따옴표 묶음 포함), --옵션[=값], -짧은옵션
GOPT="(-[Cc]$S*(\"[^\"]*\"|'[^']*'|[^[:space:]]+)|--[[:alnum:]-]+(=[^[:space:]]*)?|-[[:alpha:]])"
GIT="(^|[^[:alnum:]_.-])git($S+$GOPT)*$S+"
# 하위 명령 뒤의 아무 인자들
ARGS="($S+[^[:space:]]+)*"
# 옵션 끝: 공백·줄 끝·따옴표·닫는 괄호·백틱( $(…) 와 `…` 안의 명령 )
END="($S|\$|[\"'\`)])"

check() {
  # $1 = 사유, $2 = 정규식
  if printf '%s\n' "$segments" | /usr/bin/grep -Eq -- "$2"; then
    printf 'git-guard: 차단 — %s (관리 설정 hook, %s)\n' "$1" "/Library/Application Support/ClaudeCode/hooks/git-guard.sh" >&2
    exit 2
  fi
}

check "push 강제(--force·--force-with-lease·--force-if-includes)" "${GIT}push${ARGS}$S+[\"']?--force(-with-lease|-if-includes)?(=[^[:space:]]*)?${END}"
check "push 강제(-f, 묶음 짧은 옵션 포함)"                     "${GIT}push${ARGS}$S+[\"']?-[[:alnum:]]*f[[:alnum:]]*${END}"
check "push --mirror"                                           "${GIT}push${ARGS}$S+[\"']?--mirror${END}"
check "push --prune"                                            "${GIT}push${ARGS}$S+[\"']?--prune${END}"
check "원격 삭제(push --delete)"                                "${GIT}push${ARGS}$S+[\"']?--delete${END}"
check "원격 삭제(push -d, 묶음 짧은 옵션 포함)"                 "${GIT}push${ARGS}$S+[\"']?-[[:alnum:]]*d[[:alnum:]]*${END}"
check "강제 refspec(+<ref>)"                                    "${GIT}push${ARGS}$S+[\"']?\\+[^[:space:]]*"
check "원격 삭제 refspec(공백 뒤 :<ref>)"                       "${GIT}push${ARGS}$S+[\"']?:[^[:space:]\"']+"
check "reset --hard"                                            "${GIT}reset${ARGS}$S+[\"']?--hard${END}"
check "clean"                                                   "${GIT}clean${END}"
check "branch -D(강제 삭제)"                                    "${GIT}branch${ARGS}$S+[\"']?-[[:alpha:]]*D[[:alpha:]]*${END}"
check "tag 삭제(-d·--delete)"                                   "${GIT}tag${ARGS}$S+[\"']?(-[[:alpha:]]*d[[:alpha:]]*|--delete)${END}"
check "stash drop·clear"                                        "${GIT}stash$S+(drop|clear)${END}"
check "worktree remove·prune"                                   "${GIT}worktree$S+(remove|prune)${END}"
check "checkout -- (작업 트리 변경 버림)"                       "${GIT}checkout${ARGS}$S+--${END}"
check "checkout . (작업 트리 변경 버림)"                        "${GIT}checkout${ARGS}$S+\\.${END}"
check "restore . (작업 트리 변경 버림)"                         "${GIT}restore${ARGS}$S+\\.${END}"

exit 0

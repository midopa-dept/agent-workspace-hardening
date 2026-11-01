# git-guard hook

Claude Code 관리 설정의 PreToolUse(matcher `Bash`) hook이다. 에이전트가 실행하려는 Bash 명령 전체를 보고, 되돌릴 수 없는 git 명령이 있으면 이유를 한 줄 쓰고 exit 2로 막는다.

## 왜 필요한가

Bash 권한 규칙은 명령 문자열의 접두 매칭이다. 그래서 `Bash(git push --force*)`는 다음 형태를 못 막는다.

- `sh -c 'git push --force …'`
- `git -c user.name=x push --force …`
- `/usr/bin/git push --force`
- `echo $(git push -f)`, 백틱 치환
- `git status; git push origin :old`처럼 뒤쪽 조각에 있는 명령

이 hook은 명령을 `;` `|` `&` 줄바꿈으로 나누고, 각 조각을 정규식으로 본다. git 전역 옵션(`-C <경로>`, `-c <키=값>`, `--옵션`)을 건너뛰고 하위 명령과 옵션의 위치에 상관없이 찾는다. `--dry-run`이 붙어 있어도 막는다.

## 막는 것

push 강제(`--force`, `--force-with-lease`, `--force-if-includes`, 묶음 짧은 옵션의 `-f`), `--mirror`, `--prune`, 원격 삭제(`--delete`, `-d`, `:<ref>`), 강제 refspec(`+<ref>`), `reset --hard`, `clean`, `branch -D`, `tag -d`·`--delete`, `stash drop`·`clear`, `worktree remove`·`prune`, `checkout --`, `checkout .`, `restore .`.

## 막지 않는 것(오탐 금지)

`git push`, `git push origin HEAD:refs/heads/x`, `git push -u …`, `git branch -d`(병합된 브랜치만 지움), `git stash push/list`, `git fetch --prune`, `make clean`, 커밋 메시지 속 단어(`git commit -m "push -f fix"`), 다른 조각의 `-f`(`… && rm -f tmp`).

문자열 안의 위험 명령(`echo "git push --force"`)은 막는다. 더 막는 쪽으로 틀리게 설계했다. JSON을 읽지 못하면 원문 전체를 검사한다.

## 의존

`/bin/sh`, `/usr/bin/grep`, `/usr/bin/tr`, `/usr/bin/python3`(Command Line Tools가 있을 때 JSON 파싱), `/usr/bin/plutil`(대체 파싱). 모두 root 소유 시스템 경로다. 사용자가 바꿀 수 있는 Homebrew 바이너리와 `PATH`를 쓰지 않는다.

## 설치

```bash
sudo mkdir -p "/Library/Application Support/ClaudeCode/hooks"
```
```bash
sudo install -m 0755 -o root -g wheel hooks/git-guard.sh "/Library/Application Support/ClaudeCode/hooks/git-guard.sh"
```

관리 설정에는 다음과 같이 넣는다([예시](../managed-settings/managed-settings.example.json)). 경로에 공백이 있어 작은따옴표로 감쌌다. shell 형식의 `command`는 `sh -c`로 실행된다.

```json
{
  "matcher": "Bash",
  "hooks": [
    {
      "type": "command",
      "command": "'/Library/Application Support/ClaudeCode/hooks/git-guard.sh'",
      "timeout": 10,
      "onFailure": "block"
    }
  ]
}
```

`onFailure: "block"`이 없으면 hook이 없거나 실패하거나 시간을 넘길 때 명령이 통과된다. `allowManagedHooksOnly: true`와 함께 쓰면 저장소 안의 hook 설정은 실행되지 않는다.

## 시험

```bash
/bin/sh hooks/git-guard.test.sh
```
```bash
/bin/sh hooks/git-guard.test.sh "/Library/Application Support/ClaudeCode/hooks/git-guard.sh"
```

두 번째는 설치본을 검사한다. 2026-11-01 결과는 70건 모두 기대대로였다(차단 47, 통과 23). 표는 [git-guard.test-result.md](git-guard.test-result.md)에 있다.

## 한계

- 권한 규칙과 이 hook은 에이전트가 보통 쓰는 형태를 막는 장치다. 스크립트 파일을 만들어 실행하거나, 다른 언어에서 git을 부르는 경로는 보지 않는다. 실제 마지막 방어는 GitHub 쪽 브랜치 보호와 토큰 범위다([GITHUB-AGENT-AUTH.md](../docs/GITHUB-AGENT-AUTH.md)).
- 정규식은 POSIX ERE다. 따옴표 안의 공백이 섞인 복잡한 인자에서는 오탐이 날 수 있다.

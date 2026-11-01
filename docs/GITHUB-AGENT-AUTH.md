# 에이전트 전용 GitHub 인증

사람과 에이전트가 같은 Mac에서 GitHub을 쓰되, 에이전트는 자기 토큰만 쓰고 사람의 인증에는 닿지 못하게 나눈다. 값(토큰)은 어디에도 적지 않는다.

## 구성

| 항목 | 사람 | 에이전트(Claude Code 세션) |
| --- | --- | --- |
| gh 설정 폴더 | `~/.config/gh/` (에이전트 읽기·쓰기 거부) | `~/.config/gh-agent/` (에이전트 쓰기 거부, 읽기는 가능 — 아래 "남는 위험") |
| git 전역 설정 | `~/.gitconfig` | `~/.config/git-agent/gitconfig` |
| 주입 | — | 관리 설정 `env`의 `GH_CONFIG_DIR`·`GIT_CONFIG_GLOBAL`(경로만, 비밀값 없음). Claude Code 세션에만 들어가고 사람의 터미널에는 없다 |
| 토큰 | 사람 계정 로그인 | fine-grained PAT 하나: Contents·Pull requests·Issues Read and write, Metadata Read. 그 밖의 권한(Actions·Workflows·Administration·Secrets 등)은 없음. 짧은 만료(예: 30일) |
| 원격 | HTTPS | HTTPS(macOS 샌드박스에서 SSH fetch·push는 실패) |
| 저장소 생성·삭제·인증 변경·브랜치 보호 | 사람 | 하지 않음(deny) |

## 설정 (사람이, 관리 설정 적용 전에)

1. 에이전트 전용 gh 폴더에 토큰을 등록한다. 토큰은 붙여 넣고 줄바꿈 뒤 Ctrl-D로 끝낸다. 화면·셸 기록에 남기지 않는다.

   ```bash
   mkdir -m 700 ~/.config/gh-agent
   ```
   ```bash
   GH_CONFIG_DIR=~/.config/gh-agent gh auth login --hostname github.com --git-protocol https --insecure-storage --with-token
   ```
   ```bash
   chmod 600 ~/.config/gh-agent/hosts.yml && GH_CONFIG_DIR=~/.config/gh-agent gh auth status
   ```

   `--insecure-storage`는 키체인 대신 파일에 저장한다. 샌드박스 안에서는 키체인을 쓸 수 없다.

2. 에이전트 전용 git 설정을 만든다.

   ```ini
   [include]
   	path = ~/.gitconfig
   [credential]
   	helper =
   [credential "https://github.com"]
   	helper = !/opt/homebrew/bin/gh auth git-credential
   [push]
   	default = current
   ```

   - `[include]`로 사람의 `user.name`·`user.email`을 그대로 쓴다. 공개 저장소에 올릴 거라면 사람의 설정을 GitHub noreply 주소로 맞춘다.
   - 빈 `helper =`는 앞에서 쌓인 helper 목록(예: Homebrew git의 osxkeychain)을 비운다. 에이전트 세션의 git은 gh-agent 토큰만 쓴다.
   - `push.default = current`는 upstream 없이 `git push`가 현재 브랜치를 같은 이름으로 보내게 한다. 에이전트는 `.git/config`를 쓸 수 없어 `git push -u`가 실패하기 때문이다([F9](FINDINGS.md)).

3. 사람 셸에는 토큰이 없어야 한다.

   ```bash
   echo "GH_CONFIG_DIR=${GH_CONFIG_DIR:-없음}"; gh auth status 2>&1 | head -3
   ```

## 토큰을 파일에 둘까, 환경변수에 둘까

`~/.zshenv`에 `GH_TOKEN`을 넣으면 사람 터미널·스크립트·다른 에이전트까지 모든 zsh가 토큰을 받는다. 하위 프로세스·크래시 로그에도 퍼진다. 에이전트 전용 폴더의 파일은 관리 설정이 `GH_CONFIG_DIR`을 넣는 세션에서만 쓰인다. 토큰 하나로 git(credential helper)과 gh를 함께 쓰고, 교체할 때도 `gh auth login`만 다시 하면 된다.

## 남는 위험과 마지막 방어

- 에이전트는 자기 토큰 파일을 `cat`으로 읽을 수 있다. git과 gh가 샌드박스 안에서 그 파일을 읽어야 하므로 읽기를 막을 수 없다([F6](FINDINGS.md)).
- 권한 규칙과 hook은 보통 쓰는 형태를 막는 장치다. 실제로 막는 것은 GitHub 쪽 설정이다.
  - 기본 브랜치 ruleset: 삭제 금지(Restrict deletions), force push 금지(Block force pushes), 우회 목록 비움.
  - 비공개 저장소는 요금제에 따라 ruleset·브랜치 보호를 쓰지 못할 수 있다(무료 계정에서 403). 공개 저장소는 쓸 수 있다.
  - 토큰 범위는 필요한 저장소와 위 세 권한만 주고, 만료 전에 새로 발급하고 옛 토큰은 폐기한다.

## 저장소 올리기 순서 (원격이 없는 저장소)

| # | 누가 | 할 일 | 통과 기준 |
| --- | --- | --- | --- |
| 1 | 에이전트 | 미커밋 정리 | `git status --short` 비어 있음 |
| 2 | 에이전트 | 이력 전체와 작업 트리 비밀값 검사(예: `gitleaks git --redact`, `gitleaks dir --redact`) | 0건, 또는 사람이 오탐만 확인 |
| 3 | 에이전트 | 50MB 넘는 blob 확인 | 없음 |
| 4 | 사람 | GitHub 저장소 생성과 원격 연결(`gh repo create … --source … --remote origin`) | `git remote get-url origin`이 HTTPS |
| 5 | 사람 | 토큰의 저장소 목록에 추가(선택 저장소 방식일 때) | 토큰 화면에 보임 |
| 6 | 에이전트 또는 사람 | `git push origin main` | 웹에서 커밋 보임 |
| 7 | 사람 | 기본 브랜치 ruleset | Rulesets에 Active |

비밀값 검사에서 실제 토큰·키가 나오면 업로드를 멈추고 사람이 그 토큰을 폐기한다. 판단이 서지 않는 항목은 실제 비밀값으로 본다.

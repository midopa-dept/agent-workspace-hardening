# /Volumes/Dev/projects — 작업 루트 규칙 (Codex·Claude 공통)

<!-- 템플릿: 작업 루트에 AGENTS.md로 둔다. 경로·볼륨 이름은 자기 구성에 맞게 바꾼다. -->

저장소의 AGENTS.md·CLAUDE.md가 더 구체적이면 그쪽, 보안은 더 엄격한 쪽이 우선한다.

## 구조
- `repos/<저장소>/` git 저장소. 각자 독립 운영, 저장소의 현재 파일·Git·확정 결정이 정본.
- `labs/<저장소>/` 그 저장소의 git 밖 작업: `worktrees/`(3개 이하) `runs/` `outputs/` `tools/` `deliverables/` `scratch/`(7일). 저장소 없는 일회성 작업은 `labs/_adhoc/<YYYYMMDD>-<슬러그>/`.
- `records/` 기록·인계·정책(쓰고 나면 고치지 않음). `/Volumes/Models` 모델·번들(읽기 전용, `.env`로 참조).
- 루트에는 이 파일·`CLAUDE.md`·`.claude/settings.json`만. 저장소 안에 `.claude/`·`.mcp.json`을 두지 않는다.

## 세션 시작
1. 세션은 이 루트에서 연다. 첫 메시지에서 대상 저장소를 하나 정한다(불분명하면 묻는다).
2. 대상 저장소의 AGENTS.md·CLAUDE.md·HANDOFF.md(또는 저장소가 정한 상태 문서)를 **직접 열어 읽는다** — 루트에서 연 세션은 하위 지침을 시작 때 읽지 않는다.
3. `cd repos/<저장소>` 후 `git status`·`git stash list`·`git worktree list`. 남이 남긴 미커밋·stash·worktree는 건드리지 않는다. 다른 세션이 작업 중이면(HANDOFF·최근 커밋 시각) 읽기만.
4. `df -h`로 작업·모델 볼륨 사용률을 본다: 80%↑ 보고, 90%↑ 다운로드·번들 생성 중지. 7일 넘은 worktree·scratch 보고.

## 쓰기 범위
- 쓰기는 **대상 저장소, `labs/<저장소>/`, `records/<저장소>/`만.** `records/policy/`와 다른 저장소(그 labs·records 포함)는 읽기만 하고, 써야 하면 먼저 묻는다.
- 모델 볼륨은 읽기 전용. 쓰기는 사용자 승인 후 그 세션에서만(Claude `--add-dir`), 끝나면 세션 종료. 모델·번들을 작업 볼륨으로 복사·링크하지 않는다.
- Python은 uv, Node는 mise(프로젝트별). 전역 설치 금지. 임시 파일은 세션 임시 폴더.

## git·GitHub
- 대상 저장소 안에서 branch·add·commit·fetch·pull·push는 작업 흐름대로 한다. push 전에 비밀값이 섞이지 않았는지 diff를 본다.
- `cd` 뒤 기본형 `git …`을 쓴다. `git -c`는 쓰지 않는다(설정 주입). `git -C`에도 규칙이 걸려 있지만 기본형을 쓴다(규칙은 접두 매칭이라 형태가 하나일수록 빈틈이 적다).
- push는 `git push` 또는 `git push origin <브랜치>`. upstream 설정·원격 추가는 사람이 한다(`.git/config`는 에이전트가 쓸 수 없다).
- 금지: force push(`--force`·`-f`·`+브랜치`), 원격 브랜치·태그 삭제, `reset --hard`, `clean`, `branch -D`, `tag -d`, 남의 stash·worktree 제거, `gh repo create/delete`, `gh auth`.
- 저장소 생성·브랜치 보호·인증은 사람이 한다.

## 하지 말 것
- 보관 볼륨을 어떤 명령·경로·cwd에도 넣지 않는다. 홈의 Desktop·Documents·Downloads·Library·.ssh 접근 금지. `/`·`/Volumes`·`~` 전체 검색 금지.
- `.env`·토큰·키의 내용 열람·출력(파일 이름·크기만).
- production·인증·DB·민감 자료·비용 발생 작업은 명시 승인. 중앙 자동화 봇을 두지 않는다.
- 샌드박스에 막히면 우회하지 않고 막힌 명령과 오류를 보고한다.

## 끝낼 때
- 대상 저장소 HANDOFF.md(또는 상태 문서) 갱신: 일시·브랜치/HEAD·push 여부·진행 중인 일·미커밋/stash/worktree와 이유·다음 할 일·결정 대기.
- 끝난 worktree는 남길 산출물을 `records/<저장소>/`로 옮기고 제거를 제안한다(제거는 승인 후).
- 실제 경로·버전·동작을 검증한다. 하지 않거나 불확실한 것은 성공으로 보고하지 않는다.

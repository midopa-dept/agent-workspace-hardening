@AGENTS.md

<!-- 템플릿: 작업 루트에 CLAUDE.md로 둔다. AGENTS.md와 다른 Claude Code 전용 내용만 적는다. -->

## Claude Code 전용
- 첫 응답에서 대상 저장소를 확인하고 세션 제목을 `[저장소] 할 일` 형식으로 맞춘다.
- 지침 로딩: 루트에서 연 세션은 시작 때 루트 CLAUDE.md·AGENTS.md만 읽는다. 저장소의 CLAUDE.md는 그 폴더의 파일을 읽거나 고칠 때 붙고, 저장소에 CLAUDE.md가 없으면 그 AGENTS.md는 Read 도구로 그 폴더 파일을 열 때 붙는다. 그러니 시작 때 대상 저장소의 CLAUDE.md(없으면 AGENTS.md)·HANDOFF.md를 Read 도구로 먼저 읽는다.
- 그다음 Bash에서 `cd repos/<저장소>`로 옮기고 git은 `git status`처럼 그대로 쓴다. Bash `cd`는 셸 위치만 바꾸고 설정·기억은 루트 것을 그대로 쓴다. `/cd`는 관리 설정에서 막혀 있다.
- 샌드박스 쓰기는 작업 루트·캐시·세션 임시 폴더뿐이다. 그중에서도 대상 저장소·`labs/<저장소>/`·`records/<저장소>/`에만 쓴다. 샌드박스에 막히면 우회(`dangerouslyDisableSandbox`)하지 말고 사용자에게 보고한다.
- 모델 볼륨 쓰기는 사용자 승인 후 그 세션에서만 `/add-dir`, 끝나면 세션을 끝낸다. `additionalDirectories`를 설정에 영구 등록하지 않는다.
- hooks·MCP 서버는 관리 설정 것만 돈다. 저장소에 `.claude/`·`.mcp.json`을 만들지 않는다.
- git-guard hook이 명령을 막으면 그 명령을 다른 형태로 바꿔 다시 치지 않는다. 막힌 이유를 보고한다. 명령 문자열 안에 위험한 git 문구가 들어 있어서 막힌 경우(오탐)에는, 셸 명령 대신 Edit·Write 도구로 같은 일을 한다.
- 자동 기억은 관리 설정의 `autoMemoryDirectory`에 있다. 오래 남길 결정은 저장소 문서나 `records/<저장소>/`에 적는다.
- 임시 파일은 세션 scratchpad에 둔다.

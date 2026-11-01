# 작업공간 구조와 지침 템플릿

관리 설정이 막는 것과 사람·에이전트가 지키는 규칙을 맞춘 작업공간 구조다. 템플릿 두 개는 작업 루트에 `AGENTS.md`·`CLAUDE.md`로 이름을 바꿔 둔다.

| 파일 | 놓을 곳 |
| --- | --- |
| [AGENTS.template.md](AGENTS.template.md) | `<작업 루트>/AGENTS.md` (Codex·Claude 공통) |
| [CLAUDE.template.md](CLAUDE.template.md) | `<작업 루트>/CLAUDE.md` (첫 줄 `@AGENTS.md`, Claude Code 전용 차이만) |

## 볼륨

| 볼륨 | 역할 | 에이전트 |
| --- | --- | --- |
| 작업 볼륨(`/Volumes/Dev`) | 작업 루트 `projects/`, 공용 캐시 `cache/` | 작업 루트 안 읽기·쓰기 |
| 모델 볼륨(`/Volumes/Models`) | 모델과 반입 번들 | 읽기만. 쓰기는 승인한 세션에서만 |
| 보관 볼륨 | 보관 | 접근 금지(읽기·쓰기·검색 모두) |
| 홈 개인 폴더 | 개인 자료·키 | 접근 금지 |

볼륨을 나누면 샌드박스 경로 규칙이 짧아지고, 쿼터로 디스크 사용량에 상한을 둘 수 있다.

## 작업 루트

```text
<작업 루트>/
├── AGENTS.md, CLAUDE.md, .claude/settings.json   루트에는 이것만
├── repos/<저장소>/                git 저장소만
├── labs/<저장소>/                 그 저장소의 git 밖 작업(이름은 repos/와 같게)
│   ├── worktrees/<브랜치-슬러그>/   저장소당 3개 이하
│   ├── runs/<YYYYMMDD>-<슬러그>/    실행·측정 원자료
│   ├── outputs/                     대형 산출물
│   ├── tools/<도구>/                저장소 밖 도구와 그 .venv
│   ├── deliverables/<판>-<YYYYMMDD>/
│   └── scratch/                     임시(7일)
├── labs/_adhoc/<YYYYMMDD>-<슬러그>/   저장소 없는 일회성 작업
└── records/
    ├── policy/                     작업공간 규칙과 관리 설정 제안
    ├── <저장소>/                   저장소별 기록·검토·인계·스냅숏
    └── handoffs/                   여러 저장소에 걸친 인계
```

## 운영 규칙의 이유

| 규칙 | 이유 |
| --- | --- |
| 세션은 작업 루트에서만 연다 | 하위 폴더에서 열면 루트 지침 import를 묻고, 세션의 쓰기 범위·설정 기준이 달라진다([F11](../docs/FINDINGS.md)) |
| 시작 때 대상 저장소의 지침을 직접 연다 | 하위 폴더의 `CLAUDE.md`·`AGENTS.md`는 시작 때 읽히지 않는다 |
| 쓰기는 대상 저장소와 그 labs·records만 | 샌드박스는 작업 루트 전체 쓰기를 허용한다. 다른 저장소를 건드리지 않는 것은 규칙으로 지킨다 |
| 저장소 안에 `.claude/`·`.mcp.json`을 두지 않는다 | hook·MCP 서버는 샌드박스 밖에서 실행된다([F10](../docs/FINDINGS.md)) |
| `cd` 뒤 기본형 `git`만, `git -c` 금지 | 권한 규칙은 접두 매칭이다([F1](../docs/FINDINGS.md)) |
| 모델 볼륨 쓰기 세션은 끝나면 종료 | 쓰기 권한이 열린 세션을 다른 작업에 이어 쓰지 않는다 |
| `records/`는 쓰고 나면 고치지 않는다 | 당시 사실을 보존한다. 정책 문서만 날짜와 이유를 남기고 개정한다 |

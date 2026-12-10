# agent-workspace-hardening — 에이전트 작업 규칙

개인 Mac에서 코딩 에이전트(Claude Code·Codex)를 돌리는 작업공간의 관리 설정·hook·운영 규칙과 그 시험 기록을 공개하는 저장소다.

## 정본과 구성

- 관리 설정 예시: `managed-settings/managed-settings.example.json`. 실제 설치본에서 일반화한 것이며, 바꾼 점은 `managed-settings/README.md`에 적는다.
- hook: `hooks/git-guard.sh`와 시험 `hooks/git-guard.test.sh`. hook을 고치면 시험을 돌리고 `hooks/git-guard.test-result.md`를 새 결과로 바꾼다.
- 관찰과 판 이력: `docs/FINDINGS.md`, `docs/HISTORY.md`. 관찰은 시험한 날짜·판과 함께 적고, 하지 않은 시험은 "확인하지 못한 것"에 둔다.
- 작업 루트 지침 템플릿: `workspace/*.template.md`. 파일 이름을 `AGENTS.md`·`CLAUDE.md`로 바꾸지 않는다(이 저장소 안에서 지침으로 읽힌다).

## 검증 명령

```bash
/bin/sh hooks/git-guard.test.sh
```
```bash
python3 -I -m json.tool managed-settings/managed-settings.example.json > /dev/null && echo json-ok
```
```bash
python3 -I -m unittest discover -s tests
```
- `seatbelt/agent.sb.example`은 `seatbelt/make_profile.py`로 만든다(단위 시험이 바이트 대조). 손으로 고치지 않는다.

## 지킬 것

- 공개 저장소다. 개인 경로(`/Users/<이름>`), 사용자 이름, 공유 볼륨 이름, 토큰 이름·만료일, 이메일을 넣지 않는다. 자리표시는 `/Users/YOU`.
- hook 시험 문자열(위험한 git 명령)이 든 셸 명령은 설치된 git-guard가 막는다. 그런 문자열을 고칠 때는 Edit·Write 도구를 쓴다. hook을 끄거나 우회하지 않는다.
- 커밋 작성자는 GitHub noreply 주소로 한다.

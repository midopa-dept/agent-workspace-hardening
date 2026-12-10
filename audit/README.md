# 교차 모델 감사 장부

만든 에이전트가 "끝났다"고 말하는 것만으로는 끝이 아니다. 지정한 일감은 다른 회사 모델(이 기록에서는 Gemini)이 감사하고, 그 판정이 PASS여야 닫힌다. 맥락을 나누지 않은, 다른 모델의 눈이 같은 모델끼리의 같은 실수를 줄인다는 판단이다.

`ledger.py`는 운영 중인 도구의 **규칙만** 새로 짠 작은 판이다. 코드는 옮기지 않았다. 표준 라이브러리만 쓰고, Python 3.11 이상이 필요하다.

## 규칙

- 판정 하나에 파일 하나를 git에 둔다: `audits/<단위>-<ID>-<YYYYMMDD-HHMM>.toml`. 판정은 REQUIRED(감사 대상 지정), HOLD(보류), PASS 셋이다. `at`은 `YYYY-MM-DD HH:MM`이어야 한다.
- **믿는 파일**의 조건은 둘이다. 둘 다 맞아야 한다.
  1. 그 파일을 건드린 커밋 **모두**(HEAD와 origin/main, `--full-history`)가 git이 읽는 진짜 꼬리말 `Auditor: <auditor-id>`를 가졌다. 메시지 가운데 한 줄은 꼬리말이 아니다.
  2. 작업 트리 내용이 HEAD에서 그 파일을 마지막으로 바꾼 커밋의 내용과 바이트 단위로 같다.
- 일감의 지금 판정은 파일을 `at` 순서로 읽어 정한다.
  - HOLD는 믿든 안 믿든 HOLD로 만든다.
  - git이 이미 추적하는데 믿을 수 없는 파일(작업 트리에서 고침, 꼬리말 없이 다시 커밋함)도 HOLD로 만든다. 장부가 변조됐으니 닫힌 쪽으로 실패한다.
  - 믿는 PASS는 PASS로 만든다.
  - 믿는 REQUIRED는 REQUIRED로 만든다. 다만 HOLD를 바꾸지는 못한다.
  - 추적되지 않은, 믿을 수 없는 PASS·REQUIRED는 무시한다. 그래서 HOLD를 덮지 못한다.
- 깨진 파일(TOML 오류, 이름과 다른 칸, 잘못된 `at`)이 있으면 `list`·`check`는 종료 코드 2로 멈춘다.
- 면제는 사람만 한다. 사람이 관리하는 파일(기본 `audits/EXEMPTIONS`)에 `<단위> <ID> 까닭` 줄로 적는다. 이 파일은 어느 에이전트의 쓰기 자리에도 두지 않는다.
- `check <단위> <ID>`의 종료 코드
  - 0: 믿는 PASS, 면제, 또는 판정 파일이 없음(감사 대상이 아님)
  - 1: HOLD, REQUIRED, 또는 `--required`를 줬는데 판정 파일이 없음
  - 2: 장부가 깨짐
  - 현황판이나 CI는 감사가 꼭 필요한 일감에 `--required`를 붙여, 이 값으로 "끝"을 막는다.

## 꼬리말은 서명이 아니다

`Auditor: …`는 평문이다. 커밋할 수 있는 누구나 일부러 써넣을 수 있다. 장부가 하는 일은 그것을 git 이력에 남는 의도된 행동으로 만드는 것뿐이다. 실수나 지나가는 고침으로는 PASS가 생기지 않게 한다. 위조를 막는 것은 다음 둘이다.

- 누가 그 저장소에 push할 수 있느냐: 서버 권한, 감사 파일만 받는 원격, 격리 밖 중계(../broker/)
- 사람이 이력을 주기적으로 보는 것

```bash
python3 ledger.py require team W-1 --reason "평가 결과가 공개로 나간다"
python3 ledger.py hold    team W-1 --reason "표본이 바뀌었다" --evidence results/run-3.md
python3 ledger.py list
python3 ledger.py --auditor-id <auditor-id> check --required team W-1
```

## 운영에서 본 것(2026-12-10)

- 운영 중인 도구를 감사관이 처음 감사했을 때, 코드 빈틈 7개가 나왔다(판정 HOLD). 설계가 미리 인정한 한계는 1개(꼬리말을 일부러 써넣는 것)였다.
- 이 장부의 규칙은 그 가운데 둘에서 나왔다.
  - 처음 추가한 커밋만 보던 꼬리말 검사(`--diff-filter=A`): 이미 있던 REQUIRED·HOLD 파일의 판정만 PASS로 바꾸면 꼬리말 없이 통과했다.
  - 세지 않는 PASS·REQUIRED가 기존 HOLD를 덮었다.
- 이 공개판을 교차 감사했을 때도 같은 꼴의 빈틈이 다시 나왔다(첫 초안이 처음 추가한 커밋만 봤다). 지금 판은 위 규칙과 회귀 시험(`tests/test_parts.py`의 `LedgerTest`)으로 막는다.

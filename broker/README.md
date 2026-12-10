# 바깥 중계(broker)

격리된 에이전트(../seatbelt/)는 알림 봇 토큰이나 git 토큰을 읽을 수 없다. 읽게 하면 안 된다. 그런데 감사관은 감사 파일을 올리고 사람에게 보류를 바로 알려야 한다. 그래서 에이전트는 요청 파일만 쓰고, 격리 밖에서 도는 중계가 정해진 동사 셋만 한다.

| 동사 | 중계가 하는 일 |
|---|---|
| `notify` | 알림 명령을 부른다 |
| `notify-force` | 알림 명령을 `--force`로 부른다. 한 시간 6번까지 |
| `audit-push` | `audits/<이름>.toml` 파일만, 중계 전용 사본에 복사해 커밋(꼬리말 포함)하고 push |

중계가 빠져나가는 길이 되지 않게 지키는 것은 다음과 같다(단위 시험 `tests/test_parts.py`).

- 읽고 쓰는 경로 어디에도 심볼릭 링크가 있으면 거부한다. 경로를 `/`부터 한 칸씩 `O_NOFOLLOW`(폴더는 `O_DIRECTORY`)로 연다. 그래서 검사와 열기 사이에 링크를 바꿔 끼우는 길(TOCTOU)도 막힌다. 에이전트가 감사 폴더나 요청 폴더를 링크로 바꿔, 자기가 못 읽는 파일을 중계에게 올리게 하거나 결과를 딴 곳에 쓰게 하는 길을 막는다(F25).
- 중계 전용 사본(clone)과 그 `audits/`도 쓰기 전에 링크 여부를 보고, 파일은 `O_NOFOLLOW`로 쓴다. 시작할 때 요청 폴더가 링크면 `done/`을 만들기 전에 멈춘다.
- 일반 파일만 받는다. `O_NONBLOCK`으로 열고 곧바로 일반 파일인지 보므로, 쓰는 쪽이 없는 FIFO로 중계를 멈출 수 없다. 크기 상한, NUL 바이트 거부를 두고, 이름 꼴은 끝까지 맞아야 한다(`fullmatch`, 끝의 줄바꿈 거부).
- 경로는 링크 없는 실제 경로로 넘긴다(macOS의 `/tmp`·`/var`는 링크다).
- 커밋은 에이전트가 쓸 수 없는 전용 사본에서 한다. 훅은 끈다(`core.hooksPath=/dev/null`). 환경은 고정이다. 에이전트의 작업 트리와 `.git`은 건드리지 않는다.
- 모르는 동사와 덧붙은 칸은 거부한다. 실행기(부모)가 사라지면 중계도 끝난다.

```bash
python3 broker.py --parent $$ --spool /path/to/scratch/agent-requests --repo /path/to/workspace \
  --clone /path/to/broker-clone --remote-prefix https://git.example.org/team/ --notify /opt/agent-tools/bin/notify \
  --trailer "Auditor: <auditor-id>"
```

에이전트 쪽에서는 요청 파일을 `<id>.json`으로 쓰고(임시 이름으로 쓴 뒤 rename), `<id>.result`를 기다린다.

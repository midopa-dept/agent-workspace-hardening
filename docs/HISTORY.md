# 판 변경 이력

관리 설정은 시험에서 빈틈이 나올 때마다 판을 올렸다. 지금 판은 v9h이고, [managed-settings.example.json](../managed-settings/managed-settings.example.json)은 v9h를 일반화한 것이다(바꾼 점은 [managed-settings/README.md](../managed-settings/README.md)). F 번호는 [FINDINGS.md](FINDINGS.md)의 항목이다.

| 판 | 바꾼 것 | 계기 |
| --- | --- | --- |
| v5 | 시험 기준판. 샌드박스 켬·탈출 금지, 관리 규칙만 허용, 홈 민감 폴더·보관 볼륨 읽기·쓰기 거부, 도메인 허용 목록, git·gh allow/ask/deny, 관리 hook·MCP만, 에이전트 전용 `GH_CONFIG_DIR`·`GIT_CONFIG_GLOBAL`, 자동 기억 폴더 고정 | 20단계 적용 시험 계획 |
| v6 | `Read(~/.config/gh-agent/**)` deny 제거. `allowedDomains`에 `*.hf.co` | push 실패(F6), HF CDN 차단(F8) |
| v6-gh | `sandbox.excludedCommands: ["gh *"]` | 샌드박스 안 gh TLS 오류(F7) |
| v7 | git deny·ask 전부에 `Bash(git -C * …)` 변형 | `-C` 형태로 deny 전부 우회(F1) |
| v8 | 홈 개인 폴더 7개를 denyWrite에도 | cwd 자동 쓰기 허용(F5) |
| v9 | 끝이 아닌 자리의 `:*`를 쓴 죽은 규칙을 `:**`·`:* *`로, 옵션이 앞인 `-d` 삭제, 인자 없는 `-C` 형 ask | 죽은 규칙 경고와 순서 빈틈(F2, F3) |
| v9h | v9 + PreToolUse(Bash) [git-guard hook](../hooks/), `onFailure: "block"` | 권한 규칙이 못 막는 `sh -c`·`git -c`·절대 경로·치환 형태(F4) |

## 함께 바꾼 운영 규칙

- 작업 지침의 git 문장: "`git -C`를 쓴다" → "`cd` 뒤 기본형 `git`, `git -c` 금지"(v7과 함께, F1).
- 세션은 작업 루트에서만 연다, `/cd` 금지(F11).
- 에이전트 push는 `git push`/`git push origin <브랜치>`, upstream 설정 없음(F9).
- 저장소 안에 `.claude/`·`.mcp.json`을 두지 않는다(F10).

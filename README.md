English · [한국어 (Korean)](README.ko.md)

# agent-workspace-hardening

Settings and test records for narrowing what coding agents (Claude Code, Codex) can reach when they work with a shell on a personal Mac. This is a generalized copy of the macOS managed settings, PreToolUse hook, and workspace rules actually in use, together with what was tested at each step, where it broke, and what fixed it.

The core of the repository is not the settings themselves but the record of **where permission rules did not behave as expected**, found by testing ([docs/FINDINGS.md](docs/FINDINGS.md)). For example:

- A single form, `git -C <path> push --force`, bypassed every git deny rule (F1).
- `:*` in the middle of a pattern is not a wildcard, so the rule blocked nothing (F2).
- The session's working directory is automatically writable, so a folder that was only read-denied could be written to (F5).
- A `Read(…)` deny also applied to sandbox reads and broke `git push` (F6).

> The detailed documents are written in Korean. The tables below link to them.

**Third edition (2026-12-11)**: locking chat bots in an agent-terminal manager to read-only, and widening a confined auditor's write boundary to a whole workspace folder with a re-deny block inside it. It records that a bot folder's project settings merge with the managed layer (F32), that path-based rules can be bypassed by renaming an ancestor folder or hard-linking (F36; static reasoning, with the fixes checked only by syntax and a synthetic install-time test), that a mid-pattern wildcard rule (`git * push *`) was actually enforced (F38), and that a self-test left empty `.env` files in a sandbox that allowed creating but not deleting (F37). It also notes what a cross-vendor advisory and a separate reviewer instance each found, round by round (F41). Renaming or moving a bot's folder to escape its lock was measured after install in one bot and was blocked; the other two bots could not be measured (F39).

**Fourth edition (2026-12-12)**: there is no Metal GPU inside the Claude Code session sandbox (F43). Instead of widening the sandbox, an out-of-sandbox wrapper re-confines **one** GPU training job in its own `deny default` Seatbelt profile. The edition records where the wrapper's own work on the session's behalf (walking paths, starting and stopping processes) became a new hole (F44); a health check that passed on a precompiled kernel while the real training step failed in JIT compilation (F45); and a first fix that opened writes to a shared cache along the error's path and was withdrawn, because, in this test environment, the failure was traced to a single sandbox extension token that the job must issue to Apple's Metal compiler XPC service (F46; judged from the denial log and the JIT result measured after install). It also notes a new observation: inside the session sandbox, a Bash command could read a same-user parent process's arguments and environment (`kern.procargs2`) (F47; only the size was checked, the contents were not read), and two install gates that stopped plus a diagnostic tool that missed denials (F48).

## What it tries to contain

The agent runs a shell as the same user account as the person. It can misread an instruction, or follow instructions planted in a file or web page it reads (prompt injection). This setup tries to limit the damage in that case.

| Risk | Control |
| --- | --- |
| Reading personal files and keys, damaging other volumes | Sandbox filesystem deny (read and write), permission Read/Edit deny, no searching `~`, `/`, or `/Volumes` |
| Sending data out | Sandbox network domain allowlist (Bash subprocesses) |
| Irreversible git operations (force push, remote deletion, `reset --hard`, `clean`, …) | Permission deny/ask (plain form + `git -C` form) → [git-guard hook](hooks/) (inspects the whole command) → GitHub branch protection and token scope |
| Hooks or MCP servers planted in a repository running outside the sandbox in the next session | Only managed hooks and MCP servers allowed; writes to `.claude/` and `.mcp.json` inside repositories denied |
| Using the person's GitHub credentials | Agent-only gh and git configuration with a narrowly scoped token ([docs/GITHUB-AGENT-AUTH.md](docs/GITHUB-AGENT-AUTH.md)) |
| The agent lifting its own restrictions | Managed settings (root-owned), bypass-permissions mode disabled, no sandbox escape, shell startup files and agent config folders write-denied |

Permission rules and the hook stop the forms an agent normally uses. They cannot fully confine a program running with the same user privileges. The last line of defense for irreversible actions is therefore GitHub-side settings and token scope.

## Contents

| Path | Contents |
| --- | --- |
| [managed-settings/](managed-settings/) | Example managed settings (JSON), what each part does, and how it differs from the installed copy |
| [hooks/](hooks/) | git-guard PreToolUse hook, test script (70 cases), test results |
| [workspace/](workspace/) | Workspace layout (work, model, and archive volumes; repos, labs, records) and templates for the workspace root instructions |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Second edition: one person, several Claude Code sessions and a model from another vendor (Gemini, through the Antigravity CLI `agy`) as director and auditor; layers, who writes what, principles. Third edition: read-only layout for chat bots; widening a write boundary by re-denying after the allow. Fourth edition: a wrapper that opens the GPU to one job only, with its own Seatbelt profile (in Korean) |
| [seatbelt/](seatbelt/) | Seatbelt profile generator for a second agent CLI (built from the managed settings denyRead), example profile, self-test with a canary file, example launcher |
| [broker/](broker/) | Out-of-sandbox broker that only notifies and pushes audit files for the confined agent |
| [audit/](audit/) | Cross-model audit ledger (REQUIRED/HOLD/PASS; a PASS counts only if committed with the auditor trailer) |
| [tests/](tests/) | Unit tests for the generator, broker and ledger (standard library) |
| [docs/FINDINGS.md](docs/FINDINGS.md) | Behaviors found by testing and operation (F1–F48) and what could not be confirmed (including what the third and fourth editions could not measure) |
| [docs/HISTORY.md](docs/HISTORY.md) | What changed from managed settings v5 to v9h to the installed v12.137 (managed settings at v12.136 and the GPU job wrapper at v12.137, installed 2026-12-12; bot settings unchanged at v12.135) (including the out-of-sandbox wrappers and the one-line human install), and why |
| [docs/TEST-PLAN.md](docs/TEST-PLAN.md) | A 23-step test for a person to follow after installing, and how to roll back |
| [docs/GITHUB-AGENT-AUTH.md](docs/GITHUB-AGENT-AUTH.md) | Separating human and agent GitHub credentials; steps for publishing a repository that has no remote |

## How to use

1. Read [managed-settings/README.md](managed-settings/README.md) and adapt the example paths to your setup. `/Users/YOU` must be replaced.
2. Set up agent-only credentials first, following [docs/GITHUB-AGENT-AUTH.md](docs/GITHUB-AGENT-AUTH.md).
3. Install the hook and managed settings with steps 0–1 of [docs/TEST-PLAN.md](docs/TEST-PLAN.md), then follow the step 2 tests. Read the startup warnings.
4. Put the templates from [workspace/](workspace/) in your workspace root.

## Test environment and limits

- Second edition (2026-12): a second agent CLI runs inside an outer Seatbelt profile; its "Auto" mode nests its own sandbox-exec and fails with rc 71 (F22), and it reads its login token from the keychain, so the keychain cannot be closed (F23). Unit tests: `python3 -I -m unittest discover -s tests` (Python 3.11+); the Seatbelt self-test runs on macOS.
- Third edition (2026-12-11): F30–F42 come from Claude Code 2.1.332 and Codex 0.175.0. Not all of them are direct measurements: F36 mixes static reasoning (renaming an ancestor escapes path rules), a syntax-only check (`file-link` is a known operation name), and a synthetic install-time test whose per-case output was not kept (inferred from the suite's overall pass). v12.134 and v12.135 were installed on 2026-12-11; their in-bot results (rename/move bypass probes in one bot, `computer` verb denial in all three) were measured after install, and the bots that could not be measured are named in F39.
- Fourth edition (2026-12-12): F43–F48 come from macOS 26.2 on Apple Silicon, Claude Code 2.1.332 and MLX 0.32.4, combining pre-install review, install-time tests (including the two that stopped the install) and measurements after v12.136 and v12.137 were installed; each item states which. F46's remaining risks (whether the job could consume its own extension token, or hand the token to another sandboxed process) and F47's reach (which processes, which check handles it) were not measured. The wrapper's code is not included; only a description and rule fragments are.
- The installed copy is now v12.137 (managed settings v12.136, GPU job wrapper v12.137, bot settings v12.135), but the example JSON is still a generalization of v9h (the wrapper structure is only described in [HISTORY](docs/HISTORY.md), in Korean). F1–F12 date from 2026-11-01; F13–F21 are observations from running the setup between 11-09 and 12-02.
- 2026-11-01, macOS 26.2 (Apple Silicon), Claude Code 2.1.309, gh 2.103.3, git 2.56.0 (Homebrew). The observations hold for these versions. Claude Code's permission and sandbox behavior may change between versions.
- In-session blocking tests for v9h were not recorded separately. There are the local hook tests (70/70) and an observation that the hook actually blocked a command in the session that prepared this repository (see "확인하지 못한 것" in FINDINGS).
- Claude Code managed settings do not apply to Codex. In this setup Codex runs in a sandbox with networking off and does not push.

## Related repositories

- [cairn-harness](https://github.com/midopa-dept/cairn-harness): authority, task state, verification, and acceptance contracts for projects where agents change code over long periods. This repository covers "what an agent can reach"; Cairn covers "when an agent may say the work is done."
- [education-harness](https://github.com/midopa-dept/education-harness): rules learned while producing course material the same way.

## Related write-ups

These are in Korean.

- [Blog: the least-privilege fence built while handing an AI agent a terminal](https://midopa-dept.github.io/posts/agent-workspace-hardening/): an explainer of this repository's four layers of defense and where the permission rules were breached, as measured.
- [Blog: three tricks behind an AI's "all fixed", and locking the scoresheet with a PreToolUse hook](https://midopa-dept.github.io/posts/ai-coding-pretooluse-hook/) ([video](https://youtu.be/lvXCOVH92Dk)): background on the PreToolUse hook used here.

## License

[MIT License](LICENSE).

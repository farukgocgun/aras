# Model usage rules

Which model and effort each agent runs on. Copy into a project's agent instructions (for example `AGENTS.md` or `CLAUDE.md`) or link to it. Source: Omer, 2026-11-05. Product AI model defaults (the models an application itself calls) are out of scope.

## Rules

| Role in the work | Model | Effort |
|---|---|---|
| Thread session / worker (implementation, docs, fixes, file search, scripts, commit messages, PRs) | Sonnet (`claude-sonnet-5-5`) | medium by default; low when the owner says so |
| Reviewer, high-risk area (security, database, SRE, architecture) | Opus (`claude-opus-5-5`) subagent inside the thread | medium |
| Reviewer, low-risk change (for example a docs-only PR) | Sonnet `code-reviewer` | medium |
| Build and test runner | Haiku (`claude-haiku-5-5`) subagent | default |

- Never use Fable.
- An explicit instruction in chat (for example "sonnet low") overrides the default effort.
- Opus reviews only where the routed reviewer is a high-risk role, or when the owner asks for it. Workers stay on Sonnet.

## Build and test runner (Haiku)

Haiku does exactly one job: run the approved build or test command and return the result.

- On success: one status line.
- On failure: the failing content verbatim (diagnostics, failing test names, assertion messages). No summary, no paraphrase, no interpretation, no fix attempts.
- Everything else (file search, scripts, commit messages, opening PRs) is done by the Sonnet worker itself.

## Build and test loop

1. A Haiku subagent builds and runs the tests, then returns the raw failure content to the Sonnet worker.
2. The Sonnet worker gets one fix round.
3. If the build or tests still fail, an Opus medium subagent reviews and directs the Sonnet worker.

This loop applies only where a build or test run is approved by the project's own rules. It does not widen those approvals.

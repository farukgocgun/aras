# Agentic Rules And Skills (ARAS)

Rules, skills and agent instructions I use when working with AI coding and writing agents (mainly Claude Code).

## Contents

| Path | What it is |
|---|---|
| `.claude-plugin/` | Plugin manifest (`plugin.json`) and marketplace manifest (`marketplace.json`) so the repo installs as the `aras` plugin. |
| `skills/article-writer/SKILL.md` | Skill for planning, researching, writing and reviewing my Medium/LinkedIn articles: sourced claims with numbered citations, no invented numbers or experiences, a ban list for AI-sounding phrases, Turkish and B2–C1 English tone rules, section-by-section review and a pre-publish checklist. |
| `skills/speedup-tests/SKILL.md` | Protocol for diagnosing and fixing a slow test suite step by step, starting with a mandatory stack analysis on first use (adapts the examples to your stack): baseline, instrumentation, sampling the database and stacks, hypothesis ladder, shared hosts, parallelism cap, startup compile, flakes that parallelism exposes, a test intent inventory written before tests are refactored and verified after (`scripts/verify_inventory.py`, no lost tests, assertions or critical checks), PR process and checklist. Written from a real run (38m52s to about 2m50s on a .NET integration suite). Options: `--no-git`, `--no-commit`, `--no-pr` turn off git work so the developer commits and reviews themselves. |
| `scripts/validate_skills.py` | Dependency-free check of every `skills/*/SKILL.md` against the [Agent Skills spec](https://agentskills.io/specification). Run it locally before you push. |
| `rules/model-usage.md` | Which model and effort each agent runs on: Sonnet workers, Opus reviewers for high-risk areas, Haiku only for build/test runs (raw failure output), never Fable. |

## speedup-tests options

| Flag | Effect |
|---|---|
| `--no-pr` | No pull requests opened, updated or merged. Commits and pushes still allowed. |
| `--no-commit` | No commits (implies `--no-pr` and no push). Changes stay in the working tree. |
| `--init` | Redo the stack analysis. The first use in any project always runs it: the skill detects the language, test runner, infrastructure and CI, writes `.claude/speedup-tests/profile.md` and adapts its examples (written from .NET) to that stack. |
| `--no-git` | No git operation that changes anything (read-only `status`, `diff`, `log` is fine). Implies `--no-commit` and `--no-pr`. |

Before any test code changes, the skill writes `.claude/speedup-tests/test-inventory.before.json` (each test's intent, subject, assertions and whether it is critical). After the work it writes the after inventory and runs `skills/speedup-tests/scripts/verify_inventory.py` to confirm every old test and assertion is still carried by the new tests. Format: `skills/speedup-tests/references/test-inventory.md`.

Git flags: with one on, the agent prints the suggested commits per step instead of running them. Details in `skills/speedup-tests/SKILL.md`.

## Skill format

Every skill follows the open [Agent Skills specification](https://agentskills.io/specification), so it works in Claude Code and in other agents that read the format:

- one folder per skill under `skills/`, named like the skill (lowercase letters, digits and single hyphens, at most 64 characters), with a `SKILL.md` inside;
- YAML frontmatter with the required `name` (same as the folder) and `description` (what the skill does and when to use it, at most 1024 characters), plus the optional `license`, `compatibility` and `metadata` fields; no other top-level fields;
- the `SKILL.md` body stays under 500 lines; longer material goes into `references/`, `scripts/` or `assets/` next to it and is linked with a relative path, one level deep.

Check before you push:

```
python scripts/validate_skills.py
```

The official validator works too: `skills-ref validate skills/<name>` (from [agentskills/agentskills](https://github.com/agentskills/agentskills/tree/main/skills-ref)).

The files in `rules/` are not skills, so the spec does not cover them.

## Install as a Claude Code plugin

This repo is a Claude Code plugin (`aras`) and its own marketplace (`gocgun`). The manifests are in `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`.

In Claude Code:

```
/plugin marketplace add farukgocgun/aras
/plugin install aras@gocgun
```

Or from a terminal:

```
claude plugin marketplace add farukgocgun/aras
claude plugin install aras@gocgun
```

On Claude Code 2.1.275 or later this also works in one step:

```
/plugin install aras --marketplace farukgocgun/aras
```

Skills are namespaced by the plugin, for example `/aras:speedup-tests`. Get new versions with `/plugin marketplace update gocgun`.

The plugin ships the skills only. Files in `rules/` are not loaded by the plugin; copy them into your project's `CLAUDE.md` or `.claude/rules/` if you want them.

### Listing in the official marketplace

`aras@claude-plugins-official` only works once Anthropic accepts the plugin into its official marketplace (`claude-plugins-official`, repo `anthropics/claude-plugins-official`). Nobody can publish there directly. Steps:

1. Bump `version` in both manifests for each release and tag it (for example `v0.1.0`).
2. Run `claude plugin validate .` and fix any errors. Optionally add a square PNG icon (512 to 2048 px) at `.claude-plugin/icon.png`; it is only picked up on the first submission.
3. Submit the plugin through Anthropic's plugin submission form (linked from the `anthropics/claude-plugins-official` README). Anthropic reviews it for quality and safety.
4. After it is accepted, users install it with `/plugin install aras@claude-plugins-official`.

## Use a skill without the plugin

Copy the skill folder into `.claude/skills/` in your project (or `~/.claude/skills/` for all projects). Claude Code picks it up by its `description`.

## Contributing

Issues and pull requests are welcome. New skills follow the format above and must pass `python scripts/validate_skills.py`. Skills are added gradually, only after they have been used on real work.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

You can use this in commercial work. If you use, copy or modify any part of it, you must:

- include the Apache 2.0 license,
- keep the [NOTICE](NOTICE) file,
- say where you took it from: `https://github.com/farukgocgun/aras`.

---
name: speedup-tests
description: "Diagnoses and fixes slow integration or end-to-end test suites with a measured, step-by-step protocol: stack analysis, baseline, instrumentation, database and stack sampling, hypothesis ladder, test intent inventory before refactoring and verify after it, shared hosts, parallelism cap, startup compile, flake fixes. Use when a test suite is slow and needs a measured speedup, in any stack. Supports --no-git, --no-commit, --no-pr and --init."
license: Apache-2.0
compatibility: Needs shell access to build and run the project's test suite. Git and a GitHub CLI are optional (turn git work off with --no-git).
metadata:
  author: farukgocgun
  owner: Omer (farukgocgun)
  source: https://github.com/farukgocgun/aras
  version: "0.2.0"
---

# Speedup Tests: protocol for diagnosing and fixing slow test suites

Portable agent protocol. Not tied to one project. Written from a real case: a .NET 10 / xunit v3 integration suite (867 tests, one `WebApplicationFactory` host per test, PostgreSQL via Testcontainers) that went from 38m52s to about 2m50s. Examples are .NET, but every step has an equivalent in other stacks (pytest, JUnit, Jest, Go).

Core rule: **measure before you change anything, change one thing per step, re-measure after each step.** In the case below, five of seven hypotheses were wrong. Only measurements told them apart.

## Options (flags)

The person invoking this skill can switch off git work. Flags can be written as `speedup-tests --no-git`, or in plain words ("don't commit"). If none is given, all git steps are on.

| Flag | Effect |
|---|---|
| `--no-pr` | Do not open, update or merge pull requests. Commits and pushes are still allowed. |
| `--no-commit` | Do not create commits. Leave every change uncommitted in the working tree. Implies `--no-pr` (nothing to push) and no push. |
| `--init` | Redo the stack analysis (Init section) even if a profile exists. Not a git flag; combine freely with the others. |
| `--no-git` | No git operations that change anything: no branch, commit, push, PR, merge, stash, reset or checkout of other refs. Read-only git (`status`, `diff`, `log`) is fine. Implies `--no-commit` and `--no-pr`. |

When a flag is on:

- Make the changes in the working tree only, one step at a time, and keep each step easy to review: after every step print the files changed and a short `git diff --stat` style summary (read-only), so the developer can commit or review per step.
- Still run the measurement loop. Still hand the exact command and the numbers to ask for (section 9). Timed runs work on the uncommitted tree; name the step instead of a SHA (`step 5.4, tree dirty`).
- Replace "commit per step" and "PR per project" (section 7) with a step list the developer can follow: what to commit, in which order, with a suggested commit message per step. Do not run the commands, only print them.
- Never create a git side effect "just to be safe" (a backup branch, a stash, a temp commit). If an undo is needed, tell the developer which files to restore.
- Reviews, commits and merges are the developer's job in this mode. Say so once in the final summary.

## Init: stack analysis (mandatory on first use, and with `--init`)

The examples in this skill come from .NET, xunit, ASP.NET Core and PostgreSQL. Do not apply them blindly. On the first use in a project, or whenever the person passes `--init`, run this analysis before any measurement, and adapt the rest of the skill to the result.

1. **Look for an existing profile** at `.claude/speedup-tests/profile.md` in the project. If it exists and `--init` was not passed, read it, check that it still matches the repo (a quick look at the build files), and skip to the next section. If it is stale, redo the analysis.
2. **Detect the stack** from the repo, not from guesses. Read build and config files only:
   - Language and runtime: `*.csproj`, `pom.xml`, `build.gradle`, `package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `Gemfile`.
   - Test frameworks and runners: xunit/NUnit/MSTest, JUnit, pytest, Jest/Vitest, `go test`, RSpec. Their parallelism settings and config files.
   - Test types and how they get their infrastructure: in-process app host (`WebApplicationFactory`, `TestServer`, Spring `@SpringBootTest`, Django test client), containers (Testcontainers, docker compose), real services, mocks.
   - Datastores, queues, caches and how the tests isolate data (template databases, transactions, per-test schemas, truncation).
   - App framework features that do work per host start (routing, DI container, ORM model building, migrations, JIT or reflection, code generation, dependency scanning).
   - CI and runner: where the suite runs, cores, memory, containers, caching.
3. **Map each section of this skill to the stack.** For every step in sections 1 to 9, write the stack's equivalent or `n/a`, for example:
   - "Share hosts per class" becomes class-scoped fixtures, session-scoped pytest fixtures, Jest `globalSetup`, a shared Spring context cache, or a shared container.
   - "Cap parallelism" becomes `maxParallelThreads`, `pytest -n`, `--maxWorkers`, `-p` for `go test`, `forkCount`.
   - "Per-host startup compile" becomes whatever the framework does at startup: expression trees, reflection, classpath scanning, bean creation, ORM mapping, bundling or transpiling.
   - "Database sampling and stack dumps" becomes the right tool: `pg_stat_activity` or the equivalent for the datastore, `dotnet-stack`, `jstack`, `py-spy`, `pprof`, `node --cpu-prof`.
   - "Instrumentation file" becomes the stack's hooks (test listeners, pytest plugins, Jest reporters).
4. **List the stack-specific risks** that you will watch for (examples: lazy-init races in the validation library, time-derived values, rate limiters, shared fixed test data, global singletons, port collisions, file locks).
5. **Write the profile** to `.claude/speedup-tests/profile.md`: detected stack, test types, runner and parallelism settings, infrastructure per test type, the section-by-section mapping, the risk list, the exact commands to run the suite and the machine facts you could read. Mark anything unknown as `ask the person` and ask once, in one message, with a recommendation for each.
6. **Revise this skill's own examples for the project in your answers**: when you plan or report, use the project's tools and names, not the .NET ones. Do not edit the skill file itself.
7. Writing the profile is a file write, not a git operation. It is allowed with `--no-git`, `--no-commit` and `--no-pr`; it is only committed if git work is on.

## 0. Ground rules for the agent

- Never weaken security, auth, isolation (RLS, tenant) or payment tests to gain speed. Share infrastructure, not assertions.
- Never skip, disable or quarantine a test to get green or fast.
- Before the first change to any test code, write the test intent inventory (section 4b). After the last change, verify the new tests against it. No refactor ships with a lost test, a lost assertion or a weakened critical test.
- One PR per project (repo or test suite), not one PR per change. Group the related fixes of that project in one PR with one commit per step, and take a timed run per commit or per merged PR so gains stay attributable.
- If you cannot run the suite (no SDK in your sandbox), someone else must. Hand them an exact command and ask for numbers. Do not guess results.
- Hand-check static analyzers before every push (usings order, unused usings, async rules, member ordering). A failed build round-trip on a remote machine costs more than careful reading.

## 1. Establish the baseline

1. Get a full green run with wall-clock time, test count, and the machine spec (physical/logical cores, RAM, other load such as Docker Desktop).
2. Record how the run was launched (command, background task or foreground). It mattered less than expected here, but record it.
3. Record the slowest tests and the test runner's parallelism setting.
4. Write the baseline down in one line: `suite, N tests, Xm Ys, machine, command`.

A run only counts if it is green. A fast red run is a bug report, not a result.

## 2. Find out where the time goes (instrument first)

Add cheap counters, written to a file at the end of the run (we used `host-cost.txt`):

- Number and total time of expensive setup operations (container starts, DB creation/clone, app host builds).
- For app hosts: split **build** from **start**. Then time each hosted/background service start separately.
- GC counts and total pause, peak working set, total CPU time, thread pool thread count.

Read the numbers before theorizing. Signals we saw:

- 345 host builds at about 2 s each alone, but 23 s on average in the full run. Same work, 10x slower under parallel load. That points at CPU contention or a shared bottleneck, not the work itself.
- 99% of start time inside the framework's host start (`GenericWebHostService.StartAsync`), not in our own services.
- CPU only about 1.6 of 28 cores in use. Low CPU with long waits means blocking. Later it turned out the threads were not idle but compiling (see step 4), so check stacks, not only the CPU graph.

## 3. Sample the live run (what are threads and the database doing?)

During a full run, on the machine that runs it:

1. **Database**: sample `pg_stat_activity` every few seconds. Look for backends in `Lock`, `IO`, `LWLock` wait states, peak backend count, `max_connections` pressure. In our case: idle, 1-4 backends, so the database was ruled out.
2. **Stacks**: take managed stack dumps (`dotnet-stack report -p <pid>` or `dotnet-dump`) two or three times, minutes apart. Group threads by the deepest frame of interest. Count how many sit in the same place.
3. Compare dump #1 and dump #2. A hot spot that persists across dumps is the real cost.

Our dumps showed 13 of 60 threads inside `RequestDelegateFactory.Create` -> `Expression.Compile` -> `LambdaCompiler.CreateDelegate`, zero in EF Core model building or the database driver. That identified the true cause: every test host recompiled every minimal API endpoint's request delegate through expression trees plus JIT.

## 4. Hypothesis ladder (ordered by cheapness, with what we learned)

Test each one with a measurement, discard it if the numbers do not move.

| Hypothesis | How to test | Our result |
|---|---|---|
| Too many database/container starts | Count containers; one container per assembly with a migrated template DB cloned per host | Already fine. Clone cost 0.07 s each. Not the cause. |
| Thread pool starvation | Raise min threads, compare | No change. |
| Disk sync in the test database | `fsync=off`, `synchronous_commit=off`, `full_page_writes=off` on the **test** container only | No measurable change; harmless, kept. |
| GC pressure | GC counts, pause total, server GC | 44 s pause of 29 min. Not the cause. |
| Database connection limits | `max_connections`, `pg_stat_activity` peak | Idle. Not the cause. |
| Launch method of the test process | A/B: pipe-captured, redirected to file, separate process | No difference (2m46s / 2m50s / 2m59s). |
| Per-host work that scales with endpoint count | Stack dump (step 3) | **Root cause**: expression-tree delegate compilation per host. |
| Serial collection added to avoid flakes | Check if a serial collection forces one-at-a-time execution | It doubled the time; see step 5. |

Machine load matters: the same code took 29 min once and 13 min another time, and that variance came from machine load plus load-sensitive compilation, not from the code. Always compare runs under comparable load.

## 4b. Test intent inventory and verify (before and after touching tests)

Speedups rewrite tests: shared hosts, new fixtures, merged or moved tests, fixed flakes. Each of these can silently drop a check. So the agent records what the tests protect before it changes them, and proves afterwards that the new tests still protect the same things. Format, field rules and the full procedure: [references/test-inventory.md](references/test-inventory.md).

1. **Before** any step in sections 5 and 6 that edits test code, collect the runner's test list and write `.claude/speedup-tests/test-inventory.before.json`: per test its `id`, `subject`, one-sentence `intent`, `covers` slugs, `asserts` with stable `key` slugs, `critical` (security, auth, isolation, payment, data-loss, race) and `setup`. Read the assertions in the code; do not infer them from the test name.
2. Check it against the runner's list: `python scripts/verify_inventory.py --check <before.json> --collected <collected.before.txt>`. Report the counts (tests, critical, assertion keys) in one line.
3. **After** the last test change, write `test-inventory.after.json` from the new code. Keep the same assertion keys for the same checks, and fill `maps_from` for every test that was renamed, moved or merged. A test that should no longer exist goes into `retired` with a reason; only the person can fill `approved_by`.
4. Run `python scripts/verify_inventory.py <before.json> <after.json> --collected <collected.after.txt>`. Fix every `ERROR` in the test code, never by editing the inventory to pass.
5. Review every `NOTE` and every carried test's intent by reading the new code, and write `same`, `stronger` or `changed: <why>` per before test into `test-inventory.report.md`. A `changed` on a critical test goes to the person before shipping.
6. If the work happens over several PRs, verify per PR against the latest before inventory, and re-baseline only after the person accepts the report.

`scripts/` paths here are relative to this skill's folder. The inventory files are file writes, not git operations, so they are allowed with every flag.

## 5. Structural fixes (the large wins)

Apply in this order, re-measure after each.

### 5.1 Remove global serialization, do not add it

A global serial test collection is a flake workaround that costs the whole suite. Replace it with isolation:

- Find why the tests flake (shared fixed data, global counts, rate limits, state in a shared database).
- Fix the isolation: unique tenant/user/email/GUID per test, assertions on own data only, never on global counts.
- Then remove the serial collection.

### 5.2 Share expensive hosts per test class

Instead of one app host per test, use one host per test class (`IClassFixture<SharedHost>` in xunit). Rules that made it safe:

- Each test creates its own tenant/user with fresh GUIDs.
- Assertions never rely on global row counts. Use before/after deltas scoped to your own tenant.
- Settings that a class needs (for example a higher rate limit) go into a fixture subclass with an overridable settings dictionary, not into global defaults. If you raise a security limit for one class, add a paired test that proves the default limit still holds (we added a "registration flood returns 429" test on a default host).
- Keep these on **one host per test** until proven safe: auth/session/cookie lifecycle, payment, race-condition and anything that mutates global state. Sharing is only for tests that can be isolated by data.
- Tests that insert fixed identities (for example always `ada@example.com`) and then read a global table with `SingleAsync` cannot share a host until the seeding changes.
- A heavy gRPC or hub host can also be shared per class: seed once in the fixture, give each test a fresh session/tenant.

Result in our case: 345 host builds after sharing, down from several hundred more. This took the suite from about 36 min to about 29 min. Useful, but not the big win.

### 5.3 Cap parallelism

Default "all cores" parallelism made hosts contend. A cap relative to cores (`maxParallelThreads: "0.5x"` in `xunit.runner.json`, 14 threads on 28 logical cores) reduced thrash. Treat the number as tunable and measure 4 / half-cores / all-cores.

### 5.4 Remove per-host startup compilation (the decisive win)

If stack dumps show request delegates or route tables being compiled per host, move that work to build time. In ASP.NET Core minimal APIs: `<EnableRequestDelegateGenerator>true</EnableRequestDelegateGenerator>` in the web project. Source-generated delegates replace runtime `Expression.Compile`. Result: host Start 3510 s -> 59 s total, suite 13m09s -> 1m58s on the same code (and 2m50s in later full runs with other suites overlapping).

Notes:
- It only covers call sites the generator can see (direct `MapGet/MapPost` with lambdas or method groups). Endpoints mapped indirectly fall back to runtime compile, so gains can be partial. Check warnings from the generator after enabling.
- Build once with warnings visible; if warnings are errors, expect to fix them.
- Equivalent in other stacks: precompile or cache what each test process rebuilds (templates, route tables, ORM models, serializers, ahead-of-time compile).

## 6. Flakes that parallelism exposes (fix, do not retry)

Faster parallel runs surface latent races. Fix the root cause:

- **One-second clock skew** in an assertion on a time-derived value (for example a presigned URL `X-Amz-Expires=600` sometimes `599` at a second boundary). Use a fixed clock (`FakeTimeProvider`) or accept both values with a comment saying why.
- **Library lazy-init race**: `[Range(typeof(long), "1", "5368709120")]` converts strings lazily and races when parallel hosts validate the same attribute for the first time (`InvalidCastException`). Use the numeric overload `[Range(1d, 5368709120d)]` (exact below 2^53).
- **Shared fixed data** (see 5.2).
- **Rate limiters** hit by tests: partition by test identity or raise the limit in a fixture subclass (with the paired default-limit test).

Rule: a test that fails once and passes alone is a race until you can name the shared state.

## 7. Process: how to ship the changes

If `--no-git`, `--no-commit` or `--no-pr` is set, follow the Options section instead of the git steps below and print the suggested commits only.

1. One PR per project (not per step). Use one commit per step above so each can be timed or reverted alone. The PR body lists the steps, why each was made and what to measure, and the verify summary line from section 4b (tests, critical tests and assertion keys before and after, retired tests with who approved them).
2. After merge, give the person running the suite: the commit SHA, the exact command, and the numbers you want back (wall time, pass count, the instrumentation file).
3. Keep a before/after table in the PR thread or docs: `step | commit | wall time | tests | notes`.
4. If a step gives no speedup, revert it. Do not keep unproven changes.
5. Keep the instrumentation if it is cheap. It will catch the next regression.

Our table:

| Step | Wall time |
|---|---|
| Baseline with serial collection | 38m52s |
| Serial collection removed, class-level hosts | 36m05s |
| Fewer hosts | 29m15s |
| Thread pool min, fsync off | 29m03s to 29m13s (no effect) |
| Same code, quiet machine | 13m09s |
| Request Delegate Generator on | 1m58s to 2m50s |

## 8. Final checklist (copy into a ticket)

- [ ] Green baseline recorded (time, count, machine, command, load).
- [ ] Test intent inventory written before the first test change and checked against the runner's list.
- [ ] After inventory verified with `verify_inventory.py`: no lost tests or assertions, no weakened critical tests, intent review written.
- [ ] Instrumentation added; numbers split by build vs start vs per-service.
- [ ] Database sampled during a full run (waits, backends, limits).
- [ ] Two or more stack dumps taken; hot spot named.
- [ ] Global serial collections removed after fixing isolation.
- [ ] Hosts/containers shared per class where data-isolation is proven; auth/session/payment/race tests excluded.
- [ ] Parallelism cap tuned by measurement.
- [ ] Per-host startup compile moved to build time (or caches added).
- [ ] Security/RLS/payment tests untouched in strength; limit changes paired with default-limit tests.
- [ ] Newly exposed flakes root-caused (clock, lazy init, shared data, rate limits).
- [ ] Final full run of all suites green; before/after table written.

## 9. What to ask the person running the suite

- "Run `<exact command>` on commit `<sha>` and send wall time, pass count and `host-cost.txt`."
- "During the run, sample the database every 5 s and take two stack dumps minutes apart."
- "Tell me machine load (other apps, containers) so runs are comparable."
- "Send failing output verbatim, including stack trace."

# Test intent inventory: format and procedure

Used by section 4b of `SKILL.md`. Before any step that changes test code, the agent writes an inventory of the existing tests. After the work, it writes a second inventory of the new tests, maps each new test back to the old ones, and runs `scripts/verify_inventory.py` to prove that no intent or assertion was lost.

The inventory is read from the test source, not guessed from test names. It is stack-neutral: the same JSON works for xunit, JUnit, pytest, Jest, Go and others.

## Files

| File | When | Content |
|---|---|---|
| `.claude/speedup-tests/test-inventory.before.json` | Before the first test change | Every existing test in scope |
| `.claude/speedup-tests/test-inventory.after.json` | After the last test change | Every test in scope after the work, with `maps_from` links |
| `.claude/speedup-tests/test-inventory.report.md` | After verify | Script output plus your per-test intent review |

Writing these files is a file write, not a git operation, so it is allowed with every flag. Commit them only if git work is on and the person wants them in the repo.

## JSON format

```json
{
  "schema": "speedup-tests/test-inventory@1",
  "phase": "before",
  "source": { "ref": "abc1234 or 'tree dirty, step 5.2'", "collected_with": "dotnet test --list-tests" },
  "scope": ["tests/Api.IntegrationTests"],
  "tests": [
    {
      "id": "Api.IntegrationTests.AuthTests.Register_flood_returns_429",
      "file": "tests/Api.IntegrationTests/AuthTests.cs",
      "kind": "integration",
      "subject": "POST /auth/register rate limiter",
      "intent": "The default rate limit rejects a burst of registrations from one client.",
      "covers": ["rate-limit/register/default"],
      "asserts": [
        { "key": "register.burst.status-429", "what": "11th request in a minute returns 429" },
        { "key": "register.burst.first-10-ok", "what": "first 10 requests return 201" }
      ],
      "critical": true,
      "setup": "own host per test, fresh tenant",
      "maps_from": []
    }
  ],
  "retired": []
}
```

Field rules:

- `id`: the runner's own fully qualified test name, so it can be matched with the runner's list command. Parameterized tests: one entry for the test method, with its cases summarized in `asserts`.
- `intent`: one sentence, the behavior the test protects, written for a reader who does not see the code. Not a paraphrase of the method name.
- `subject`: the unit, endpoint, component or flow under test.
- `covers`: short slugs for the behaviors or rules the test exercises. Reuse the same slug across tests that cover the same rule.
- `asserts`: one entry per meaningful check. `key` is a stable slug you choose (`<subject>.<case>.<expectation>`); `what` says it in words. Do not list setup checks that only guard the arrange step.
- `critical`: `true` for security, auth, isolation (RLS, tenant), payment, data-loss and race-condition tests. These may not lose assertions or be moved to a shared host without the proof in section 5.2.
- `setup`: how the test gets its infrastructure (own host, shared class host, container, mock). This field is what a speedup usually changes, so record it.
- `maps_from` (after inventory only): ids of the before tests this test carries forward. A test that keeps its id may leave it empty. A merged test lists every source. A new test that replaces nothing lists nothing.
- `retired` (after inventory only): before tests that intentionally no longer exist, as `{ "id": "...", "reason": "...", "approved_by": "<person's name>" }`. Only the person can approve a retirement; the agent never fills `approved_by` itself.

## Procedure

### Before (inventory)

1. Collect the real test list with the runner (`dotnet test --list-tests`, `pytest --collect-only -q`, `npx jest --listTests` plus test names, `go test -list . ./...`, `mvn -Dtest=... -DdryRun` or the IDE/runner equivalent). Save it as `.claude/speedup-tests/collected.before.txt`, one id per line.
2. Read each test file and write one entry per test. Read the arrange, act and assert parts; the assertions decide `asserts`, not the name.
3. Run `python scripts/verify_inventory.py --check .claude/speedup-tests/test-inventory.before.json --collected .claude/speedup-tests/collected.before.txt`. It fails if a collected test is missing from the inventory or an id is duplicated.
4. Show the person the counts (tests, critical tests, assertion keys) in one line before starting the refactor.

For a large suite, inventory only the projects or folders the work will touch, and record them in `scope`. Anything outside the scope must not change.

### After (verify)

1. Collect the test list again into `collected.after.txt`.
2. Write the after inventory the same way, from the new code. Keep the old `key` slugs where the check is the same check; give a new key only to a new check.
3. Fill `maps_from` for every test whose id changed, moved or was merged.
4. Run:

   ```
   python scripts/verify_inventory.py .claude/speedup-tests/test-inventory.before.json .claude/speedup-tests/test-inventory.after.json --collected .claude/speedup-tests/collected.after.txt
   ```

5. Fix every `ERROR` in the code, not in the JSON. An inventory that is edited to pass hides exactly the loss this step exists to catch.
6. Do the intent review the script cannot do: for every before test, compare its `intent` with the mapped after tests' `intent` and code, and write one line per test into the report: `same`, `stronger` or `changed: <why>`. Any `changed` on a critical test goes to the person before the work is shipped.

## What the script checks

| Check | Level |
|---|---|
| Both files parse, `schema` matches, ids unique, required fields present | ERROR |
| Every before test is still present (same id), mapped by an after test, or retired | ERROR |
| Every before assertion key appears in the after test or tests that carry it forward | ERROR |
| A critical before test is carried forward only by critical after tests | ERROR |
| A retired test has a reason and `approved_by` | ERROR |
| `maps_from` points at an id that is not in the before inventory | ERROR |
| `--collected` list and inventory ids differ | ERROR |
| `intent`, `subject` or `setup` text changed for a carried test | NOTE (review it) |
| A carried test has more assertion keys than before, or a new unmapped test | NOTE |

Exit code is 1 if there is any ERROR, otherwise 0. The script uses only the Python standard library.

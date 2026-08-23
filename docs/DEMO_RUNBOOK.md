# SamvadZone AI — demo runbook

Two seeded scenarios, no data editing, no developer tools, no restart between them.

## Start

```bash
cd backend
../.venv/Scripts/python.exe -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. Sign in as `committee`, `v-101` or `v-102`, password
`demo1234`. All accounts and records are synthetic.

`Reset demo` (committee, dashboard) restores the seeded state without restarting.

---

## Scenario 1 — Commercial Road Market Closure

**Dashboard → Scenarios → Commercial Road Market Closure → Run the optimiser**

25 traders displaced from Z-01. Three objectives, three real trade-offs:

| Plan | Objective | What it buys |
|---|---|---|
| A | `min_total_distance` | least total travel |
| B | `fairness_balanced` | lowest worst individual move (lexicographic min-max) |
| C | `preference_aware` | most stated preferences honoured, at a measured cost |

Plans A and B coincide here, and the UI says so rather than showing two identical
cards — the cheapest allocation already achieves the provable minimum worst case.
Plan C honours 68% of preferences against 44%, for +880 m total.

Then: select a plan → share with vendors → sign in as `v-101` → see the allocation,
ask *why*, object → committee reviews → re-optimise → before/after diff → approve →
bilingual notices → audit trail.

---

## Scenario 2 — Distance Constraint Challenge

**Dashboard → Scenarios → Distance Constraint Challenge → Run the optimiser**

Three traders at Perambur Siding Market (Z-06), which closes for railway works.
Committee policy caps relocation at **800 m**.

The optimiser returns **NO FEASIBLE ASSIGNMENT** and shows why:

| Zone | Nearest trader | Verdict |
|---|---|---|
| Z-03 Park Plaza Arcade | 3 998 m | not eligible |
| Z-05 Metro Hub Plaza | 4 553 m | not eligible |
| Z-01 Commercial Road Market | 4 945 m | not eligible |
| Z-02 Station Market Promenade | 5 431 m | not eligible |
| Z-04 Harbour Square Complex | 5 521 m | not eligible |

Minimal conflict: *every trader must be placed* · *maximum relocation distance* ·
*zones closed by this scenario*. Suggested relaxation: raise the cap from 0.8 km to
**4.1 km** — a value found by binary search over the real distance matrix, not a
rule of thumb.

### Why this is not staged

- The **800 m cap is a field on the scenario record**
  (`extracted_constraints.max_relocation_distance_m`), applied in the same GIS
  filter as every other rule.
- The affected traders will each travel **5 000 m**, so their own limits are not
  what blocks them — the policy cap is.
- **Raise the cap and the same scenario becomes solvable.** At 4 200 m all three
  are placed in Z-03. This is asserted in
  `tests/test_distance_constraint.py::test_raising_only_the_cap_makes_the_same_scenario_solvable`.
- Take the system's own advice — set the cap to the suggested figure — and a plan
  comes back. Also asserted.

### Result, not error

The panel distinguishes two states the demo must not conflate:

- **NO FEASIBLE ASSIGNMENT** — the solver ran to completion (`OPTIMAL (proved)`)
  and proved that any allocation satisfying these constraints would leave someone
  unplaced. Nothing is invented to fill the page: no plan cards, no assignments,
  no publish or approve buttons.
- **OPTIMISATION ERROR** — the solver failed. Nothing is concluded about the
  scenario; the run should be repeated.

The recommendation is shown but never applied. Relaxing a constraint has
consequences for the traders it protects, so the committee decides.

Both outcomes are written to the audit trail: `RUN_OPTIMIZATION` with
`result: NO_FEASIBLE_ASSIGNMENT`, plus a `NO_FEASIBLE_ASSIGNMENT` entry carrying
the threshold, its source, the conflicting rules and the constraint summary.

---

## Tests

```bash
cd backend

# Backend, optimisation, security, golden workflow  (fast — the default run)
../.venv/Scripts/python.exe -m pytest

# Just the refusal scenario and its proofs
../.venv/Scripts/python.exe -m pytest tests/test_distance_constraint.py -v

# Browser smoke test (opt-in; starts its own server on a free port)
../.venv/Scripts/python.exe -m playwright install chromium   # once, if possible
../.venv/Scripts/python.exe -m pytest tests/e2e/test_browser_smoke.py -v
```

The browser suite is excluded from the default `pytest` run (see `pytest.ini`) so
the fast loop stays fast.

If `playwright install chromium` cannot download — the bundle is ~150 MB and a
restricted network will time out — the suite falls back to an installed Chrome or
Edge automatically. Force one with `SAMVADZONE_BROWSER_CHANNEL=chrome`. With no
Chromium of any kind available the suite skips rather than fails.

To drive the browser suite against a server you already have running:

```bash
SAMVADZONE_BASE_URL=http://127.0.0.1:8000 ../.venv/Scripts/python.exe -m pytest tests/e2e
```

A failing browser test writes a full-page screenshot to
`backend/tests/e2e/artifacts/` and prints any browser console errors. Passing runs
leave nothing behind.

---

## The closing line

> SamvadZone doesn't force an answer just because an answer is expected. When the
> constraints make a plan impossible, the optimisation engine proves that no
> feasible allocation exists, names the rules that collide, and tells the
> committee what would have to change.

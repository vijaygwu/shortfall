# Plan: the report and the message follow the one rule (Stage A step 3)

Date: 2026-12-10 · Status: done · Branch: `ml/one-rule`

Stage A's step 3 (stage-a-concierge-forecasts.md, section 10; decision 3, decided
2026-12-10). All data synthetic.

## Changes

1. **The gate report scores the one alert rule and never picks its own.**
   `eval/scenarios.py`: `--threshold` defaults to `risk.DEFAULT_THRESHOLD` (0.10), and
   `gate_report` no longer chooses a threshold on the control group. The header says
   whether the threshold is the one rule. As a check, it prints what this run's control
   group would pick by decision 3(a)'s rule: the lowest 0.05 step with at most 0.5 false
   alarms per user per month. On the eight development seeds that is 0.10, the rule
   itself. `scenario_report`, the older one-method table used only by the ablation
   script, still chooses on control: it is a research tool, not the report.
2. **The message warns on the 7-day chance only** (decision 3b).
   `messages/weekly.py`: "Heads up" fires when the 7-day chance reaches the rule, and
   never on the 14-day chance alone. The 14-day chance is a plain line under the 7-day
   one. When the 14-day chance is high but the 7-day one is not, the closing line is "You
   look on track for the next 7 days. The week after is less certain." It never says "on
   track for the next two weeks" then. The chance stays a percentage (decision 3c).
3. **The demo follows the same rule.** Its badge, its customer page and its refresh
   count warn on the 7-day chance only, so the badge cannot disagree with the message.
   One demo test fixture had a 7-day chance of 0.12 marked as no alert; it now reads as
   an alert, as the rule says.

## Tests

- `test_messages.py`: a shortfall in week 2 gives no "Heads up", shows the 14-day chance
  as a line, and the closing line covers 7 days. An account on track sees both chances.
- `test_gate_report.py`: the report runs with no `--threshold`, says it is the one rule,
  and prints the control group's check.
- ML tests pass in the repo's `test` container; the demo's 51 pass.

## Table A

Unchanged: `ml/scripts/acceptance_table.py` already passed 0.10, and the forecast does not
change. Every row is the same as after step 8, to the digit. Nothing to accept.

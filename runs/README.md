# Runs

Every time I measure something on this scanner, the result gets a dated folder here. A number in the README should trace back to one of these.

| Date | What was run | What came out |
|---|---|---|
| [2026-12-06](2026-12-06/README.md) | The seven sample listings through the real models, then the screen checks that followed | The screen turned down the liner job. That run fails the graded check on that one listing. |

To grade a saved run:

```
python checks/grade.py runs/2026-12-06/answers.json
```

A new run made with `python checks/grade.py --live` saves itself here under today's date. It doesn't write over an earlier run from the same day.

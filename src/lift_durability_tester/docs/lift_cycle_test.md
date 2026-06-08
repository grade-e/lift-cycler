# Lift Cycle Test

One cycle is one full command sequence. The default sequence is:

```text
up -> down
```

With `repeat_count=100`, the runner sends 100 `up` commands and 100 `down` commands.

Default allowed paths:

- `up`: `down>middle>up`, `down>up`, `middle>up`
- `down`: `up>middle>down`, `up>down`, `middle>down`

`middle` is optional by default. Set `middle_required: true` in command config to require it.

Artifacts:

- `result.json`
- `events.jsonl`
- `cycles.csv`
- `summary.txt`

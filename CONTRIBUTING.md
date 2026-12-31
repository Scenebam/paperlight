# Contributing

If it's more than a small fix, please open an issue first so we can talk about it before you put time in.

## Running the tests

Set up as in the README, then:

```bash
pip install pytest
python -m pytest tests
python -m pytest paperlight/planner
node --test paperlight/planner/planner.test.mjs
```

Run the two Python suites separately, because the engine and the planner both have a `direct.py`. The tests never call a paid API.

## Pull requests

- Bug fixes should come with a test that fails without the fix.
- A new shot needs its input checked before filming, a test, and a row in `docs/scene-plan.md`. A still or short clip in the pull request helps a lot.
- A new picture needs an entry in `paperlight/library/index.json` with its source and licence, and a line in `CREDITS.md`. We can take public domain, CC0, CC BY, or your own work.

A few things we won't merge: anything that lets a film show a name, amount or date that isn't in the script, puppets of real people, or code that spends money without a key and a limit being set.

Contributions are released under the Apache 2.0 licence.

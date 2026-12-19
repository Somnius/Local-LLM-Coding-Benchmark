# Results

- `raw/*.txt`: the per-run result lines exactly as `benchmark/run_eval.sh` printed them during the tests
  (`<model> <task> run<N> <PASS|FAIL> <seconds>s`), copied from the original logs with nothing else kept.
- `runs.csv`: every run, one row each, with its setup and source file. Built by `scripts/parse_results.py`.
- `summary.md`: pass counts and median/max seconds per setup, built from `runs.csv`.

Which raw file belongs to which setup is listed in `scripts/parse_results.py` (`SETUPS`). Logs left out on purpose:

- the first Qwen3.8-27B run of t1-t3, which failed because of a checker bug (pytest missing), not the model;
- a DavidAU run whose opencode config did not contain the model;
- an earlier partial Gemma 4 12B run on llama-server (17 of 21 passed), superseded by the LM Studio run.

Not kept: the agent transcripts (they were not saved during the tests), server logs and speed logs. The speed figures
in the white paper are copied from the measurement notes made at the time.

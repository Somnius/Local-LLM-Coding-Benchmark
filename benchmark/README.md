# Benchmark

Sixteen small Python tasks in `tasks/` (t1-t10 easy, t11-t16 hard). Each one is broken or unfinished and fails its
check as shipped. The prompts, the checks and what each task asks are in the white paper, Appendices A and B.

## Run

```bash
# start an OpenAI-compatible server on http://127.0.0.1:8080/v1 (llama-server, LM Studio, Strata, ...)
# opencode.json defines the provider "llamacpp"; add your model id there
benchmark/run_eval.sh <model-id> 3                  # all 16 tasks, 3 runs each
TASKS="t11 t12" RUNTO=300 benchmark/run_eval.sh <model-id> 3
HOSTED=1 benchmark/run_eval.sh claude-hosted 1      # Claude Code (claude -p) instead of opencode
DRYRUN=1 WORK=/tmp/dry benchmark/run_eval.sh dry 1  # no agent: proves every task fails untouched
```

Each run copies `tasks/<t>` to a fresh folder (`WORK`, default `benchmark/`), runs the agent once, checks the result
and prints `<model> <task> run<N> <PASS|FAIL> <seconds>s`. Python 3 only; pytest is not needed.

Note: `HOSTED=1` runs `claude -p --dangerously-skip-permissions` inside the task copy. Run it only on these task
folders.

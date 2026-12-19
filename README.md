# Local LLM Coding Benchmark (`SMX-WP-2026-01`)

> **Local Coding Agents on a 16 GB Consumer GPU: Fourteen Local LLM Setups on Sixteen Agentic Coding Tasks**
> **Author:** Lefteris Iliadis ([SomniusX/Somnius](https://github.com/Somnius)) · [lefteros.com](https://lefteros.com) · [Project page](https://lefteros.com/en/apps/local-llm-coding-benchmark/)
> **Published:** 19 December 2026 · **Document ID:** `SMX-WP-2026-01`

> **Published on Zenodo:** the white paper and this repository (v1.0) are archived at [doi.org/10.5281/zenodo.25418234](https://doi.org/10.5281/zenodo.25418234). Cite that DOI for this version, or [10.5281/zenodo.25418233](https://doi.org/10.5281/zenodo.25418233) for whichever version is latest. It is also indexed in the EU's [OpenAIRE](https://explore.openaire.eu/search/result?pid=10.5281%2Fzenodo.25418234) research graph.

[![White paper (EN)](https://img.shields.io/badge/🇬🇧%20WHITE%20PAPER%20(EN)-PDF%20(10%20pages)-6f9f2a?style=for-the-badge)](reports/SMX-WP-2026-01_EN.pdf)
[![White paper (EL)](https://img.shields.io/badge/🇬🇷%20WHITE%20PAPER%20(EL)-PDF%20(10%20pages)-6f9f2a?style=for-the-badge)](reports/SMX-WP-2026-01_EL.pdf)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25418234.svg)](https://doi.org/10.5281/zenodo.25418234)
[![License: CC BY 4.0 / MIT](https://img.shields.io/badge/License-CC%20BY%204.0%20%2F%20MIT-475569?style=for-the-badge)](LICENSE)

---

## Summary

Can one consumer PC with a 16 GB graphics card run a local model well enough to do real agentic coding (reading files, editing code, running tests) inside a coding agent?

Between 16 November and 19 December 2026 I tested **fourteen local setups** on one machine (NVIDIA RTX 4080 SUPER 16 GB, Ryzen 9 5950X, 62 GB RAM, Arch Linux) against the same **sixteen Python tasks** (most setups three runs per task, GLM-4.7-Flash one, some setups the easy tasks only), with a deterministic pass/fail check per task and hosted Claude Code as a reference.

### Headline results

| Setup | Easy t1-t10 | Hard t11-t16 | Median s/run | Generation tok/s |
| :--- | :---: | :---: | :---: | :---: |
| Hosted Claude Code (reference, 1 run per task) | 10/10 | 6/6 | 10.5 | — |
| **Qwen4-35B-A3B GSQ-RCO-Q3_K_XXS on [Strata](https://github.com/Niko1221/Strata) 0.2.33** | **29/30** | **18/18** | **9.5** | **217-253** |
| Same model, Claude Code as the client | 30/30 | 18/18 | 7 | — |
| Qwen4-35B-A3B UD-Q3_K_XL on llama.cpp (different 3-bit file) | 30/30 | 18/18 | 35.5 | 57-68 |
| Qwen3.8-27B UD-IQ3_XXS on llama.cpp, 64k | 30/30 | 18/18 | 45.5 | 38-49 |
| Devstral-Small-2 24B Q3_K_XL | 27/30 | 15/18 | 18.5 | 36-45 |
| Ornith-1.0-35B Q4_K_M | 28/30 | 15/18 | 87.5 | ~40 |
| Gemma 4 12B Q4_K_M | 22/30 | not run | 36.5 | — |

The full table (15 rows, including fine-tunes, GLM-4.7-Flash and Qwen2.5-Coder-14B) is in [results/summary.md](results/summary.md) and the white paper.

![Pass rate per setup](assets/pass_rates_en.png)

### Key findings

1. **Strata + Qwen4-35B-A3B is the best local setup measured here:** 47/48 runs passed, median 9.5 s per run, 217-253 tokens/s. The one failure was a correct diagnosis whose edit never happened.
2. **On these tasks hosted Claude Code is not ahead.** Six of the fourteen local setups passed 47 or 48 of 48, and Strata's median (9.5 s) was close to the hosted one (10.5 s, one run per task). The big speed gap is between Strata and the llama.cpp setups (35.5-45.5 s). The tasks are too easy at the top to show a quality gap; harder tasks are the next step.
3. **The cost is memory.** While Strata serves the model it uses the whole GPU and 52 of 62 GB of RAM. With less RAM, dense Qwen3.8-27B on llama.cpp (48/48, about 38-49 tok/s) is the fallback.
4. **Large models: check speed, not only fit.** DeepSeek-V4.1-Flash 1214 (223 GB) loads on this card by streaming experts from RAM and SSD, and writes 4.0-4.7 tokens/s across cache settings (about 1.3-1.4 without the cache): too slow for agent work.
5. **Thread count matters for expert offload on llama.cpp:** Qwen4 with experts on the CPU ran at 2.9-3.7 tok/s with `-t 24` and 57-68 tok/s with `-t 8` to `-t 12`.

![Generation speed](assets/speed_en.png)
![Median seconds per run](assets/time_per_run_en.png)

---

## Setup

- **Machine:** NVIDIA RTX 4080 SUPER 16 GB, AMD Ryzen 9 5950X (32 threads), 62 GB RAM, Arch Linux (Omarchy), Hyprland.
- **Runtimes:** llama.cpp (CUDA 12 builds shipped with LM Studio), LM Studio, Strata 0.2.33 and 0.2.34.
- **Agent:** [opencode](https://opencode.ai) for every local run; Claude Code (`claude -p`) for the hosted reference and one run against Strata's Anthropic-compatible endpoint.
- **Method:** each run copies the task to a fresh folder, starts the agent once with a fixed prompt, and checks the result in plain Python (tests pass, or the output matches). Every task was checked to fail before any model touched it.
- **Caveats:** conditions differ between setups (KV cache type, runtime, per-run cap 180-900 s); at most three runs per task; the checks test that the result works, not code quality; agent transcripts were not saved.

## Daily use: `oc`

![oc chain](assets/oc_chain_en.png)

`oc/` holds the launcher I use every day: opencode → **oc-gate** (one session at a time) → **[llama-swap](https://github.com/mostlygeek/llama-swap)** (one model at a time, stops after 300 s idle) → Strata. The model loads in 18-30 s on the first request and unloads about 50 s after the last window closes, so the 52 GB of RAM is held only while I work. Generation through the chain is 224-230 tok/s. See [oc/README.md](oc/README.md).

---

## Repository structure

```text
Local-LLM-Coding-Benchmark/
├── README.md
├── LICENSE                     # CC BY 4.0 (text, data, tasks) + MIT (code)
├── CITATION.cff                # GitHub "Cite this repository"
├── .zenodo.json                # Zenodo release metadata
├── assets/                     # charts (EN and EL) and the bundled JetBrains Mono font
├── benchmark/
│   ├── tasks/t1 … t16/         # the sixteen task folders, as given to the agent
│   ├── checks/                 # expected output for t10
│   ├── run_eval.sh             # the runner (opencode, Claude Code, or dry run)
│   └── opencode.json           # project-local opencode provider used in the runs
├── results/
│   ├── raw/                    # the per-run result lines from the original logs
│   ├── runs.csv                # every run: setup, task, run, result, seconds, source
│   └── summary.md              # pass counts and medians per setup
├── reports/
│   ├── SMX-WP-2026-01_EN.pdf   # white paper, English (10 pages)
│   ├── SMX-WP-2026-01_EL.pdf   # white paper, Greek (10 pages)
│   └── SMX-WP-2026-01_*.md     # their sources
├── scripts/
│   ├── parse_results.py        # raw lines → runs.csv + summary.md
│   ├── charts.py               # draws assets/*.png
│   └── build_paper.py          # Markdown → PDF (headless Chromium)
└── oc/                         # the on-demand launcher, gate, llama-swap config, units, tests
```

## Reproduce

```bash
DRYRUN=1 WORK=/tmp/dry benchmark/run_eval.sh dry 1    # every task fails before any edit
benchmark/run_eval.sh <model-id> 3                    # with an OpenAI-compatible server on :8080
python3 scripts/parse_results.py                      # rebuild runs.csv and summary.md
python3 scripts/charts.py                             # needs Pillow
python3 scripts/build_paper.py                        # needs Chromium and poppler (pdfinfo)
python3 -I oc/tests/test_gate.py                      # oc-gate tests on a fake backend
```

## Citation

Version v1.0 DOI: [10.5281/zenodo.25418234](https://doi.org/10.5281/zenodo.25418234) · DOI for all versions (always the latest): [10.5281/zenodo.25418233](https://doi.org/10.5281/zenodo.25418233)

```bibtex
@techreport{iliadis2026localcoding,
  author      = {Iliadis, Lefteris},
  title       = {Local Coding Agents on a 16 GB Consumer GPU: Fourteen Local LLM Setups on Sixteen Agentic Coding Tasks},
  number      = {SMX-WP-2026-01},
  year        = {2026},
  month       = dec,
  doi         = {10.5281/zenodo.25418234},
  url         = {https://github.com/Somnius/Local-LLM-Coding-Benchmark}
}
```

## About the author

**Lefteris Iliadis** ([SomniusX/Somnius](https://github.com/Somnius)) has worked with Linux, servers and ERP since 1997. He writes about Linux, security and the tools he builds at [lefteros.com](https://lefteros.com). The blog post that goes with this paper: [Strata on an RTX 4080 SUPER](https://lefteros.com/en/blog/strata-local-llm-rtx-4080-super/) ([Greek](https://lefteros.com/blog/strata-local-llm-rtx-4080-super/)).

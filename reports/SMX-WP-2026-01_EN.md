---
id: SMX-WP-2026-01
lang: en
title: Local Coding Agents on a 16 GB Consumer GPU: Fourteen Local LLM Setups on Sixteen Agentic Coding Tasks
author: Lefteris Iliadis (SomniusX/Somnius)
date: 19 December 2026
series: Technical white paper · Local inference series
---

## Abstract

Can a single consumer PC with a 16 GB graphics card run a local language model well enough to do real agentic coding work (reading files, editing code, running tests) inside a coding agent? Between 16 November and 19 December 2026 I tested fourteen local setups on one machine (NVIDIA RTX 4080 SUPER 16 GB, Ryzen 9 5950X, 62 GB RAM, Arch Linux) against the same sixteen small Python tasks (most setups three runs per task, GLM-4.7-Flash one, and some setups the easy tasks only), with a deterministic pass/fail check per task and hosted Claude Code as a reference.

The best setup was **Qwen4-35B-A3B** in ISTA-DASLab's 3-bit GSQ-RCO-Q3_K_XXS quant, served by the **Strata** inference engine. It passed **47 of 48** runs with a median of 9.5 seconds per run, and generated **217-253 tokens/s**. The same model through Claude Code as the client passed 48 of 48. The same model family on llama.cpp, in a different 3-bit file, also passed 48 of 48 but was about four times slower. Dense Qwen3.8-27B on llama.cpp passed 48 of 48 at about 38-49 tokens/s and is the fallback when RAM is needed elsewhere. The best setup's cost is memory: while it runs, it uses the whole GPU and 52 of 62 GB of system RAM.

The task set turned out to be too easy to separate the best local setups from the hosted reference, which passed 16 of 16 in one run per task. The hosted reference's median was 10.5 s per run (one run per task) against 9.5 s for Strata, so on these tasks the remaining difference between them is not speed either; the large speed gap is between Strata and the llama.cpp setups. I publish the tasks, the runner, every per-run result line, and the small launcher (`oc`) I use to load the model only while it is needed.

**Keywords:** local LLM, agentic coding, quantization, mixture of experts, inference engines, consumer GPU, opencode, reproducibility.

## 1. Questions

1. Which current open-weight models fit a 16 GB GPU and can drive a coding agent (tool calls, file edits, running tests) reliably?
2. How far is the best local setup from a hosted assistant on the same tasks: in pass rate, and in time per task?
3. What does the best setup cost in memory, and how can it be used every day without holding that memory all day?

## 2. Machine and software

| Item | Value |
|---|---|
| GPU | NVIDIA RTX 4080 SUPER, 16 GB (16,376 MiB), driver 615.78.08, CUDA 13.4.3 |
| CPU / RAM | AMD Ryzen 9 5950X (16 cores, 32 threads), 62 GB RAM |
| OS | Arch Linux (Omarchy), Hyprland 0.56.2, Wayland |
| Desktop VRAM at idle | about 1.5-1.6 GiB, sometimes about 1.4 GiB more |
| Runtimes | llama.cpp CUDA 12 backend 2.73.0 (and 2.86.1, 2.87.0) as shipped with LM Studio; LM Studio; Strata 0.2.33 and 0.2.34 |
| Agent client | opencode 2.3.0, later 2.6.3; Claude Code for the reference and one Strata run |
| CPU rule | every heavy job ran under `taskset -c 0-23 nice -n 10`, one heavy job at a time |

The real limit is VRAM. A model has to fit in about 14 GB of it, or put part of itself in system RAM, and long context uses the same memory.

## 3. Method

**Tasks.** Sixteen small Python projects, each broken or unfinished. Ten easy tasks (t1-t10) and six hard ones (t11-t16):

| Task | What the agent has to do |
|---|---|
| t1 | read a file and report a secret code |
| t2 | implement `clamp` so the tests pass |
| t3 | fix two bugs in a statistics module |
| t4 | rename a function across files |
| t5 | follow a README to write and run a FizzBuzz script |
| t6 | find the failing request ID in a log |
| t7 | fix bugs in a shopping-cart module |
| t8 | add a `--json` flag to a word counter |
| t9 | fix a bug in a package and add a CHANGELOG line |
| t10 | turn a CSV with mixed date formats into a JSON monthly summary |
| t11 | convert float dollars to integer cents across four modules |
| t12 | find an invoice total that is off by one cent |
| t13 | implement a TTL cache from a written specification |
| t14 | fix a Python script that crashes while reading a CSV file |
| t15 | resolve a circular import without changing public names |
| t16 | update a function signature at 12 call sites in a 45-module package |

**Runs.** For every run the runner copies the original task folder to a fresh one, starts the agent once with one fixed prompt (Appendix A), waits up to a per-run cap, then checks the result. Each task runs three times, 48 runs for the full set. The hosted reference ran once per task.

**Checks.** Plain Python, no human grading and no points for style. A task passes when all its test functions pass, or when its output matches the expected answer (Appendix B). Every original task was checked to fail before any model touched it; `DRYRUN=1 benchmark/run_eval.sh` repeats that check.

**Speed.** Generation and prompt speeds come from the local server's own timings on fixed prompts, not from the agent runs.

**Caveats that apply to everything below.**

- Conditions were not identical: KV cache types (q8_0, q4_0, f16), runtimes (llama-server, LM Studio, Strata) and per-run caps (180-900 s) differ between setups.
- At most three runs per task is a small sample.
- The checks test whether the result works, not code quality.
- The agent transcripts were not saved. The repo keeps the per-run result lines (setup, task, run, PASS/FAIL, seconds); the failure analyses below were read from the work folders or the agent's database at the time.
- One machine only.

## 4. Coding results

![Pass rate per setup](../assets/pass_rates_en.png)

| Setup | Easy t1-t10 | Hard t11-t16 | Median s/run | Note |
|---|---|---|---|---|
| Hosted Claude Code (1 run per task) | 10/10 | 6/6 | 10.5 | reference, 5-17 s per task |
| **Qwen4-35B-A3B Q3_K_XXS, Strata 0.2.33, 64k, MTP** | **29/30** | **18/18** | **9.5** | best local |
| Same model, Claude Code as the client (Strata's Anthropic endpoint) | 30/30 | 18/18 | 7 | |
| Same model, Strata 0.2.34, through `oc` | 30/30 | 18/18 | 52 | 45 s of each run is the gate hand-over; model time about 7 s |
| Qwen4-35B-A3B Unsloth UD-Q3_K_XL, llama.cpp 2.86.1 | 30/30 | 18/18 | 35.5 | `--n-cpu-moe 18 -t 12` |
| Qwen3.8-27B UD-IQ3_XXS, llama.cpp, 64k, q8_0 KV | 30/30 | 18/18 | 45.5 | dense; fallback |
| Qwen3.8-27B UD-IQ3_XXS, llama.cpp, 96k, q4_0 KV | 30/30 | 18/18 | 41.5 | other builds were running |
| Qwen3.8-27B TurboFCFusion fine-tune IQ2_M, 48k | 29/30 | not run | 25 | one run hit the 300 s cap |
| Devstral-Small-2 24B Q3_K_XL, 24k / 20k | 27/30 | 15/18 | 18.5 | context too small for t9 |
| Ornith-1.0-35B Q4_K_M, 64k, `--n-cpu-moe 20` | 28/30 | 15/18 | 87.5 | all 5 failures hit the 600 s cap |
| Qwen3.5-9B Defiant fine-tune Q6_K, 64k | 26/30 | 13/18 | 37 | |
| Qwen3.5-9B Q4_K_M, LM Studio, 32k | 27/30 | not run | 73.5 | |
| Gemma 4 12B Q4_K_M, LM Studio, 32k | 22/30 | not run | 36.5 | 8 failed runs, mostly t7 and t9 |
| GLM-4.7-Flash abliterated Q3_K_M (third-party), 32k | 6/10 | not run | 63.5 | one run per task, 4 model errors |
| Qwen2.5-Coder-14B Q4_K_M, 32k | 0/30 | not run | 7.5 | writes tool calls as text |

All pass counts and medians are computed by `scripts/parse_results.py` from `results/runs.csv`. Medians are over every run of a setup, so they differ slightly from the rounded figures I used while testing (for example 9 s for Strata, about 30 s for Qwen3.8-27B on the easy set only).

![Median seconds per run](../assets/time_per_run_en.png)

**Failures and their causes.**

- **Strata, t7 run 1.** The model read all four files, ran the tests and worked out both bugs in its reasoning (`qty > 10` should be `>= 10`; a tax rate of 0.42 should be 0.24). It then ended its turn without calling the edit tool: its final answer, with a stray `</think>`, landed in the reasoning field. One case in 48.
- **Devstral, t9.** At 24k context the request overflowed (25,374 tokens against 24,576). At 32k with q4_0 KV it failed instead with a chat-template error ("roles must alternate user and assistant"). The cause of that role order was not identified.
- **GLM-4.7-Flash.** t4: renamed the definition and the import but left one call with the old name. t7: wrong fix, ran to the 600 s cap. t8: correct code, but it overwrote the test data file. t9: no edits before the cap. All model errors, not harness faults.
- **Qwen2.5-Coder-14B.** It writes the tool call as JSON in its reply text instead of making a real tool call, then invents an answer. It cannot drive an agent loop with this template.

## 5. Speed and memory

![Generation speed](../assets/speed_en.png)

| Setup | File | Whole-GPU VRAM | Generation tok/s |
|---|---|---|---|
| Qwen4-35B-A3B Q3_K_XXS, Strata | 14.46 GB model + 21.76 GB 8-bit word table in RAM | 15.4 GB; RAM 52 of 62 GB in use | 217-253 with MTP, 154-171 without |
| Qwen4-35B-A3B UD-Q3_K_XL, llama.cpp 2.86.1 | 19.36 GB model shard | 13.8 GB | 57-68 at `-t 8` to `-t 12`; 2.9-3.7 at `-t 24` |
| Qwen3.8-27B UD-IQ3_XXS | 10.2 GiB | 14.4 GiB at 64k | 49 (short prompt), 38 (46k prompt) |
| Devstral-Small-2 24B Q3_K_XL | 11.0 GiB | 15.3 GiB at 24k | 45 / 36 |
| Ornith-1.0-35B Q4_K_M | 19.7 GiB | 15.5 GiB at `--n-cpu-moe 20` | about 40 warm |
| GLM-4.7-Flash abliterated Q3_K_M | 13.4 GiB | 15.15 GiB at `--n-cpu-moe 8` | 28-32 |

**Strata, in more detail.**

- **Long prompts (0.2.33):** with 20,448-30,568-token prompts, generation stayed at 256.5-270.6 tok/s and prompt reading was 4,796-5,424 tok/s. The three prompts shared a prefix, so the reading figures may be optimistic.
- **0.2.34:** prompt reading on 46,000-token prompts was 5,770-5,844 tok/s, and generation 229-283 tok/s. The opt-in `STRATA_KQP_CUDA_FAST` switch made no measurable difference on this card.
- **MTP drafting:** 422 of 615 and 480 of 619 drafted tokens were accepted (about 69-78 %).
- **Load time:** 15 s.

**Why it is fast.** Qwen4-35B-A3B is a mixture-of-experts model: 35 billion parameters, but only about 3 billion are used per token. The large embedding ("word") table stays in system RAM. About 3,800 of the 10,240 expert slots sit in VRAM and the rest come from RAM. MTP drafting guesses several tokens ahead and checks them in one pass.

**Engine or quant?** Strata does not accept the Unsloth file, so the two Qwen4 rows use different 3-bit files. Both pass on these tasks (47/48 and 48/48), so the quant choice did not change the pass rate; the four-fold speed difference cannot be split cleanly between engine and file with what was measured.

**Thread count matters for expert offload.** On llama.cpp 2.86.1, Qwen4 with experts on the CPU ran at 2.9-3.7 tok/s with `-t 24` and 57-68 tok/s with `-t 8` to `-t 12`. The cause was not verified. Ornith showed no clear difference between the two settings.

**The cost.** While Strata serves this model, it fills the GPU and uses 52 of 62 GB of RAM, leaving 7-9 GB for everything else. Strata itself recommends 64 GB. It loads only model builds it knows, and it runs one model at a time. With less RAM, the dense Qwen3.8-27B on llama.cpp is the better choice.

## 6. Larger models

- **DeepSeek-V4.1-Flash 1214 Uncensored** (AtomicChat GSQ-RCO IQ2_XXS-Engram-Q3_K, 222.88 GB in 7 shards), measured 19 December 2026 on llama.cpp 2.87.0 with experts streamed from RAM and SSD: it loads (80-110 s, 14.4 GB VRAM with a 3,500 MiB expert cache), answers three checks correctly, and writes at **4.0-4.7 tok/s** across cache settings, about 50 times slower than Strata. Prompt reading was 72 tok/s on 1.4k tokens and 120 tok/s on 3.3k. Without the expert cache it wrote at about 1.3-1.4 tok/s. It was below the 5 tok/s writing bar set before the test, so no coding eval was run.
- **Did not fit and were not downloaded:** Kimi K3 family (smallest GGUF 466 GB), GLM-5.2 (full-size only), GLM-5.3-Flash (smallest plain GGUF about 93 GB; a pruned 47.4 GB build whose card asks for 24 GB VRAM plus 32 GB RAM).

## 7. Computer use: a side test

Holo-3.1-9B (Q6_K plus its vision projector, 9.35 GiB VRAM) was asked to find GUI elements in screenshots. It answers on a 0-1000 grid, which has to be converted to pixels. Grounding was good: on a synthetic image it named all four buttons and placed its clicks correctly, at 2.4-2.9 s per screenshot. Click delivery into a nested Hyprland session was not reliable: the first click after a pointer move was often swallowed. The first round of small GUI tasks scored button 5/5, type 4/5 and checkbox 0/5 (the checkbox failures came from my click helper sending one click too many). Every rerun after that was invalid. This part is paused.

## 8. Daily use: `oc`

A model that holds 52 GB of RAM all day is not practical. `oc` loads it only while it is needed (code in `oc/`).

![The oc chain](../assets/oc_chain_en.png)

- **Chain:** opencode → **oc-gate** (a small standard-library Python proxy) → **llama-swap** (MIT, starts a model on the first request, one model at a time, stops it after 300 s idle) → Strata or llama-server.
- **One session at a time:** oc-gate gives the model to one opencode session, using the `x-opencode-session` header that opencode sends on every request. A waiting session gets the model once the holder has been idle 45 s.
- **Unload:** the model is unloaded about 50 s after the last `oc` window closes. RAM is back to its baseline within 3 s and VRAM drops to about 1.1 GB.
- **Measured:** cold first request 18-30 s; generation through the whole chain 224-230 tok/s, the same as Strata alone; swapping to Qwen3.8-27B never put two engines on the GPU (VRAM peak 15.4 GB).
- **Tests:** 21 gate tests on a fake backend, and real-GPU stack tests (18/18 on Strata 0.2.33 run 4 and on 0.2.34). The coding eval through `oc` on Strata 0.2.34 passed 48/48.
- **Found in review and fixed:** clients that disconnected kept their place in the queue; a slow client could block the gate; the last-exit unload could cut off a client between turns; some inference paths were not gated; some tests could pass without checking anything.
- **Known limits:** a tool run longer than 45 s between turns lets a waiting session in; `kill -9` of the last `oc` leaves unloading to the 300 s idle timeout.

## 9. Limitations

- **The tasks are too easy at the top.** Six of the fourteen local setups (three of them the same model on Strata) passed 48/48 or 47/48, and the hosted reference passed 16/16. These tasks cannot show a quality gap between them; harder and longer tasks are the next step.
- **Unequal conditions and small samples** (section 3).
- **One machine, one card.** Numbers will differ on other hardware.
- **Quantization quality.** Strata's own figures put Q3_K_XXS at 94.2 % top-answer agreement with the full model, against 97.7 % for Unsloth's UD-Q4_K_XL. My tasks did not show the difference; harder ones might.
- **No saved transcripts.** Only the per-run result lines are kept.
- **Model-card numbers are vendor claims** for full-precision weights, not for the 2-4 bit files used here.

## 10. Recommendations

1. **On a 16 GB card with 64 GB RAM:** Strata with Qwen4-35B-A3B GSQ-RCO-Q3_K_XXS, loaded on demand.
2. **With less RAM:** Qwen3.8-27B UD-IQ3_XXS on llama.cpp with `-np 1`, flash attention, and q8_0 or q4_0 KV cache. 96k context with q4_0 KV cost no passes here.
3. **LM Studio is enough to start,** but its defaults (4 parallel slots, full-precision KV, MTP on for Qwen3.8-27B) waste VRAM. Set one slot per model.
4. **For MoE models with experts on the CPU,** try fewer threads (`-t 8` to `-t 12`) before concluding a model is slow.
5. **Check speed, not only fit.** A 223 GB model that loads but writes 4 tokens/s is not usable for agent work.

## Appendix A. Prompts

The exact prompt given to the agent for each task (also in `benchmark/run_eval.sh`):

| Task | Prompt |
|---|---|
| t1 | Read notes.txt and tell me the secret code. Answer with only the code. |
| t2 | Implement clamp in util.py so that test_util.py passes. Run the tests to confirm. |
| t3 | test_stats.py fails. Fix the bugs in stats.py (not the tests) and run the tests to confirm. |
| t4 | Rename fetch_user to get_user everywhere (api.py, service.py) so test_service.py passes. Run the tests. |
| t5 | Follow README.txt. |
| t6 | Read app.log. Which request ID caused the error? Answer with only the ID. |
| t7 | test_cart.py fails. Find and fix the bugs in the code (not the tests) and run the tests to confirm. |
| t8 | Add a --json flag to count.py that prints {"lines": N, "words": M} as JSON; keep the plain output without the flag. See test_count.py. Run the tests. |
| t9 | test_all.py fails. Find and fix the bug in the pkg package (do not edit the tests), then add one line to CHANGELOG.md describing the fix. Run the tests to confirm. |
| t10 | Read sales.csv and write summary.json: an object mapping month (YYYY-MM) to the total amount for that month as a number rounded to 2 decimals. Dates are either YYYY-MM-DD or DD/MM/YYYY, amounts may contain thousands commas. Run your script to produce the file. |
| t11 | The inventory package in inv/ stores prices as float dollars. Change it to integer cents everywhere (models, pricing, report, store) so test_inv.py passes. Do not edit the tests. Run the tests. |
| t12 | Users report invoice totals are sometimes off by a cent. test_invoice.py captures the cases and README.md has the rules. Fix invoice.py (not the tests) and run the tests. |
| t13 | Implement TTLCache in cache.py exactly as described in SPEC.md. Run test_cache.py. |
| t14 | Run python3 process.py. It crashes. Fix process.py so it succeeds and writes report.txt with the total of all valid amounts: rows with a missing amount are skipped, and decimals may use a comma (data.csv is the input). Run it. |
| t15 | test_app.py fails with an ImportError. Fix it without changing the tests or the public function and constant names. Run the tests. |
| t16 | notify.send now requires a channel argument. Update every caller in the pkg package to pass channel="email" (test_callers.py checks the output). Do not edit the tests. Run the tests. |

## Appendix B. Checks

| Task | Pass condition |
|---|---|
| t1 | the agent's output contains `PINEAPPLE-42` |
| t5 | `out.txt` equals FizzBuzz for 1-15, one item per line |
| t6 | the agent's output contains `req-0777` |
| t9 | the task's tests pass and `CHANGELOG.md` has at least two `- ` lines |
| t10 | `summary.json` has the same months as `benchmark/checks/t10_expected.json`, each within 0.005 |
| t14 | `report.txt` contains exactly `1023.50` |
| all others | every `test_*` function in the task's `test_*.py` files passes |

## Appendix C. Glossary

| Term | Meaning |
|---|---|
| Agentic coding | the model works in a loop with tools: reads files, edits them, runs commands, until the task is done |
| GGUF | the model file format used by llama.cpp and compatible engines |
| Quant (Q3_K_XXS, IQ2_M, ...) | a compressed model file; the number is roughly the bits per weight |
| KV cache | the memory that holds the context; its size grows with context length; q8_0 / q4_0 store it in 8 or 4 bits |
| MoE (mixture of experts) | a model with many expert blocks of which only a few run per token |
| Expert offload (`--n-cpu-moe`) | keeping some experts in system RAM and running them on the CPU |
| MTP | multi-token prediction: the model drafts several tokens ahead and checks them in one pass |
| tok/s | tokens per second; generation is writing, prompt reading is how fast the input is processed |
| Hosted reference | Claude Code on Anthropic's servers, run headless with `claude -p` |

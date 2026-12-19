---
id: SMX-WP-2026-01
lang: el
title: Τοπικοί coding agents σε consumer GPU 16 GB: δεκατέσσερα τοπικά LLM setups σε δεκαέξι agentic coding tasks
author: Λευτέρης Ηλιάδης (SomniusX/Somnius)
date: 19 Δεκεμβρίου 2026
series: Τεχνική λευκή βίβλος · Σειρά local inference
---

## Περίληψη

Μπορεί ένα consumer PC με κάρτα γραφικών 16 GB να τρέξει τοπικά ένα γλωσσικό μοντέλο αρκετά καλά ώστε να κάνει πραγματική δουλειά σε agentic coding (να διαβάζει αρχεία, να αλλάζει κώδικα, να τρέχει tests) μέσα σε έναν coding agent; Από τις 16 Νοεμβρίου έως τις 19 Δεκεμβρίου 2026 δοκίμασα δεκατέσσερα τοπικά setups στο ίδιο μηχάνημα (NVIDIA RTX 4080 SUPER 16 GB, Ryzen 9 5950X, 62 GB RAM, Arch Linux) στα ίδια δεκαέξι μικρά Python tasks (τα περισσότερα setups τρία τρεξίματα ανά task, το GLM-4.7-Flash ένα, και κάποια setups μόνο τα εύκολα), με έναν ντετερμινιστικό έλεγχο πέρασε/απέτυχε ανά task και το hosted Claude Code ως σημείο αναφοράς.

Το καλύτερο setup ήταν το **Qwen4-35B-A3B** στο quant 3 bits GSQ-RCO-Q3_K_XXS της ISTA-DASLab, με το inference engine **Strata**. Πέρασε τα **47 από τα 48** τρεξίματα με διάμεσο χρόνο 9,5 δευτερόλεπτα ανά τρέξιμο, και έγραφε με **217-253 tokens/s**. Το ίδιο μοντέλο με client το Claude Code πέρασε τα 48 από τα 48. Η ίδια οικογένεια μοντέλων σε llama.cpp, σε άλλο αρχείο 3 bits, πέρασε κι αυτή 48 από 48 αλλά ήταν περίπου τέσσερις φορές πιο αργή. Το dense Qwen3.8-27B σε llama.cpp πέρασε 48 από 48 με περίπου 38-49 tokens/s και είναι το fallback όταν χρειάζεται η RAM αλλού. Το κόστος του καλύτερου setup είναι η μνήμη: όσο τρέχει, παίρνει όλη τη GPU και 52 από τα 62 GB RAM.

Τα tasks αποδείχτηκαν πολύ εύκολα για να ξεχωρίσουν τα καλύτερα τοπικά setups από το hosted σημείο αναφοράς, που πέρασε 16 από 16 με ένα τρέξιμο ανά task. Ο διάμεσος χρόνος του hosted σημείου αναφοράς ήταν 10,5 s ανά τρέξιμο (ένα τρέξιμο ανά task) απέναντι σε 9,5 s για το Strata, οπότε σε αυτά τα tasks ούτε η ταχύτητα τα χωρίζει· η μεγάλη διαφορά ταχύτητας είναι ανάμεσα στο Strata και στα setups σε llama.cpp. Δημοσιεύω τα tasks, τον runner, κάθε γραμμή αποτελέσματος ανά τρέξιμο, και τον μικρό launcher (`oc`) που χρησιμοποιώ για να φορτώνει το μοντέλο μόνο όσο χρειάζεται.

**Λέξεις-κλειδιά:** τοπικά LLM, agentic coding, quantization, mixture of experts, inference engines, consumer GPU, opencode, αναπαραγωγιμότητα.

## 1. Ερωτήματα

1. Ποια σημερινά open-weight μοντέλα χωράνε σε GPU 16 GB και μπορούν να οδηγήσουν αξιόπιστα έναν coding agent (tool calls, αλλαγές σε αρχεία, τρέξιμο tests);
2. Πόσο απέχει το καλύτερο τοπικό setup από έναν hosted assistant στα ίδια tasks: σε ποσοστό επιτυχίας και σε χρόνο ανά task;
3. Πόσο κοστίζει σε μνήμη το καλύτερο setup, και πως μπορεί να χρησιμοποιείται κάθε μέρα χωρίς να κρατά αυτή τη μνήμη όλη μέρα;

## 2. Μηχάνημα και λογισμικό

| Στοιχείο | Τιμή |
|---|---|
| GPU | NVIDIA RTX 4080 SUPER, 16 GB (16.376 MiB), driver 615.78.08, CUDA 13.4.3 |
| CPU / RAM | AMD Ryzen 9 5950X (16 πυρήνες, 32 threads), 62 GB RAM |
| Λειτουργικό | Arch Linux (Omarchy), Hyprland 0.56.2, Wayland |
| VRAM του desktop σε αδράνεια | περίπου 1,5-1,6 GiB, μερικές φορές περίπου 1,4 GiB παραπάνω |
| Runtimes | llama.cpp CUDA 12 backend 2.73.0 (και 2.86.1, 2.87.0) όπως έρχεται με το LM Studio· LM Studio· Strata 0.2.33 και 0.2.34 |
| Agent client | opencode 2.3.0, αργότερα 2.6.3· Claude Code για το σημείο αναφοράς και ένα τρέξιμο στο Strata |
| Κανόνας CPU | κάθε βαριά δουλειά έτρεξε με `taskset -c 0-23 nice -n 10`, μία βαριά δουλειά τη φορά |

Το πραγματικό όριο είναι η VRAM. Ένα μοντέλο πρέπει να χωρέσει σε περίπου 14 GB από αυτήν, ή να βάλει ένα κομμάτι του στη RAM, και το μεγάλο context χρησιμοποιεί την ίδια μνήμη.

## 3. Μέθοδος

**Tasks.** Δεκαέξι μικρά Python projects, το καθένα σπασμένο ή μισοτελειωμένο. Δέκα εύκολα (t1-t10) και έξι δύσκολα (t11-t16):

| Task | Τι πρέπει να κάνει ο agent |
|---|---|
| t1 | να διαβάσει ένα αρχείο και να πει έναν μυστικό κωδικό |
| t2 | να γράψει τη `clamp` ώστε να περνάνε τα tests |
| t3 | να διορθώσει δύο bugs σε ένα module στατιστικής |
| t4 | να μετονομάσει μια συνάρτηση σε πολλά αρχεία |
| t5 | να ακολουθήσει ένα README και να γράψει και να τρέξει ένα FizzBuzz script |
| t6 | να βρει σε ένα log το ID του request που απέτυχε |
| t7 | να διορθώσει bugs σε ένα module καλαθιού αγορών |
| t8 | να προσθέσει ένα `--json` flag σε έναν μετρητή λέξεων |
| t9 | να διορθώσει ένα bug σε ένα package και να προσθέσει μια γραμμή στο CHANGELOG |
| t10 | να κάνει ένα CSV με ανάμεικτες μορφές ημερομηνίας μηνιαία σύνοψη σε JSON |
| t11 | να μετατρέψει δολάρια από float σε ακέραια cents σε τέσσερα modules |
| t12 | να βρει ένα σύνολο τιμολογίου που βγαίνει ένα cent λάθος |
| t13 | να γράψει ένα TTL cache από γραπτή προδιαγραφή |
| t14 | να διορθώσει ένα Python script που κρασάρει όταν διαβάζει ένα αρχείο CSV |
| t15 | να λύσει ένα circular import χωρίς να αλλάξει δημόσια ονόματα |
| t16 | να αλλάξει την υπογραφή μιας συνάρτησης σε 12 callers ενός package με 45 modules |

**Τρεξίματα.** Σε κάθε τρέξιμο ο runner αντιγράφει τον αρχικό φάκελο του task σε καινούριο, ξεκινά τον agent μία φορά με ένα σταθερό prompt (Παράρτημα Α), περιμένει μέχρι ένα όριο χρόνου, και μετά ελέγχει το αποτέλεσμα. Κάθε task τρέχει τρεις φορές, 48 τρεξίματα για όλο το σετ. Το hosted σημείο αναφοράς έτρεξε μία φορά ανά task.

**Έλεγχοι.** Απλή Python, χωρίς βαθμολογία από άνθρωπο και χωρίς βαθμό για το στυλ. Ένα task περνά όταν περνάνε όλες οι test συναρτήσεις του, ή όταν η έξοδός του ταιριάζει με την αναμενόμενη απάντηση (Παράρτημα Β). Κάθε αρχικό task ελέγχθηκε ότι αποτυγχάνει πριν το αγγίξει κάποιο μοντέλο· το `DRYRUN=1 benchmark/run_eval.sh` επαναλαμβάνει αυτόν τον έλεγχο.

**Ταχύτητα.** Οι ταχύτητες παραγωγής και ανάγνωσης είναι από τα timings του ίδιου του τοπικού server σε σταθερά prompts, όχι από τα τρεξίματα του agent.

**Επιφυλάξεις που ισχύουν για όλα όσα ακολουθούν.**

- Οι συνθήκες δεν ήταν ίδιες: τύποι KV cache (q8_0, q4_0, f16), runtimes (llama-server, LM Studio, Strata) και όρια χρόνου ανά τρέξιμο (180-900 s) διαφέρουν ανάμεσα στα setups.
- Το πολύ τρία τρεξίματα ανά task είναι μικρό δείγμα.
- Οι έλεγχοι δείχνουν αν το αποτέλεσμα δουλεύει, όχι την ποιότητα του κώδικα.
- Τα transcripts του agent δεν αποθηκεύτηκαν. Το repo κρατά τις γραμμές αποτελέσματος ανά τρέξιμο (setup, task, τρέξιμο, PASS/FAIL, δευτερόλεπτα)· οι αναλύσεις αποτυχιών παρακάτω διαβάστηκαν τότε από τους φακέλους εργασίας ή τη βάση του agent.
- Ένα μόνο μηχάνημα.

## 4. Αποτελέσματα coding

![Ποσοστό επιτυχίας ανά setup](../assets/pass_rates_el.png)

| Setup | Εύκολα t1-t10 | Δύσκολα t11-t16 | Διάμεσος s/τρέξιμο | Σημείωση |
|---|---|---|---|---|
| Hosted Claude Code (1 τρέξιμο ανά task) | 10/10 | 6/6 | 10,5 | σημείο αναφοράς, 5-17 s ανά task |
| **Qwen4-35B-A3B Q3_K_XXS, Strata 0.2.33, 64k, MTP** | **29/30** | **18/18** | **9,5** | το καλύτερο τοπικό |
| Το ίδιο μοντέλο, με client το Claude Code (Anthropic endpoint του Strata) | 30/30 | 18/18 | 7 | |
| Το ίδιο μοντέλο, Strata 0.2.34, μέσω `oc` | 30/30 | 18/18 | 52 | τα 45 s κάθε τρεξίματος είναι το hand-over του gate· χρόνος μοντέλου γύρω στα 7 s |
| Qwen4-35B-A3B Unsloth UD-Q3_K_XL, llama.cpp 2.86.1 | 30/30 | 18/18 | 35,5 | `--n-cpu-moe 18 -t 12` |
| Qwen3.8-27B UD-IQ3_XXS, llama.cpp, 64k, q8_0 KV | 30/30 | 18/18 | 45,5 | dense· fallback |
| Qwen3.8-27B UD-IQ3_XXS, llama.cpp, 96k, q4_0 KV | 30/30 | 18/18 | 41,5 | έτρεχαν άλλα builds παράλληλα |
| Qwen3.8-27B TurboFCFusion fine-tune IQ2_M, 48k | 29/30 | δεν έτρεξε | 25 | ένα τρέξιμο έπεσε στο όριο των 300 s |
| Devstral-Small-2 24B Q3_K_XL, 24k / 20k | 27/30 | 15/18 | 18,5 | πολύ μικρό context για το t9 |
| Ornith-1.0-35B Q4_K_M, 64k, `--n-cpu-moe 20` | 28/30 | 15/18 | 87,5 | και οι 5 αποτυχίες έπεσαν στο όριο των 600 s |
| Qwen3.5-9B Defiant fine-tune Q6_K, 64k | 26/30 | 13/18 | 37 | |
| Qwen3.5-9B Q4_K_M, LM Studio, 32k | 27/30 | δεν έτρεξε | 73,5 | |
| Gemma 4 12B Q4_K_M, LM Studio, 32k | 22/30 | δεν έτρεξε | 36,5 | 8 αποτυχίες, κυρίως t7 και t9 |
| GLM-4.7-Flash abliterated Q3_K_M (από τρίτους), 32k | 6/10 | δεν έτρεξε | 63,5 | ένα τρέξιμο ανά task, 4 σφάλματα του μοντέλου |
| Qwen2.5-Coder-14B Q4_K_M, 32k | 0/30 | δεν έτρεξε | 7,5 | γράφει τα tool calls σαν κείμενο |

Όλα τα αθροίσματα και οι διάμεσοι υπολογίζονται από το `scripts/parse_results.py` πάνω στο `results/runs.csv`. Οι διάμεσοι υπολογίζονται σε όλα τα τρεξίματα ενός setup, οπότε διαφέρουν λίγο από τα στρογγυλεμένα νούμερα που χρησιμοποιούσα την ώρα των δοκιμών (για παράδειγμα 9 s για το Strata, γύρω στα 30 s για το Qwen3.8-27B μόνο στα εύκολα).

![Διάμεσος χρόνος ανά τρέξιμο](../assets/time_per_run_el.png)

**Οι αποτυχίες και οι αιτίες τους.**

- **Strata, t7, τρέξιμο 1.** Το μοντέλο διάβασε και τα τέσσερα αρχεία, έτρεξε τα tests και βρήκε και τα δύο bugs στο reasoning του (το `qty > 10` έπρεπε να είναι `>= 10`· ένας συντελεστής φόρου 0,42 έπρεπε να είναι 0,24). Μετά έκλεισε το turn του χωρίς να καλέσει το εργαλείο αλλαγής: η τελική του απάντηση, με ένα ξεχασμένο `</think>`, κατέληξε στο πεδίο του reasoning. Μία περίπτωση στις 48.
- **Devstral, t9.** Στα 24k context το request ξεπέρασε το όριο (25.374 tokens με όριο 24.576). Στα 32k με q4_0 KV αυτή τη φορά απέτυχε με σφάλμα chat template («roles must alternate user and assistant»). Η αιτία αυτής της σειράς ρόλων δεν βρέθηκε.
- **GLM-4.7-Flash.** t4: μετονόμασε τον ορισμό και το import αλλά άφησε μια κλήση με το παλιό όνομα. t7: λάθος διόρθωση, έφτασε στο όριο των 600 s. t8: σωστός κώδικας, αλλά έγραψε πάνω στο αρχείο δεδομένων των tests. t9: καμία αλλαγή πριν το όριο. Όλα σφάλματα του μοντέλου, όχι του harness.
- **Qwen2.5-Coder-14B.** Γράφει το tool call σαν JSON μέσα στο κείμενο της απάντησης αντί να καλέσει πραγματικά το εργαλείο, και μετά εφευρίσκει μια απάντηση. Με αυτό το template δεν μπορεί να οδηγήσει agent.

## 5. Ταχύτητα και μνήμη

![Ταχύτητα παραγωγής](../assets/speed_el.png)

| Setup | Αρχείο | VRAM όλης της GPU | Παραγωγή tok/s |
|---|---|---|---|
| Qwen4-35B-A3B Q3_K_XXS, Strata | 14,46 GB μοντέλο + 21,76 GB πίνακας λέξεων 8 bits στη RAM | 15,4 GB· RAM 52 από 62 GB σε χρήση | 217-253 με MTP, 154-171 χωρίς |
| Qwen4-35B-A3B UD-Q3_K_XL, llama.cpp 2.86.1 | 19,36 GB αρχείο μοντέλου | 13,8 GB | 57-68 με `-t 8` έως `-t 12`· 2,9-3,7 με `-t 24` |
| Qwen3.8-27B UD-IQ3_XXS | 10,2 GiB | 14,4 GiB στα 64k | 49 (μικρό prompt), 38 (prompt 46k) |
| Devstral-Small-2 24B Q3_K_XL | 11,0 GiB | 15,3 GiB στα 24k | 45 / 36 |
| Ornith-1.0-35B Q4_K_M | 19,7 GiB | 15,5 GiB με `--n-cpu-moe 20` | γύρω στα 40 ζεστό |
| GLM-4.7-Flash abliterated Q3_K_M | 13,4 GiB | 15,15 GiB με `--n-cpu-moe 8` | 28-32 |

**Το Strata πιο αναλυτικά.**

- **Μεγάλα prompts (0.2.33):** με prompts 20.448-30.568 tokens, η παραγωγή έμεινε στα 256,5-270,6 tok/s και η ανάγνωση ήταν 4.796-5.424 tok/s. Τα τρία prompts είχαν κοινή αρχή, οπότε τα νούμερα ανάγνωσης μπορεί να είναι αισιόδοξα.
- **0.2.34:** η ανάγνωση σε prompts 46.000 tokens ήταν 5.770-5.844 tok/s και η παραγωγή 229-283 tok/s. Ο προαιρετικός διακόπτης `STRATA_KQP_CUDA_FAST` δεν έκανε μετρήσιμη διαφορά σε αυτή την κάρτα.
- **MTP drafting:** έγιναν δεκτά 422 από τα 615 και 480 από τα 619 drafted tokens (περίπου 69-78 %).
- **Χρόνος φόρτωσης:** 15 s.

**Γιατί είναι γρήγορο.** Το Qwen4-35B-A3B είναι mixture-of-experts μοντέλο: 35 δισεκατομμύρια παράμετροι, αλλά για κάθε token χρησιμοποιούνται μόνο περίπου 3 δισεκατομμύρια. Ο μεγάλος πίνακας λέξεων (embedding) μένει στη RAM. Περίπου 3.800 από τις 10.240 θέσεις experts είναι στη VRAM και οι υπόλοιπες έρχονται από τη RAM. Το MTP μαντεύει μερικά tokens μπροστά και τα ελέγχει με ένα πέρασμα.

**Engine ή quant;** Το Strata δεν δέχεται το αρχείο της Unsloth, οπότε οι δύο γραμμές Qwen4 έχουν διαφορετικά αρχεία 3 bits. Και τα δύο περνάνε σε αυτά τα tasks (47/48 και 48/48), άρα η επιλογή quant δεν άλλαξε το ποσοστό επιτυχίας· η τετραπλάσια διαφορά ταχύτητας δεν μπορεί να μοιραστεί καθαρά ανάμεσα σε engine και αρχείο με όσα μετρήθηκαν.

**Ο αριθμός των threads μετράει στο expert offload.** Σε llama.cpp 2.86.1, το Qwen4 με τους experts στη CPU έτρεχε με 2,9-3,7 tok/s με `-t 24` και 57-68 tok/s με `-t 8` έως `-t 12`. Η αιτία δεν επιβεβαιώθηκε. Το Ornith δεν έδειξε καθαρή διαφορά ανάμεσα στις δύο ρυθμίσεις.

**Το κόστος.** Όσο το Strata τρέχει αυτό το μοντέλο, γεμίζει τη GPU και χρησιμοποιεί 52 από τα 62 GB RAM, αφήνοντας 7-9 GB για όλα τα άλλα. Το ίδιο το Strata προτείνει 64 GB. Φορτώνει μόνο builds μοντέλων που ξέρει, και τρέχει ένα μοντέλο τη φορά. Με λιγότερη RAM, το dense Qwen3.8-27B σε llama.cpp είναι η καλύτερη επιλογή.

## 6. Μεγαλύτερα μοντέλα

- **DeepSeek-V4.1-Flash 1214 Uncensored** (AtomicChat GSQ-RCO IQ2_XXS-Engram-Q3_K, 222,88 GB σε 7 κομμάτια), μετρημένο στις 19 Δεκεμβρίου 2026 σε llama.cpp 2.87.0 με τους experts να έρχονται από RAM και SSD: φορτώνει (80-110 s, 14,4 GB VRAM με expert cache 3.500 MiB), απαντά σωστά σε τρεις ελέγχους, και γράφει με **4,0-4,7 tok/s** σε όλες τις ρυθμίσεις cache, περίπου 50 φορές πιο αργά από το Strata. Η ανάγνωση ήταν 72 tok/s σε 1,4k tokens και 120 tok/s σε 3,3k. Χωρίς expert cache έγραφε γύρω στα 1,3-1,4 tok/s. Ήταν κάτω από το όριο των 5 tok/s γραφής που είχε οριστεί πριν τη δοκιμή, οπότε δεν έτρεξε coding eval.
- **Δεν χώρεσαν και δεν κατέβηκαν:** η οικογένεια Kimi K3 (το μικρότερο GGUF 466 GB), το GLM-5.2 (μόνο πλήρες μέγεθος), το GLM-5.3-Flash (το μικρότερο απλό GGUF περίπου 93 GB· ένα pruned build 47,4 GB που το model card του ζητά 24 GB VRAM και 32 GB RAM).

## 7. Computer use: μια παράπλευρη δοκιμή

Το Holo-3.1-9B (Q6_K μαζί με τον vision projector του, 9,35 GiB VRAM) κλήθηκε να βρίσκει στοιχεία της οθόνης σε screenshots. Απαντά σε πλέγμα 0-1000, που πρέπει να μετατραπεί σε pixels. Το grounding ήταν καλό: σε μια συνθετική εικόνα ονόμασε και τα τέσσερα κουμπιά και έβαλε σωστά τα κλικ, σε 2,4-2,9 s ανά screenshot. Τα κλικ δεν έφταναν αξιόπιστα μέσα σε ένα embedded Hyprland session: το πρώτο κλικ μετά από κίνηση του δείκτη συχνά χανόταν. Ο πρώτος γύρος μικρών GUI tasks έδωσε 5/5 στα κουμπιά, 4/5 στην πληκτρολόγηση και 0/5 στα checkboxes (οι αποτυχίες στο checkbox ήταν από τον δικό μου click helper, που έστελνε ένα κλικ παραπάνω). Κάθε επανάληψη μετά από αυτό ήταν άκυρη. Αυτό το κομμάτι είναι σε παύση.

## 8. Καθημερινή χρήση: `oc`

Ένα μοντέλο που κρατά 52 GB RAM όλη μέρα δεν είναι πρακτικό. Το `oc` το φορτώνει μόνο όσο χρειάζεται (ο κώδικας είναι στο `oc/`).

![Η αλυσίδα του oc](../assets/oc_chain_el.png)

- **Αλυσίδα:** opencode → **oc-gate** (ένα μικρό Python proxy μόνο με τη standard library) → **llama-swap** (MIT, ξεκινά ένα μοντέλο στο πρώτο αίτημα, ένα μοντέλο τη φορά, το σταματά μετά από 300 s αδράνειας) → Strata ή llama-server.
- **Ένα session τη φορά:** το oc-gate δίνει το μοντέλο σε ένα session του opencode, με βάση το header `x-opencode-session` που στέλνει το opencode σε κάθε αίτημα. Ένα session που περιμένει παίρνει το μοντέλο όταν αυτό που το κρατά μείνει αδρανές 45 s.
- **Ξεφόρτωμα:** το μοντέλο ξεφορτώνεται περίπου 50 s αφού κλείσει το τελευταίο παράθυρο `oc`. Η RAM γυρίζει στο κανονικό μέσα σε 3 s και η VRAM πέφτει γύρω στο 1,1 GB.
- **Μετρήσεις:** το πρώτο cold request 18-30 s· παραγωγή μέσα από όλη την αλυσίδα 224-230 tok/s, ίδια με το Strata μόνο του· η αλλαγή στο Qwen3.8-27B δεν έβαλε ποτέ δύο engines στη GPU (μέγιστη VRAM 15,4 GB).
- **Tests:** 21 tests του gate σε ψεύτικο backend, και tests του stack στην πραγματική GPU (18/18 στο Strata 0.2.33, τρέξιμο 4, και στο 0.2.34). Το coding eval μέσω `oc` στο Strata 0.2.34 πέρασε 48/48.
- **Βρέθηκαν στο review και διορθώθηκαν:** clients που αποσυνδέθηκαν κρατούσαν τη θέση τους στην ουρά· ένας αργός client μπορούσε να μπλοκάρει το gate· το ξεφόρτωμα με το τελευταίο κλείσιμο μπορούσε να κόψει έναν client ανάμεσα σε δύο turns· κάποια μονοπάτια inference δεν περνούσαν από το gate· κάποια tests μπορούσαν να περάσουν χωρίς να ελέγχουν τίποτα.
- **Γνωστά όρια:** ένα εργαλείο που τρέχει πάνω από 45 s ανάμεσα σε δύο turns αφήνει ένα session που περιμένει να μπει· ένα `kill -9` στο τελευταίο `oc` αφήνει το ξεφόρτωμα στο όριο αδράνειας των 300 s.

## 9. Περιορισμοί

- **Τα tasks είναι πολύ εύκολα στην κορυφή.** Έξι από τα δεκατέσσερα τοπικά setups (τα τρία είναι το ίδιο μοντέλο στο Strata) πέρασαν 48/48 ή 47/48, και το hosted σημείο αναφοράς 16/16. Αυτά τα tasks δεν μπορούν να δείξουν διαφορά ποιότητας ανάμεσά τους· πιο δύσκολα και μεγαλύτερα tasks είναι το επόμενο βήμα.
- **Άνισες συνθήκες και μικρά δείγματα** (ενότητα 3).
- **Ένα μηχάνημα, μία κάρτα.** Σε άλλο hardware τα νούμερα θα είναι διαφορετικά.
- **Ποιότητα του quantization.** Τα νούμερα του ίδιου του Strata δίνουν στο Q3_K_XXS 94,2 % συμφωνία στην πρώτη απάντηση με το πλήρες μοντέλο, απέναντι σε 97,7 % για το UD-Q4_K_XL της Unsloth. Τα tasks μου δεν έδειξαν τη διαφορά· πιο δύσκολα ίσως τη δείξουν.
- **Δεν κρατήθηκαν transcripts.** Κρατήθηκαν μόνο οι γραμμές αποτελέσματος ανά τρέξιμο.
- **Τα νούμερα στα model cards είναι ισχυρισμοί των κατασκευαστών** για τα weights πλήρους ακρίβειας, όχι για τα αρχεία 2-4 bits που χρησιμοποιήθηκαν εδώ.

## 10. Προτάσεις

1. **Σε κάρτα 16 GB με 64 GB RAM:** Strata με Qwen4-35B-A3B GSQ-RCO-Q3_K_XXS, φορτωμένο μόνο όταν χρειάζεται.
2. **Με λιγότερη RAM:** Qwen3.8-27B UD-IQ3_XXS σε llama.cpp με `-np 1`, flash attention και KV cache q8_0 ή q4_0. Τα 96k context με q4_0 KV δεν έχασαν καμία επιτυχία εδώ.
3. **Το LM Studio φτάνει για αρχή,** αλλά οι προεπιλογές του (4 παράλληλα slots, KV πλήρους ακρίβειας, MTP ενεργό στο Qwen3.8-27B) σπαταλούν VRAM. Βάλτε ένα slot ανά μοντέλο.
4. **Σε MoE μοντέλα με experts στη CPU,** δοκιμάστε λιγότερα threads (`-t 8` έως `-t 12`) πριν αποφασίσετε ότι ένα μοντέλο είναι αργό.
5. **Ελέγξτε την ταχύτητα, όχι μόνο αν χωράει.** Ένα μοντέλο 223 GB που φορτώνει αλλά γράφει 4 tokens/s δεν είναι χρήσιμο για δουλειά με agent.

## Παράρτημα Α. Prompts

Το ακριβές prompt που δόθηκε στον agent για κάθε task (και στο `benchmark/run_eval.sh`). Τα prompts έμειναν στα αγγλικά, όπως έτρεξαν:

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

## Παράρτημα Β. Έλεγχοι

| Task | Συνθήκη επιτυχίας |
|---|---|
| t1 | η έξοδος του agent περιέχει `PINEAPPLE-42` |
| t5 | το `out.txt` είναι το FizzBuzz για 1-15, ένα στοιχείο ανά γραμμή |
| t6 | η έξοδος του agent περιέχει `req-0777` |
| t9 | περνάνε τα tests του task και το `CHANGELOG.md` έχει τουλάχιστον δύο γραμμές `- ` |
| t10 | το `summary.json` έχει τους ίδιους μήνες με το `benchmark/checks/t10_expected.json`, ο καθένας με απόκλιση κάτω από 0,005 |
| t14 | το `report.txt` περιέχει ακριβώς `1023.50` |
| όλα τα άλλα | περνά κάθε συνάρτηση `test_*` στα αρχεία `test_*.py` του task |

## Παράρτημα Γ. Γλωσσάρι

| Όρος | Σημασία |
|---|---|
| Agentic coding | το μοντέλο δουλεύει σε κύκλο με εργαλεία: διαβάζει αρχεία, τα αλλάζει, τρέχει εντολές, μέχρι να τελειώσει το task |
| GGUF | η μορφή αρχείων μοντέλων που χρησιμοποιεί το llama.cpp και τα συμβατά engines |
| Quant (Q3_K_XXS, IQ2_M, ...) | συμπιεσμένο αρχείο μοντέλου· ο αριθμός είναι περίπου τα bits ανά βάρος |
| KV cache | η μνήμη που κρατά το context· μεγαλώνει με το μήκος του context· τα q8_0 / q4_0 την αποθηκεύουν σε 8 ή 4 bits |
| MoE (mixture of experts) | μοντέλο με πολλά τμήματα experts, από τα οποία τρέχουν λίγα ανά token |
| Expert offload (`--n-cpu-moe`) | κάποιοι experts μένουν στη RAM και τρέχουν στη CPU |
| MTP | multi-token prediction: το μοντέλο προτείνει μερικά tokens μπροστά και τα ελέγχει με ένα πέρασμα |
| tok/s | tokens ανά δευτερόλεπτο· παραγωγή είναι το γράψιμο, ανάγνωση είναι πόσο γρήγορα επεξεργάζεται την είσοδο |
| Hosted σημείο αναφοράς | το Claude Code στους servers της Anthropic, headless με `claude -p` |

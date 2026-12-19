#!/usr/bin/env python3
"""Draw the charts in assets/ (English and Greek) from results/runs.csv and the speed figures below.

Usage: python3 scripts/charts.py      (needs Pillow; fonts are the bundled JetBrains Mono in assets/fonts)
Speed figures come from the measurement tables in reports/SMX-WP-2026-01_EN.md (section 5); they are copied here by hand
because the server timing logs are not part of this repo.
"""
import csv, statistics
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
A = ROOT / "assets"
FONT = {k: str(A / "fonts" / f"JetBrainsMono-{k}.ttf") for k in ("Regular", "Medium", "Bold")}
BG, PANEL, LINE = (17, 21, 19), (27, 35, 29), (48, 58, 50)
FG, DIM, ACC, RED, AMB = (238, 240, 232), (160, 171, 162), (194, 246, 109), (240, 110, 100), (240, 190, 90)


def f(w, s): return ImageFont.truetype(FONT[w], s)


T = {
    "en": dict(
        pass_title="Pass rate per setup (passes / runs, 16 tasks x up to 3 runs)",
        pass_note="Hosted Claude Code ran once per task. Rows without hard tasks ran only t1-t10.",
        speed_title="Generation speed on the RTX 4080 SUPER (tokens/s, ranges as measured)",
        speed_note="Strata with MTP drafting. The llama.cpp Qwen4 row is a different 3-bit file, not a pure engine comparison.",
        time_title="Median seconds per run (from results/runs.csv)",
        time_note="Different caps and conditions per setup. Strata 0.2.34 through oc includes a 45 s hand-over per run.",
        oc_title="oc: one model, loaded on demand, shared by every opencode window",
        oc_note="Loads in 18-30 s on the first request; unloads after the last window closes or 300 s idle.",
        easy="easy", hard="hard",
    ),
    "el": dict(
        pass_title="Ποσοστό επιτυχίας ανά setup (επιτυχίες / τρεξίματα, 16 tasks x έως 3)",
        pass_note="Το hosted Claude Code έτρεξε μία φορά ανά task. Όσα δεν έχουν δύσκολα έτρεξαν μόνο τα t1-t10.",
        speed_title="Ταχύτητα παραγωγής στην RTX 4080 SUPER (tokens/s, εύρος όπως μετρήθηκε)",
        speed_note="Strata με MTP. Η γραμμή Qwen4 σε llama.cpp είναι άλλο αρχείο 3 bits, όχι καθαρή σύγκριση engine.",
        time_title="Διάμεσος χρόνος ανά τρέξιμο σε δευτερόλεπτα (από το results/runs.csv)",
        time_note="Διαφορετικά όρια και συνθήκες. Το Strata 0.2.34 μέσω oc περιλαμβάνει 45 s παράδοσης ανά τρέξιμο.",
        oc_title="oc: ένα μοντέλο, φορτώνει όταν χρειάζεται, κοινό για κάθε παράθυρο opencode",
        oc_note="Φορτώνει σε 18-30 s στο πρώτο αίτημα· ξεφορτώνει όταν κλείσει το τελευταίο παράθυρο ή μετά από 300 s αδράνειας.",
        easy="εύκολα", hard="δύσκολα",
    ),
}

SHORT = {
    "hosted-claude-code": "Hosted Claude Code",
    "strata-0.2.33": "Qwen4-35B-A3B · Strata 0.2.33",
    "claude-code-on-strata": "Claude Code → Strata",
    "strata-0.2.34-oc": "Strata 0.2.34 via oc",
    "qwen4-unsloth-llamacpp": "Qwen4-35B-A3B · llama.cpp",
    "qwen3.8-27b-64k": "Qwen3.8-27B · 64k q8",
    "qwen3.8-27b-96k": "Qwen3.8-27B · 96k q4_0",
    "davidau-27b-iq2m": "Qwen3.8-27B fine-tune IQ2_M",
    "defiant-9b": "Qwen3.5-9B Defiant",
    "devstral-24b": "Devstral-Small-2 24B",
    "ornith-35b": "Ornith-1.0-35B",
    "qwen3.5-9b": "Qwen3.5-9B (LM Studio)",
    "gemma-4-12b": "Gemma 4 12B",
    "glm-4.7-flash": "GLM-4.7-Flash",
    "qwen2.5-coder-14b": "Qwen2.5-Coder-14B",
}
# generation tok/s ranges (low, high) as measured; sources in reports/SMX-WP-2026-01_EN.md section 5
SPEED = [
    ("Qwen4-35B-A3B · Strata (MTP)", 217, 253, True),
    ("Qwen4-35B-A3B · Strata via oc", 224, 230, True),
    ("Qwen4-35B-A3B · llama.cpp -t 8..12", 57, 68, False),
    ("Qwen3.8-27B · llama.cpp", 38, 49, False),
    ("Devstral-Small-2 24B", 36, 45, False),
    ("Ornith-1.0-35B (warm)", 40, 40, False),
    ("GLM-4.7-Flash", 28, 32, False),
    ("DeepSeek-V4.1-Flash 1214 (streamed)", 4.0, 4.7, False),
]


def frame(w, h, title, note):
    im = Image.new("RGB", (w, h), BG); d = ImageDraw.Draw(im)
    d.text((40, 30), title, font=f("Bold", 24), fill=FG)
    d.text((40, h - 46), note, font=f("Regular", 16), fill=DIM)
    d.rectangle([0, h - 6, w, h], fill=ACC)
    return im, d


def runs():
    return list(csv.DictReader(open(ROOT / "results" / "runs.csv")))


def pass_chart(lang):
    t = T[lang]; rs = runs(); order = list(SHORT)
    W, rowh = 1400, 44; H = 120 + rowh * len(order) + 70
    im, d = frame(W, H, t["pass_title"], t["pass_note"])
    x0, x1 = 470, W - 260
    for i, sid in enumerate(order):
        y = 100 + i * rowh
        r = [x for x in rs if x["setup"] == sid]
        e = [x for x in r if int(x["task"][1:]) <= 10]; h = [x for x in r if int(x["task"][1:]) > 10]
        ok = sum(x["result"] == "PASS" for x in r); n = len(r)
        d.text((40, y + 8), SHORT[sid], font=f("Medium", 19), fill=ACC if sid == "strata-0.2.33" else FG)
        d.rectangle([x0, y + 8, x1, y + 32], fill=PANEL)
        col = ACC if ok == n else (AMB if ok / n >= .8 else RED)
        d.rectangle([x0, y + 8, x0 + (x1 - x0) * ok / n, y + 32], fill=col)
        es = f"{sum(x['result']=='PASS' for x in e)}/{len(e)}"; hs = f"{sum(x['result']=='PASS' for x in h)}/{len(h)}" if h else "—"
        d.text((x1 + 16, y + 8), f"{ok}/{n}", font=f("Bold", 19), fill=FG)
        d.text((x1 + 100, y + 11), f"{es} · {hs}", font=f("Regular", 15), fill=DIM)
    d.text((x1 + 100, 78), f"{t['easy']} · {t['hard']}", font=f("Regular", 14), fill=DIM)
    im.save(A / f"pass_rates_{lang}.png")


def speed_chart(lang):
    t = T[lang]; W, rowh = 1400, 52; H = 120 + rowh * len(SPEED) + 70
    im, d = frame(W, H, t["speed_title"], t["speed_note"])
    x0, x1, mx = 520, W - 170, 260
    for i, (lab, lo, hi, best) in enumerate(SPEED):
        y = 100 + i * rowh
        d.text((40, y + 10), lab, font=f("Medium", 19), fill=ACC if best else FG)
        d.rectangle([x0, y + 10, x1, y + 36], fill=PANEL)
        d.rectangle([x0, y + 10, x0 + (x1 - x0) * lo / mx, y + 36], fill=ACC if best else DIM)
        if hi > lo:
            d.rectangle([x0 + (x1 - x0) * lo / mx, y + 10, x0 + (x1 - x0) * hi / mx, y + 36], fill=(120, 150, 80) if best else (95, 100, 95))
        lbl = f"{lo:g}-{hi:g}" if hi != lo else f"~{lo:g}"
        d.text((x1 + 16, y + 10), lbl, font=f("Bold", 19), fill=FG)
    im.save(A / f"speed_{lang}.png")


def time_chart(lang):
    t = T[lang]; rs = runs(); order = [s for s in SHORT if s != "qwen2.5-coder-14b"]
    med = {s: statistics.median(int(x["seconds"]) for x in rs if x["setup"] == s) for s in order}
    order.sort(key=lambda s: med[s])
    W, rowh = 1400, 44; H = 120 + rowh * len(order) + 70
    im, d = frame(W, H, t["time_title"], t["time_note"])
    x0, x1, mx = 470, W - 150, 100
    for i, s in enumerate(order):
        y = 100 + i * rowh; v = med[s]
        d.text((40, y + 8), SHORT[s], font=f("Medium", 19), fill=ACC if s == "strata-0.2.33" else FG)
        d.rectangle([x0, y + 8, x1, y + 32], fill=PANEL)
        d.rectangle([x0, y + 8, x0 + (x1 - x0) * min(v, mx) / mx, y + 32], fill=ACC if s in ("strata-0.2.33", "claude-code-on-strata") else DIM)
        d.text((x1 + 16, y + 8), f"{v:g} s", font=f("Bold", 19), fill=FG)
    im.save(A / f"time_per_run_{lang}.png")


def oc_chart(lang):
    t = T[lang]; W, H = 1400, 330
    im, d = frame(W, H, t["oc_title"], t["oc_note"])
    steps = [("opencode", "x-opencode-session"), ("oc-gate :8090", "one session at a time"),
             ("llama-swap :8091", "start / swap / ttl 300 s"), ("Strata", "Qwen4-35B-A3B Q3_K_XXS")]
    bw, gap = 290, 46
    for i, (a, b) in enumerate(steps):
        x = 40 + i * (bw + gap); y = 120
        d.rectangle([x, y, x + bw, y + 110], fill=PANEL, outline=ACC if i == 3 else LINE, width=2)
        d.text((x + 18, y + 22), a, font=f("Bold", 22), fill=ACC if i == 3 else FG)
        d.text((x + 18, y + 66), b, font=f("Regular", 15), fill=DIM)
        if i < 3:
            ax = x + bw + 8; d.line([ax, y + 55, ax + gap - 16, y + 55], fill=ACC, width=3)
            d.polygon([(ax + gap - 16, y + 48), (ax + gap - 6, y + 55), (ax + gap - 16, y + 62)], fill=ACC)
    im.save(A / f"oc_chain_{lang}.png")


if __name__ == "__main__":
    for lang in ("en", "el"):
        pass_chart(lang); speed_chart(lang); time_chart(lang); oc_chart(lang)
    print("charts written to", A)

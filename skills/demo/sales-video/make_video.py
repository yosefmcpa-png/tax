#!/usr/bin/env python3
"""
סרטון מכירה — Tax Solver (1920×1080, 25fps).

  python make_video.py                 # תזמון לפי התסריט + מוזיקה מקורית + אפקטים → sales-video.mp4
  python make_video.py --voice voice/  # (בהמשך) קבצי קריינות סצנה-1..5 → תזמון לפי הקול, מוזיקה מונמכת מתחת לקול

המוזיקה והאפקטים נוצרים כאן בקוד (numpy/scipy) — אין זכויות יוצרים של צד שלישי.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import scipy.io.wavfile as wavf
from scipy.signal import butter, sosfilt

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
FPS, SR = 25, 44100

# ── תסריט: קריינות לכל סצנה (משמשת גם ככתוביות) ומשך לפי קצב קריאה ────────────
SCENES = [
    {"id": "s1", "dur": 10.0, "say": ["מודל בינה מלאכותית כללי ענה נכון על 34 מתוך 40 שאלות מס.", "נשמע טוב.",
                                      "עד שאחת מהשש האחרות נכנסת לחוות דעת."]},
    {"id": "s2", "dur": 12.0, "say": ["דוגמה אמיתית מהמבחן: רווח ממכירת אג״ח שקלית לא צמודה.", "המודל ענה 25%.",
                                      "לפי סעיף 91(ב)(3) לפקודה, השיעור הוא 15%."]},
    {"id": "s3", "dur": 11.0, "say": ["Tax Solver עובד אחרת.", "הוא קורא את נוסח הסעיף לפני שהוא מצטט.",
                                      "מחשב במחשבונים שנבדקו מול החוק.", "ובודק כל תוצר לפני שהוא יוצא מהמשרד."]},
    {"id": "s4", "dur": 15.0, "say": ["במבחן עצמאי של 40 שאלות קשות הוא ענה נכון על כולן.",
                                      "בבדיקת צוות אדום הוא חסם את כל עשר הטיוטות השגויות.",
                                      "וכל בוקר הוא מתעדכן מול מאגר החקיקה של הכנסת ומול רשומות."]},
    {"id": "s5", "dur": 12.0, "say": ["Tax Solver. תשובה שבודקת את עצמה מול החוק.", "אני יוסף מזרחי, רואה חשבון.",
                                      "אשמח להראות לכם הדגמה על שאלות אמיתיות מהמשרד שלכם."]},
]


def timeline() -> dict:
    t, scenes, caps = 0.0, [], []
    for sc in SCENES:
        scenes.append({"id": sc["id"], "start": t, "dur": sc["dur"]})
        words = [len(s.split()) for s in sc["say"]]
        usable = sc["dur"] - 0.8
        st = t + 0.3
        for s, w in zip(sc["say"], words):
            d = usable * w / sum(words)
            caps.append({"start": round(st, 2), "end": round(st + d, 2), "text": s})
            st += d
        t += sc["dur"]
    return {"scenes": scenes, "captions": caps, "total": t}


# ── מוזיקה מקורית: פד חם + ארפג'יו + בס + פעימה עדינה מהסצנה השלישית ─────────
def note(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def lp(x, f):
    return sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)


def hp(x, f):
    return sosfilt(butter(2, f, "high", fs=SR, output="sos"), x)


def env(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr)
    return e


def music(total: float, meta: dict) -> np.ndarray:
    n = int(total * SR)
    out = np.zeros(n)
    bpm = 92
    beat = 60 / bpm
    bar = 4 * beat
    # Cmaj9 – Am9 – Fmaj7(9) – G6/9  (two bars each)
    chords = [[48, 55, 59, 62, 64], [45, 52, 55, 59, 60], [41, 48, 52, 55, 57], [43, 50, 54, 57, 59]]
    chords[3] = [43, 50, 52, 57, 59]
    t_all = np.arange(n) / SR
    k = 0
    pos = 0.0
    while pos < total:
        ch = chords[k % 4]
        dur = 2 * bar
        i0, i1 = int(pos * SR), min(n, int((pos + dur + 1.2) * SR))
        tt = t_all[i0:i1] - pos
        seg = np.zeros(i1 - i0)
        for m in ch[1:]:
            for det in (-0.08, 0.08):
                f = note(m + det)
                seg += np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(4 * np.pi * f * tt)
        seg *= env(len(seg), 1.4, 1.4) * 0.035
        out[i0:i1] += seg
        # bass
        for b in range(2):
            for half in (0, 2):
                s0 = pos + b * bar + half * beat
                j0, j1 = int(s0 * SR), min(n, int((s0 + beat * 1.8) * SR))
                if j0 >= n:
                    continue
                tb = t_all[j0:j1] - s0
                out[j0:j1] += 0.11 * np.sin(2 * np.pi * note(ch[0] - 12 + 12) * tb) * np.exp(-tb * 1.6)
        # arpeggio (eighths)
        arp = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[4] + 12, ch[3] + 12, ch[2] + 12, ch[4] + 12, ch[3] + 12]
        for e8 in range(16):
            s0 = pos + e8 * beat / 2
            j0, j1 = int(s0 * SR), min(n, int((s0 + 0.9) * SR))
            if j0 >= n:
                continue
            tb = t_all[j0:j1] - s0
            f = note(arp[e8 % 8])
            vel = 0.05 if e8 % 2 == 0 else 0.032
            out[j0:j1] += vel * (np.sin(2 * np.pi * f * tb) + 0.3 * np.sin(6 * np.pi * f * tb)) * np.exp(-tb * 5.5)
        pos += dur
        k += 1
    out = lp(out, 5200)
    # soft beat from scene 3 to the end of scene 4
    s3 = next(s for s in meta["scenes"] if s["id"] == "s3")["start"]
    s5 = next(s for s in meta["scenes"] if s["id"] == "s5")["start"]
    rng = np.random.default_rng(7)
    b = s3
    while b < s5 - 0.1:
        j0 = int(b * SR); j1 = min(n, j0 + int(0.35 * SR))
        tb = t_all[j0:j1] - b
        out[j0:j1] += 0.16 * np.sin(2 * np.pi * (48 + 70 * np.exp(-tb * 28)) * tb) * np.exp(-tb * 9)
        h0 = int((b + beat) * SR); h1 = min(n, h0 + int(0.06 * SR))
        if h0 < n:
            out[h0:h1] += 0.018 * hp(rng.standard_normal(h1 - h0), 7000) * np.linspace(1, 0, h1 - h0)
        b += 2 * beat
    return out


# ── אפקטים ────────────────────────────────────────────────────────────────
def sfx(total: float, meta: dict) -> np.ndarray:
    n = int(total * SR)
    out = np.zeros(n)
    rng = np.random.default_rng(3)
    start = {s["id"]: s["start"] for s in meta["scenes"]}

    def put(at, sig):
        j0 = int(at * SR)
        if j0 >= n:
            return
        j1 = min(n, j0 + len(sig))
        out[j0:j1] += sig[: j1 - j0]

    def whoosh():
        m = int(0.55 * SR)
        x = rng.standard_normal(m)
        x = sosfilt(butter(2, [300, 2400], "band", fs=SR, output="sos"), x)
        return 0.05 * x * np.sin(np.linspace(0, np.pi, m)) ** 2

    def tick():
        m = int(0.025 * SR)
        tb = np.arange(m) / SR
        return 0.05 * np.sin(2 * np.pi * 2400 * tb) * np.exp(-tb * 220)

    def ding(f=1318.5):
        m = int(1.4 * SR)
        tb = np.arange(m) / SR
        return 0.07 * (np.sin(2 * np.pi * f * tb) + 0.4 * np.sin(2 * np.pi * 2 * f * tb)) * np.exp(-tb * 3.2)

    def thud():
        m = int(0.4 * SR)
        tb = np.arange(m) / SR
        return 0.22 * np.sin(2 * np.pi * (70 + 90 * np.exp(-tb * 30)) * tb) * np.exp(-tb * 11)

    def pop():
        m = int(0.12 * SR)
        tb = np.arange(m) / SR
        return 0.06 * np.sin(2 * np.pi * (900 - 2500 * tb) * tb) * np.exp(-tb * 40)

    for s in meta["scenes"][1:]:
        put(s["start"] - 0.25, whoosh())
    # counters
    for sid, at, dur, steps in (("s1", 0.4, 2.6, 34), ("s4", 0.4, 1.8, 20), ("s4", 4.5, 1.2, 10), ("s4", 8.3, 1.6, 19)):
        for i in range(steps):
            x = i / steps
            put(start[sid] + at + dur * (1 - (1 - x) ** (1 / 3)), tick())
    for k in range(6):                          # six wrong cells
        put(start["s1"] + 4.6 + k * 0.12, pop())
    put(start["s2"] + 4.2, thud() * 0.6)          # strike 25%
    put(start["s2"] + 6.4, ding())                # 15%
    for at in (1.9, 4.4, 6.9):                    # three steps light up
        put(start["s3"] + at, ding(987.8) * 0.6)
    put(start["s3"] + 7.6, thud())                # stamp
    put(start["s4"] + 12.2, ding(1568.0))         # daily update
    return out


def mixdown(meta: dict, voice: np.ndarray | None = None) -> Path:
    total = meta["total"]
    m = music(total, meta)
    m *= 0.55 if voice is not None else 1.0       # מקום לקריינות
    mix = m + sfx(total, meta)
    if voice is not None:
        v = np.zeros_like(mix); v[: min(len(v), len(voice))] = voice[: len(v)]
        mix += v
    n = len(mix)
    fade_in, fade_out = int(0.8 * SR), int(2.5 * SR)
    mix[:fade_in] *= np.linspace(0, 1, fade_in)
    mix[-fade_out:] *= np.linspace(1, 0, fade_out)
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.7
    stereo = np.stack([mix, np.roll(mix, int(0.012 * SR)) * 0.96], axis=1)
    p = BUILD / "audio.wav"
    wavf.write(p, SR, (stereo * 32767).astype(np.int16))
    return p


FORMATS = {"horizontal": ("video.html", 1920, 1080), "vertical": ("video_vertical.html", 1080, 1920)}


def build_html(meta: dict, fmt: str = "horizontal") -> Path:
    html = (HERE / FORMATS[fmt][0]).read_text().replace("__META__", json.dumps(meta, ensure_ascii=False))
    p = HERE / f"_render_{fmt}.html"   # ליד תיקיית fonts — נתיבים יחסיים
    p.write_text(html)
    return p


def render(html: Path, total: float, fmt: str = "horizontal", workers: int = 4) -> None:
    frames = int(total * FPS)
    fdir = BUILD / f"frames_{fmt}"
    import shutil
    shutil.rmtree(fdir, ignore_errors=True)
    fdir.mkdir(parents=True, exist_ok=True)
    per = -(-frames // workers)
    procs = [subprocess.Popen(["node", str(HERE / "render.js"), str(html), str(fdir), str(w * per),
                               str(min(frames, (w + 1) * per)), str(FPS),
                               str(FORMATS[fmt][1]), str(FORMATS[fmt][2])]) for w in range(workers)]
    if any(p.wait() for p in procs):
        sys.exit("render failed")


def encode(audio: Path, out: Path, fmt: str = "horizontal") -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(BUILD / f"frames_{fmt}" / "f%06d.jpg"),
                    "-i", str(audio), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)], check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", choices=["horizontal", "vertical", "both"], default="both")
    ap.add_argument("--step", choices=["all", "audio", "render", "encode"], default="all")
    a = ap.parse_args()
    BUILD.mkdir(exist_ok=True)
    meta = timeline()
    (BUILD / "timeline.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    audio = mixdown(meta)
    if a.step == "audio":
        return
    fmts = ["horizontal", "vertical"] if a.format == "both" else [a.format]
    for fmt in fmts:
        html = build_html(meta, fmt)
        if a.step in ("all", "render"):
            render(html, meta["total"], fmt)
        out = HERE / ("סרטון-מכירה-Tax-Solver.mp4" if fmt == "horizontal" else "סרטון-מכירה-Tax-Solver-אנכי.mp4")
        encode(audio, out, fmt)
        print(f"נוצר {out.name}: {meta['total']:.0f} שניות")


if __name__ == "__main__":
    main()

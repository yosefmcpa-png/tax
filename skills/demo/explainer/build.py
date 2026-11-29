#!/usr/bin/env python3
"""בניית סרטון ההסבר: קריינות (MMS עברית) → תזמון → HTML מונפש → פריימים (4 תהליכים) → MP4."""
import json, re, subprocess, sys, os, time
from pathlib import Path
import numpy as np, scipy.io.wavfile as wavf
from scenes import SCENES
HERE = Path(__file__).parent; OUT = HERE / "build"; OUT.mkdir(exist_ok=True)
FPS = 25; SR = 16000
PAD_START, PAD_END, GAP_SENT, GAP_COMMA = 0.7, 1.3, 0.42, 0.2

def tts_all():
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    import torch
    from transformers import VitsModel, AutoTokenizer
    m = VitsModel.from_pretrained("facebook/mms-tts-heb"); tok = AutoTokenizer.from_pretrained("facebook/mms-tts-heb")
    m.speaking_rate = 0.92; m.noise_scale = 0.5
    global SR; SR = m.config.sampling_rate
    def synth(text):
        torch.manual_seed(7)
        with torch.no_grad():
            w = m(**tok(text, return_tensors="pt")).waveform.squeeze().numpy()
        return w
    sil = lambda s: np.zeros(int(SR * s), dtype=np.float32)
    timeline, audio, t = [], [], 0.0
    for si, sc in enumerate(SCENES):
        scene_start = t; cues = []
        audio.append(sil(PAD_START)); t += PAD_START
        for k, sent in enumerate(sc["say"]):
            cues.append(t - scene_start)
            parts = [p.strip() for p in re.split(r"[,:;]", sent) if p.strip()]
            s_start = t
            for j, part in enumerate(parts):
                w = synth(part); audio.append(w); t += len(w) / SR
                if j < len(parts) - 1:
                    audio.append(sil(GAP_COMMA)); t += GAP_COMMA
            timeline.append({"scene": si, "start": s_start, "end": t, "text": sent})
            audio.append(sil(GAP_SENT)); t += GAP_SENT
        audio.append(sil(PAD_END)); t += PAD_END
        sc["start"], sc["dur"], sc["cues"] = scene_start, t - scene_start, cues
        print(f"  סצנה {si+1}/{len(SCENES)} {sc['id']}: {t-scene_start:.1f}s", flush=True)
    a = np.concatenate(audio); a = a / (np.abs(a).max() + 1e-9) * 0.89
    wavf.write(OUT / "narration.wav", SR, (a * 32767).astype(np.int16))
    meta = {"scenes": [{"id": s["id"], "start": s["start"], "dur": s["dur"], "cues": s["cues"]} for s in SCENES],
            "captions": timeline, "total": t}
    (OUT / "timeline.json").write_text(json.dumps(meta, ensure_ascii=False))
    return meta

def build_html(meta):
    css = (HERE / "style.css").read_text()
    scenes_html = []
    for sc, m in zip(SCENES, meta["scenes"]):
        h = sc["html"]
        for k, c in enumerate(m["cues"]):
            h = h.replace("{c%d}" % k, f"{c:.2f}")
        scenes_html.append(f'<section class="scene" id="sc-{sc["id"]}">{h}</section>')
    js = (HERE / "player.js").read_text().replace("__META__", json.dumps(meta, ensure_ascii=False))
    html = f"""<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><style>{css}</style></head>
<body><div class="frame"><div class="prog"><i id="pg"></i></div><div class="brand">פותר המס · רווחים כלואים</div>
{''.join(scenes_html)}<div class="cap" id="cap"></div></div><script>{js}</script></body></html>"""
    (OUT / "explainer.html").write_text(html)

def render(meta, workers=4):
    frames = int(meta["total"] * FPS) + 1
    fdir = OUT / "frames"; fdir.mkdir(exist_ok=True)
    js = (HERE / "render.js")
    per = -(-frames // workers); procs = []
    for w in range(workers):
        a, b = w * per, min(frames, (w + 1) * per)
        procs.append(subprocess.Popen(["node", str(js), str(OUT / "explainer.html"), str(fdir), str(a), str(b), str(FPS)]))
    for p in procs:
        if p.wait() != 0: sys.exit("render failed")
    return frames

def encode(out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(OUT / "frames" / "f%06d.jpg"),
                    "-i", str(OUT / "narration.wav"), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    t0 = time.time()
    if step in ("all", "tts"): meta = tts_all()
    else: meta = json.loads((OUT / "timeline.json").read_text())
    if step in ("all", "tts", "html"): build_html(meta)
    if step in ("all", "render"): n = render(meta); print("frames", n)
    if step in ("all", "render", "encode"): encode(sys.argv[2] if len(sys.argv) > 2 else str(HERE / "explainer.mp4"))
    print(f"done {time.time()-t0:.0f}s, total {meta['total']/60:.1f} min")

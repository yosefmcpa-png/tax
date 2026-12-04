#!/usr/bin/env python3
"""
הפקת סרטון MP4 מהמצגת הקולית: צילום כל משפט (שקופית + כתובית) ב-1920×1080, קריינות לכל משפט, והרכבה ב-ffmpeg.

  python make_video.py --out video.mp4                       # כתוביות בלבד, משך לפי קצב קריאה
  python make_video.py --out video.mp4 --tts azure --region westeurope [--voice he-IL-AvriNeural]
     (המפתח: משתנה סביבה AZURE_SPEECH_KEY, או secret ברשת שמוזרק ע"י ה-proxy לכותרת Ocp-Apim-Subscription-Key)
"""
import argparse, json, os, subprocess, sys, tempfile, urllib.request
from pathlib import Path
HERE = Path(__file__).parent
FPS = 25


def frames(html: Path, outdir: Path):
    js = r"""
const { chromium } = require('playwright');
(async()=>{
 const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:1});
 await p.goto('file://'+process.argv[2]); await p.waitForTimeout(600);
 await p.addStyleTag({content:`.ctl,.warn,details,.dots{display:none!important}
  .player{border-top:0;background:color-mix(in srgb,var(--bg) 94%,transparent);padding:18px 140px 26px}
  .cap{font:600 34px/1.4 Assistant,Heebo,sans-serif;text-align:center;min-height:0;margin:0}
  .cap .now{background:none}
  main{padding-top:40px;max-width:1320px;zoom:1.32}.slide{min-height:640px;align-items:center}.strip h1{font-size:34px}*{animation:none!important}`});
 await p.evaluate(()=>document.querySelectorAll('.sec').forEach(e=>{ if(/calc\.py|opportunities\.py/.test(e.textContent)) e.style.display='none'; }));
 const S=await p.evaluate(()=>window.__S.map(s=>s.say));
 const out=[]; let n=0;
 for(let i=0;i<S.length;i++){ for(let k=0;k<S[i].length;k++){
   await p.evaluate(([i,k])=>window.__show(i,k),[i,k]); await p.waitForTimeout(120);
   const f=process.argv[3]+'/f'+String(n).padStart(4,'0')+'.png'; await p.screenshot({path:f}); out.push({f,slide:i,text:S[i][k]}); n++; } }
 require('fs').writeFileSync(process.argv[3]+'/frames.json',JSON.stringify(out)); await b.close(); })();
"""
    (outdir / "shot.js").write_text(js)
    subprocess.run(["node", str(outdir / "shot.js"), str(html.resolve()), str(outdir)], check=True)
    return json.loads((outdir / "frames.json").read_text())


def azure_tts(text, path, region, voice, rate):
    ssml = (f"<speak version='1.0' xml:lang='he-IL'><voice name='{voice}'>"
            f"<prosody rate='{rate}'>{text.replace('&','ו').replace('<','').replace('>','')}</prosody>"
            f"<break time='350ms'/></voice></speak>")
    req = urllib.request.Request(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1", data=ssml.encode(),
                                 headers={"Content-Type": "application/ssml+xml",
                                          "X-Microsoft-OutputFormat": "audio-24khz-96kbitrate-mono-mp3",
                                          "User-Agent": "tax-solver-video",
                                          **({"Ocp-Apim-Subscription-Key": os.environ["AZURE_SPEECH_KEY"]} if os.environ.get("AZURE_SPEECH_KEY") else
                                             {"Ocp-Apim-Subscription-Key": "proxy-injected"})})
    with urllib.request.urlopen(req, timeout=60) as r:
        Path(path).write_bytes(r.read())


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=str(HERE / "narrated.html")); ap.add_argument("--out", default="video.mp4")
    ap.add_argument("--tts", choices=["none", "azure"], default="none"); ap.add_argument("--region", default="westeurope")
    ap.add_argument("--voice", default="he-IL-AvriNeural"); ap.add_argument("--rate", default="0%")
    ap.add_argument("--music", help="קובץ מוזיקת רקע (אופציונלי)")
    a = ap.parse_args()
    work = Path(tempfile.mkdtemp(prefix="vid_", dir=HERE))
    F = frames(Path(a.html), work)
    segs = []
    for i, fr in enumerate(F):
        if a.tts == "azure":
            mp3 = work / f"a{i:04d}.mp3"; azure_tts(fr["text"], mp3, a.region, a.voice, a.rate); d = duration(str(mp3))
        else:
            mp3 = None; d = max(3.0, len(fr["text"]) / 13.0)  # ~13 תווים לשנייה — קצב קריאה נוח
        gap = 0.9 if i + 1 < len(F) and F[i + 1]["slide"] != fr["slide"] else 0.15
        seg = work / f"s{i:04d}.mp4"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(FPS), "-i", fr["f"]]
        cmd += (["-i", str(mp3)] if mp3 else ["-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono"])
        cmd += ["-af", f"apad=pad_dur={gap}", "-t", f"{d + gap:.2f}", "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
                "-r", str(FPS), "-c:a", "aac", "-b:a", "128k", "-ar", "24000", "-ac", "1", str(seg)]
        subprocess.run(cmd, check=True); segs.append(seg)
    lst = work / "list.txt"; lst.write_text("".join(f"file '{s}'\n" for s in segs))
    body = work / "body.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(body)], check=True)
    if a.music:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(body), "-stream_loop", "-1", "-i", a.music, "-filter_complex",
                        "[1:a]volume=0.08[m];[0:a][m]amix=inputs=2:duration=first[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                        "-c:a", "aac", "-shortest", a.out], check=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(body), "-c", "copy", "-movflags", "+faststart", a.out], check=True)
    print(f"נוצר {a.out}: {duration(a.out)/60:.1f} דקות, {len(F)} קטעים, {len(set(f['slide'] for f in F))} שקופיות")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Kalla Connect: reel 1080x1920 con gráficos animados (motion.html) sincronizados con la voz.
Uso: python3 build_motion.py spec.json words.json voz.mp3 OUTDIR
spec.json: {"titulo":..., "seed":n, "escenas":[{"voz":"texto exacto de la voz de la escena","head":"Titular con *acento*","g":{"type":"counter",...}}]}
words.json: [[palabra, inicio, fin], ...] (marcas de tiempo de ElevenLabs para la voz completa)
Salida: OUTDIR/video.mp4, OUTDIR/cover.jpg, OUTDIR/1..6.jpg"""
import json, sys, os, re, subprocess, asyncio
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30
def run(c): return subprocess.run(c, check=True, capture_output=True, text=True)
def dur(f): return float(run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]).stdout)

def timeline(spec, words, D):
    sc = spec["escenas"]; counts = [len(s["voz"].split()) for s in sc]
    if sum(counts) != len(words):
        raise SystemExit(f"palabras: guion {sum(counts)} vs audio {len(words)}")
    scenes = []; k = 0; phrases = []
    for i, s in enumerate(sc):
        ws = words[k:k+counts[i]]; k += counts[i]
        start = 0.0 if i == 0 else ws[0][1] - 0.15
        scenes.append({"start": round(start, 3), "head": s.get("head", ""), "g": s.get("g")})
        cur = []
        for w in ws:
            cur.append(w)
            if (len(cur) >= 5 or re.search(r"[.?!:;,…]$", w[0])) and len(cur) >= 2:
                phrases.append({"s": cur[0][1], "e": cur[-1][2], "w": cur}); cur = []
        if cur:
            if phrases and len(cur) == 1 and phrases[-1]["w"][-1] in ws: phrases[-1]["w"] += cur; phrases[-1]["e"] = cur[-1][2]
            else: phrases.append({"s": cur[0][1], "e": cur[-1][2], "w": cur})
    end = round(D + 2.2, 3)
    for i, s in enumerate(scenes): s["end"] = scenes[i+1]["start"] if i+1 < len(scenes) else end
    return {"scenes": scenes, "phrases": phrases, "end": end, "cover": {"titulo": spec["titulo"]}}

async def render(tl, out):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width":1080,"height":1920})
        await pg.goto("file://" + os.path.join(HERE, "motion.html")); await pg.wait_for_function("window.ready")
        await pg.evaluate("tl=>setup(tl)", tl); await pg.wait_for_timeout(300)
        await pg.evaluate("render(0)"); await pg.screenshot(path=os.path.join(out, "cover.jpg"), type="jpeg", quality=92)
        nf = round(tl["end"] * FPS); dst = os.path.join(out, "silent.mp4")
        ff = subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","image2pipe","-framerate",str(FPS),"-c:v","mjpeg","-i","-",
            "-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-r",str(FPS),dst], stdin=subprocess.PIPE)
        for f in range(nf):
            await pg.evaluate(f"render({f/FPS})"); ff.stdin.write(await pg.screenshot(type="jpeg", quality=90))
        ff.stdin.close(); ff.wait(); assert ff.returncode == 0; await b.close()

def main():
    spec = json.load(open(sys.argv[1])); words = json.load(open(sys.argv[2])); voice = sys.argv[3]; out = sys.argv[4]
    os.makedirs(out, exist_ok=True); D = dur(voice)
    tl = timeline(spec, words, D); json.dump(tl, open(os.path.join(out, "timeline.json"), "w"), ensure_ascii=False, indent=1)
    asyncio.run(render(tl, out)); END = tl["end"]
    mus = os.path.join(out, "music.wav")
    run([sys.executable, os.path.join(HERE, "music.py"), str(END), "50", "104", str(spec.get("seed", 7)), mus])
    run(["ffmpeg","-y","-loglevel","error","-i",os.path.join(out,"silent.mp4"),"-i",voice,"-i",mus,"-filter_complex",
         "[1:a]adelay=0|0,apad[v];[2:a]volume=0.16[m];[v][m]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.95[a]",
         "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-t",str(END),"-movflags","+faststart",os.path.join(out,"video.mp4")])
    for k, f in enumerate([0.03, 0.2, 0.4, 0.6, 0.8, 0.95]):
        run(["ffmpeg","-y","-loglevel","error","-ss",str(END*f),"-i",os.path.join(out,"video.mp4"),"-frames:v","1","-vf","scale=540:-1","-q:v","4",os.path.join(out,f"{k+1}.jpg")])
    os.remove(os.path.join(out, "silent.mp4")); os.remove(mus)
    print(json.dumps({"video": os.path.join(out, "video.mp4"), "duracion": END}))
if __name__ == "__main__": main()

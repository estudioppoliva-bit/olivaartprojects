#!/usr/bin/env python3
"""Kalla Connect: construye un reel 1080x1920 desde un brief de la app.
Uso: python3 build_reel.py brief.json OUTDIR [voz.mp3]
brief.json: {"escenas":[{"texto_pantalla","voz","imagen"(n o null),"segundos"}], "imagenes":["/ruta/foto1.jpg",...], "seed":7}
Salida: OUTDIR/video.mp4, OUTDIR/cover.jpg (portada con el título; también es el primer fotograma), OUTDIR/1..6.jpg, OUTDIR/timeline.json
Añade "titulo" al brief para la portada."""
import json,sys,os,re,subprocess,asyncio,shutil
HERE=os.path.dirname(os.path.abspath(__file__));FPS=30
def run(c,**k):return subprocess.run(c,check=True,capture_output=True,text=True,**k)
def dur(f):return float(run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]).stdout)
def silences(f):
    e=subprocess.run(["ffmpeg","-hide_banner","-i",f,"-af","silencedetect=noise=-35dB:d=0.2","-f","null","-"],capture_output=True,text=True).stderr
    st=[float(x) for x in re.findall(r"silence_start: ([\d.]+)",e)];en=[float(x) for x in re.findall(r"silence_end: ([\d.]+)",e)]
    return list(zip(st,en))
def chunks(text,maxw=7):
    out=[];cur=[]
    for w in text.split():
        cur.append(w)
        if len(cur)>=maxw or (re.search(r"[.?!:;,]$",w) and len(cur)>=3):out.append(" ".join(cur));cur=[]
    if cur:
        if out and len(cur)<=2:out[-1]+=" "+" ".join(cur)
        else:out.append(" ".join(cur))
    return out
def main():
    brief=json.load(open(sys.argv[1]));out=sys.argv[2];voice=sys.argv[3] if len(sys.argv)>3 else None
    os.makedirs(out,exist_ok=True);work=os.path.join(out,"_w");os.makedirs(work,exist_ok=True)
    imgs=brief.get("imagenes",[])
    for i,p in enumerate(imgs):shutil.copy(p,os.path.join(HERE,f"_img{i+1}"+os.path.splitext(p)[1].lower()))
    def imgpath(n):
        try:n=int(n)
        except:return None
        if 1<=n<=len(imgs):return f"_img{n}"+os.path.splitext(imgs[n-1])[1].lower()
    sc=[s for s in brief["escenas"] if (s.get("texto_pantalla") or "").strip() or (s.get("voz") or "").strip() or s.get("imagen")]
    # Si una escena solo tiene voz, hereda el texto de la anterior en pantalla
    vo=[i for i,s in enumerate(sc) if (s.get("voz") or "").strip()]
    segs={}
    if voice and vo:
        D=dur(voice);sil=silences(voice);tot=sum(len(sc[i]["voz"]) for i in vo);acc=0;b=[];last=0
        for j in vo[:-1]:
            acc+=len(sc[j]["voz"]);exp=D*acc/tot
            cand=[s for s in sil if (s[0]+s[1])/2>last+0.5]
            if not cand:b.append(exp);last=exp;continue
            best=min(cand,key=lambda s:abs((s[0]+s[1])/2-exp));m=(best[0]+best[1])/2;b.append(m);last=m
        edges=[0]+b+[D]
        for k,j in enumerate(vo):segs[j]=(max(0,edges[k]-(0 if k==0 else 0)),edges[k+1])
    # timeline
    t=0.0;TL=[];parts=[];subs=[]
    for i,s in enumerate(sc):
        if i in segs:a,b=segs[i];d=(b-a)+0.3
        else:d=float(s.get("segundos") or 3);a=b=None
        if i==len(sc)-1:d=max(d,3.2)+1.2
        TL.append({"texto":s.get("texto_pantalla") or "","img":imgpath(s.get("imagen")),"start":round(t,3),"end":round(t+d,3),"dur":round(d,3)})
        if a is not None:
            parts.append((a,b,t))
            cs=chunks(s["voz"]);L=sum(len(c) for c in cs);ct=t
            for c in cs:
                cd=(b-a)*len(c)/L;subs.append([round(ct,3),round(ct+cd,3),c]);ct+=cd
        t+=d
    END=round(t,3);tl={"scenes":TL,"subs":subs,"end":END}
    if brief.get("titulo"):
        ci=next((x["img"] for x in TL if x["img"]),None) if TL and TL[0]["img"] else None
        tl["cover"]={"titulo":brief["titulo"],"img":ci}
    json.dump(tl,open(os.path.join(out,"timeline.json"),"w"),ensure_ascii=False,indent=1)
    asyncio.run(render(tl,os.path.join(work,"silent.mp4")))
    # audio
    run([sys.executable,os.path.join(HERE,"music.py"),str(END),"50","104",str(brief.get("seed",7)),os.path.join(work,"music.wav")])
    if parts:
        fc="";ins=["-i",voice]
        for k,(a,b,st) in enumerate(parts):fc+=f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,adelay={int(st*1000)}|{int(st*1000)}[v{k}];"
        fc+="".join(f"[v{k}]" for k in range(len(parts)))+f"amix=inputs={len(parts)}:normalize=0[vo];[1:a]volume=0.16[mu];[vo][mu]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]"
        run(["ffmpeg","-y","-loglevel","error"]+ins+["-i",os.path.join(work,"music.wav"),"-i",os.path.join(work,"silent.mp4"),"-filter_complex",fc,"-map","2:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-t",str(END),"-movflags","+faststart",os.path.join(out,"video.mp4")])
    else:
        run(["ffmpeg","-y","-loglevel","error","-i",os.path.join(work,"silent.mp4"),"-i",os.path.join(work,"music.wav"),"-filter_complex","[1:a]volume=0.5[a]","-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-t",str(END),"-movflags","+faststart",os.path.join(out,"video.mp4")])
    for k,f in enumerate([0.0,0.25,0.42,0.58,0.75,0.92]):
        run(["ffmpeg","-y","-loglevel","error","-ss",str(END*f),"-i",os.path.join(out,"video.mp4"),"-frames:v","1","-vf","scale=540:-1","-q:v","4",os.path.join(out,f"{k+1}.jpg")])
    shutil.rmtree(work,ignore_errors=True)
    for f in os.listdir(HERE):
        if f.startswith("_img"):os.remove(os.path.join(HERE,f))
    print(json.dumps({"video":os.path.join(out,"video.mp4"),"duracion":END}))
async def render(tl,dst):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        exe="/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
        b=await p.chromium.launch(**({"executable_path":exe} if exe else {}));pg=await b.new_page(viewport={"width":1080,"height":1920})
        await pg.goto("file://"+os.path.join(HERE,"reel.html"));await pg.wait_for_function("window.ready")
        await pg.evaluate("tl=>setup(tl)",tl);await pg.wait_for_timeout(200)
        await pg.evaluate("render(0)");await pg.screenshot(path=os.path.join(os.path.dirname(dst),"..","cover.jpg"),type="jpeg",quality=92)
        nf=round(tl["end"]*FPS);tmp=dst+".tmp.mp4"
        ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","image2pipe","-framerate",str(FPS),"-c:v","mjpeg","-i","-","-vf",f"fade=t=out:st={tl['end']-0.6:.2f}:d=0.6,format=yuv420p","-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-r",str(FPS),tmp],stdin=subprocess.PIPE)
        for f in range(nf):
            await pg.evaluate(f"render({f/FPS})");ff.stdin.write(await pg.screenshot(type="jpeg",quality=92))
        ff.stdin.close();ff.wait();assert ff.returncode==0;os.replace(tmp,dst);await b.close()
if __name__=="__main__":main()

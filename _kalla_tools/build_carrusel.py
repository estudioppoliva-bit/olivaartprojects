#!/usr/bin/env python3
"""Kalla Connect: láminas 1080x1350 desde un brief. Uso: python3 build_carrusel.py brief.json OUTDIR
brief.json: {"laminas":[{"titulo","texto","imagen"}],"imagenes":["/ruta.jpg"]}. Salida: OUTDIR/1.jpg..n.jpg"""
import json,sys,os,shutil,asyncio
HERE=os.path.dirname(os.path.abspath(__file__))
async def main():
    from playwright.async_api import async_playwright
    b=json.load(open(sys.argv[1]));out=sys.argv[2];os.makedirs(out,exist_ok=True);imgs=b.get("imagenes",[])
    for i,p in enumerate(imgs):shutil.copy(p,os.path.join(HERE,f"_img{i+1}"+os.path.splitext(p)[1].lower()))
    L=b["laminas"];n=len(L)
    async with async_playwright() as p:
        exe="/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
        br=await p.chromium.launch(**({"executable_path":exe} if exe else {}));pg=await br.new_page(viewport={"width":1080,"height":1350})
        await pg.goto("file://"+os.path.join(HERE,"carrusel.html"));await pg.wait_for_function("window.ready")
        for i,l in enumerate(L):
            im=l.get("imagen");src=None
            try:
                k=int(im)
                if 1<=k<=len(imgs):src=f"_img{k}"+os.path.splitext(imgs[k-1])[1].lower()
            except:pass
            await pg.evaluate("([l,i,n])=>show(l,i,n)",[{"titulo":l.get("titulo"),"texto":l.get("texto"),"img":src},i,n]);await pg.wait_for_timeout(120)
            await pg.screenshot(path=os.path.join(out,f"{i+1}.jpg"),type="jpeg",quality=92)
        await br.close()
    for f in os.listdir(HERE):
        if f.startswith("_img"):os.remove(os.path.join(HERE,f))
    print(json.dumps({"laminas":[os.path.join(out,f"{i+1}.jpg") for i in range(n)]}))
asyncio.run(main())

import asyncio, subprocess, time, sys, re
from playwright.async_api import async_playwright
D="/home/claude/work/test/srv2"
s=open(D+"/index.html").read(); s=s.replace("https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",sys.argv[1]); open(D+"/index.html","w").write(s)
async def main():
    srv=subprocess.Popen([sys.executable,"-m","http.server","8766","--directory",D],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(args=["--use-gl=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
            for name,vp in (("desk",{"width":1280,"height":900}),("phone",{"width":390,"height":800})):
                pg=await b.new_page(viewport=vp); errs=[]
                pg.on("console",lambda m: errs.append(m.text) if m.type=="error" else None); pg.on("pageerror",lambda e: errs.append(str(e)))
                await pg.goto("http://localhost:8766/index.html"); await pg.wait_for_timeout(5000)
                await pg.screenshot(path=f"/home/claude/work/test/bl_{name}.png")
                if name=="desk":
                    await pg.evaluate("window.__pano(100,-5)"); await pg.wait_for_timeout(800); await pg.screenshot(path="/home/claude/work/test/bl_desk2.png")
                    await pg.screenshot(path="/home/claude/work/test/bl_full.png",full_page=True)
                print(name,"errors:",errs[:5])
            await b.close()
    finally: srv.terminate()
asyncio.run(main())

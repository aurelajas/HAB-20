import asyncio, subprocess, time, sys
from playwright.async_api import async_playwright
D="/home/claude/work/test/srv3"
s=open(D+"/index.html").read().replace("https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js","./three/build/three.module.js").replace("https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/","./three/examples/jsm/"); open(D+"/index.html","w").write(s)
async def main():
    srv=subprocess.Popen([sys.executable,"-m","http.server","8767","--directory",D],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(args=["--use-gl=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
            pg=await b.new_page(viewport={"width":1280,"height":760}); errs=[]
            pg.on("console",lambda m: errs.append(m.text) if m.type=="error" else None); pg.on("pageerror",lambda e: errs.append(str(e)))
            await pg.goto("http://localhost:8767/index.html"); await pg.wait_for_selector("#load.done",timeout=120000,state="attached"); await pg.wait_for_timeout(2500)
            await pg.screenshot(path="/home/claude/work/test/lv_doll.png")
            await pg.evaluate("window.__live.orbitTo(-9,9,-12)"); await pg.wait_for_timeout(1200); await pg.screenshot(path="/home/claude/work/test/lv_doll2.png")
            for i in range(7):
                await pg.evaluate(f"window.__live.goRoom({i})"); await pg.wait_for_timeout(900); await pg.screenshot(path=f"/home/claude/work/test/lv_room{i}.png")
            # click-to-move test in living room
            await pg.evaluate("window.__live.goRoom(0)"); await pg.wait_for_timeout(500)
            await pg.mouse.move(520,600); await pg.wait_for_timeout(300); await pg.screenshot(path="/home/claude/work/test/lv_ring.png")
            await pg.mouse.click(520,600); await pg.wait_for_timeout(1500); await pg.screenshot(path="/home/claude/work/test/lv_moved.png")
            print("errors:",errs[:6])
            ph=await b.new_page(viewport={"width":390,"height":780}); await ph.goto("http://localhost:8767/index.html"); await ph.wait_for_selector("#load.done",timeout=120000,state="attached"); await ph.wait_for_timeout(2500)
            await ph.screenshot(path="/home/claude/work/test/lv_phone.png"); await ph.evaluate("window.__live.goRoom(1)"); await ph.wait_for_timeout(900); await ph.screenshot(path="/home/claude/work/test/lv_phone2.png")
            await b.close()
    finally: srv.terminate()
asyncio.run(main())

import asyncio, subprocess, time, sys
from playwright.async_api import async_playwright
async def main():
    srv=subprocess.Popen([sys.executable,"-m","http.server","8765","--directory","/home/claude/work/test/srv"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(args=["--use-gl=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
            pg=await b.new_page(viewport={"width":1280,"height":760})
            errs=[]; pg.on("console",lambda m: errs.append(m.text) if m.type=="error" else None); pg.on("pageerror",lambda e: errs.append(str(e)))
            await pg.goto("http://localhost:8765/index.html"); await pg.wait_for_selector("#list li",timeout=60000); await pg.wait_for_timeout(7000)
            await pg.mouse.move(430,420); await pg.wait_for_timeout(600)
            await pg.screenshot(path="/home/claude/work/test/shot1.png")
            print("errors:",errs[:5]); await b.close()
    finally: srv.terminate()
asyncio.run(main())

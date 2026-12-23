"""AI-authored automated screen recording of the real synthetic demo UI.
Install Playwright and Chromium first. Optional --music WAV adds soundtrack using ffmpeg.
"""
import argparse,asyncio, subprocess, threading, shutil
from pathlib import Path
from http.server import ThreadingHTTPServer
from demo import Handler
from playwright.async_api import async_playwright
async def record(base,folder):
    async with async_playwright() as p:
        b=await p.chromium.launch(headless=True)
        context=await b.new_context(viewport={'width':1280,'height':800},record_video_dir=str(folder),record_video_size={'width':1280,'height':800})
        page=await context.new_page()
        await page.goto(base);await page.wait_for_function("document.querySelector('#total').innerText.includes('2.560')")
        await page.evaluate("""() => {const s=document.createElement('style');s.textContent='#demoCaption{position:fixed;bottom:12px;left:20px;right:20px;background:#14263cf5;color:white;padding:18px 24px;border-radius:10px;z-index:9000;text-align:center;font:bold 20px system-ui;transition:opacity .35s}';document.head.append(s);const d=document.createElement('div');d.id='demoCaption';document.body.append(d)}""")
        async def caption(text,ms=6500):
            await page.evaluate("(t)=>{const d=document.querySelector('#demoCaption');d.style.opacity=0;setTimeout(()=>{d.textContent=t;d.style.opacity=1},250)}",text)
            await page.wait_for_timeout(ms)
        await caption('FinansAgent V5: Outlook PDF ekstrelerinden kişisel harcama analizine. Örnek veri modu.')
        await page.locator('.rowflag').filter(has_text='Market A').click();await caption('İlk ekranda açıklanabilir anomali uyarıları. Önceki işlemlerle medyan karşılaştırması.')
        await page.locator('[data-tab=chart]').click();await caption('Grafikler net harcamayı kategorilere ayırır. İadeler düşülür.')
        await page.locator('#question').fill('Kart aidatı var mı?');await page.locator('#send').click();await page.wait_for_function("document.querySelector('#chat').innerText.includes('Banka masrafları')");await caption('Agent Türkçe sorudan izinli banka masrafı aracını seçer. Burada yerel mod kullanılıyor.')
        await page.locator('[data-tab=trace]').click();await caption('Observability: araç, dönem, süre, mod ve durum kaydedilir.')
        await page.locator('[data-tab=eval]').click();await page.wait_for_function("document.querySelector('#eval').innerText.includes('32 / 32')");await caption('Evaluation harness: 32/32 yerel ve simüle araç çağrısı testi. Canlı LLM ayrı ölçülür.')
        await page.locator('#period').select_option('2026-09');await page.locator('[data-tab=flags]').click();await caption('Farklı dönem seçilebilir. Gerçek Windows uygulaması Outlook Classic üzerinden yeni PDF’leri alır.')
        await caption('Context: dönem ve hafıza. Action: izinli araçlar. Control: doğrulama, trace ve evaluation.',6500)
        video=page.video;await context.close();path=await video.path();await b.close();return Path(path)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--music',type=Path);args=ap.parse_args()
    out=Path('demo_video');out.mkdir(exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
    try:path=asyncio.run(record(f'http://127.0.0.1:{server.server_port}',out))
    finally:server.shutdown();server.server_close()
    webm=out/'FinansAgent_Demo.webm';path.replace(webm)
    ff=shutil.which('ffmpeg')
    if ff:
        cmd=[ff,'-y','-i',str(webm)]
        if args.music:cmd+=['-stream_loop','-1','-i',str(args.music),'-map','0:v','-map','1:a','-af','volume=0.20','-shortest','-c:a','aac']
        cmd+=['-c:v','libx264','-pix_fmt','yuv420p',str(out/'FinansAgent_Demo.mp4')]
        subprocess.run(cmd,check=True)
    print('Video:',webm)
if __name__=='__main__':main()

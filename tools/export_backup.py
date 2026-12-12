# 会議当日用の予備音声を作る（リポジトリには入れない）。使い方: ASAKAZE_PASSWORD=<Secret> python tools/export_backup.py <サイトURL> <出力フォルダ>
import sys,asyncio,base64,os,subprocess
from playwright.async_api import async_playwright
U=sys.argv[1].rstrip('/')+'/'
PW=os.environ['ASAKAZE_PASSWORD']
OUT=sys.argv[2]
os.umask(0o077)
os.makedirs(OUT,exist_ok=True)
CASES=[('sample-oitashi','たろう','大分市',['政治・行政','事件・事故','地域']),('sample-hitashi','はなこ','日田市',['教育・子育て','文化・芸術'])]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE'))
        for fn,name,region,genres in CASES:
            pg=await (await b.new_context()).new_page();await pg.goto(U); await pg.fill('#pw',PW); await pg.click('#pwb');await pg.wait_for_selector('#v0:not([hidden])',timeout=60000)
            await pg.fill('#nm',name);await pg.fill('#rd',name);await pg.select_option('#rg',region)
            for g in genres:await pg.click(f'#gn button:text-is("{g}")')
            await pg.click('#big');await pg.wait_for_function('!document.getElementById("go").disabled',timeout=90000)
            b64=await pg.evaluate('fetch(document.getElementById("au").src).then(r=>r.arrayBuffer()).then(b=>{let s="",u=new Uint8Array(b);for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s)})')
            open(f'{OUT}/{fn}.wav','wb').write(base64.b64decode(b64));subprocess.run([os.environ.get('FFMPEG','ffmpeg'),'-y','-loglevel','error','-i',f'{OUT}/{fn}.wav','-ac','1','-b:a','48k',f'{OUT}/{fn}.mp3'],check=True);os.remove(f'{OUT}/{fn}.wav');print('作成',fn+'.mp3')
        await b.close()
asyncio.run(main())

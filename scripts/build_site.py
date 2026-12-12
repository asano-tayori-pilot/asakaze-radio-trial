# news.json -> 番組の部品音声(無料TTS) -> パスワードで暗号化 -> docs/ （静的サイト）
# 必須の環境変数: ASAKAZE_PASSWORD（共通パスワード。リポジトリには書かない）
import pyopenjtalk,numpy as np,json,subprocess,sys,os,re,hashlib,base64,shutil,datetime,glob
from scipy.signal import resample_poly
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
JST=datetime.timezone(datetime.timedelta(hours=9));NOW=datetime.datetime.now(JST);ED=os.environ.get('EDITION') or NOW.strftime('%Y-%m-%d')
PW=os.environ['ASAKAZE_PASSWORD']
if len(PW) < 16:
    sys.exit('ASAKAZE_PASSWORD is missing or too short')
if os.environ.get('ASAKAZE_FORCE_FAIL')=='true':sys.exit('失敗テスト: 公開せず終了します（前回版が残ります）')
SR=24000;CACHE='.clipcache';os.makedirs(CACHE,exist_ok=True)
READ={'大分':'おおいた','日出':'ひじ','竹田':'たけた','別府':'べっぷ','玖珠':'くす','九重':'ここのえ','佐田岬':'さだみさき','佐伯':'さいき','豊予':'ほうよ','MICE':'マイス','OS―LINK':'オーエスリンク','JR':'ジェイアール','Ｂリーグ':'ビーリーグ','Ｂクラブ':'ビークラブ','PR':'ピーアール','SET':'セット','臼杵':'うすき','宇佐':'うさ','日田':'ひた','高専':'こうせん','白銀':'しろがね','佐賀関':'さがのせき','杵築':'きつき','国東':'くにさき','由布':'ゆふ','津久見':'つくみ','中津':'なかつ','豊後高田':'ぶんごたかだ','豊後大野':'ぶんごおおの','姫島':'ひめしま','トリニータ':'トリニータ'}  # 読み辞書：誤読を見つけたらここに足す
def rd(t):
    t=re.sub(r'【[^】]*】','',t)
    for k,v in sorted(READ.items(),key=lambda x:-len(x[0])):t=t.replace(k,v)
    return t
CL={}
def clip(key,text):
    fn=f"{CACHE}/{hashlib.sha1((key+text).encode()).hexdigest()[:20]}.mp3"
    if not os.path.exists(fn):
        x,sr=pyopenjtalk.tts(rd(text));x=np.asarray(x,dtype=np.float32);x=x/32768 if np.abs(x).max()>2 else x
        x=resample_poly(x,SR,sr);x=(x/np.abs(x).max()*.8*32767).astype(np.int16)
        subprocess.run([os.environ.get('FFMPEG','ffmpeg'),'-y','-loglevel','error','-f','s16le','-ar',str(SR),'-ac','1','-i','-','-b:a','32k',fn],input=x.tobytes(),check=True)
    CL[key]=base64.b64encode(open(fn,'rb').read()).decode()
NEWS=os.environ.get('NEWS_JSON','news.json')
with open(NEWS, encoding='utf-8') as source:
    news=json.load(source)
if news.get('edition') != ED:
    sys.exit('収集データの日付が対象版と一致しません')
age=lambda p:(datetime.date.fromisoformat(ED)-datetime.date.fromisoformat(p['published'][:10])).days
pool=[p for p in news['items'] if p.get('published') and 0<=age(p)<=14]
usedSeed=False
if len(pool)<10:sys.exit('記事が10件未満のため公開しません（前回版が残ります）')
def asof(pub):
    m=re.search(r'(\d{4})-(\d\d)-(\d\d) (\d{1,2}):(\d\d)',pub)
    return f'{int(m[2])}月{int(m[3])}日{"午前" if int(m[4])<12 else "午後"}{int(m[4])%12 or 12}時{int(m[5])}分時点の情報です。' if m else None
def body(i):
    if i.get('lead'):
        t=('大分合同新聞の独自取材です。' if '【独自】' in i['title'] else '')+i['lead']
        if i.get('asof') or (i['genres'][0]=='事件・事故' and re.search('消息不明|搬送|不明',i['title']) and asof(i['published'])):t=(i.get('asof') or asof(i['published']))+t+'最新の情報は、大分合同新聞でご確認ください。'
        return t
    if i['source']=='大分県' and i['id']!='H1' and 'kaiken' in i['url']:return f"大分県の知事会見で、「{i['title']}」が取り上げられました。"
    return re.sub(r'【[^】]*】','',i['title'])+'。'
wd='月火水木金土日'[datetime.date.fromisoformat(ED).weekday()];d=datetime.date.fromisoformat(ED)
FIX={'greet0':'おはようございます。','bye0':'いってらっしゃい。','date':f'今日は、{d.month}月{d.day}日、{wd}曜日です。','weather':'今朝は、天気の情報を取得できなかったため、天気予報はお休みします。','common':'まず、県全体に関わる、大きなニュースから。','filler':'ここからは、ほかの地域やジャンルの話題も、お届けします。','persgen':'続いて、県内のそのほかのニュースを、お届けします。','lk1':'続いて、','lk2':'次です。','lk3':'そして、','lk4':'もうひとつ。','end1':'今朝のニュースの出典は、のちほど「今朝のお話」から確認できます。地域のニュースは、新聞やニュースサイトでも、ぜひ。','end2':'今日も、自分のペースでいきましょう。'}
NAMES='たろう じろう いちろう けんた けんじ けんいち こうた こうじ しょうた しゅん だいき たくみ たけし てつや とも ともちか ともや なおき ひろし まこと まさし みのる ゆうき ゆうた ゆうすけ りょう れん はると あきら あおい あかり あや あやか ありさ えみ かおり かな さくら さやか しおり ちひろ なつみ なな ひなた ひろこ まい まお まゆみ みお みき ももこ ゆい ゆうこ ゆか よしこ りか りさ はなこ きょうこ ようこ めぐみ みさき かずき かずや しんご たかし だいすけ ひろき まなぶ ゆきこ'.split()
REG={'大分市':'おおいたし','別府市':'べっぷし','中津市':'なかつし','日田市':'ひたし','佐伯市':'さいきし','臼杵市':'うすきし','津久見市':'つくみし','竹田市':'たけたし','豊後高田市':'ぶんごたかだし','杵築市':'きつきし','宇佐市':'うさし','豊後大野市':'ぶんごおおのし','由布市':'ゆふし','国東市':'くにさきし','姫島村':'ひめしまむら','日出町':'ひじまち','九重町':'ここのえまち','玖珠町':'くすまち'}
AREA={'北部':['中津市','豊後高田市','宇佐市','国東市','姫島村'],'中部':['大分市','別府市','由布市','臼杵市','津久見市','杵築市','日出町'],'南部':['佐伯市','豊後大野市','竹田市'],'西部':['日田市','九重町','玖珠町']}  # 気象庁の一次細分区域
for k,v in FIX.items():clip('f:'+k,v)
for r,y in REG.items():clip('r:'+r,f'ここからは、{y}にお住まいのあなたに向けた、ニュースです。')
for n in NAMES:clip('n:'+n,f'おはようございます、{n}さん。');clip('b:'+n,f'{n}さん、いってらっしゃい。')
for i in pool:clip('i:'+i['id'],body(i))
for a,w in news.get('weather',{}).items():
    if a in AREA:clip('w:'+a,f"気象庁の予報です。{a}の天気です。今日は、{w['weather']}。"+(f"降水確率は、多いところで{w['pop']}パーセントです。" if w.get('pop') is not None else ''))
for p in pool:p.pop('lead',None)
meta={'date':ED,'generated':NOW.isoformat(),'pool':pool,'regs':list(REG),'names':NAMES,'area':{r:a for a,rs in AREA.items() for r in rs},'weather':sorted(k for k in news.get('weather',{}) if k in AREA),'seed':usedSeed,'sources':news.get('sources',[])}
raw=json.dumps({'meta':meta,'clips':CL},ensure_ascii=False).encode();salt=os.urandom(16);iv=os.urandom(12);IT=200000
key=hashlib.pbkdf2_hmac('sha256',PW.encode(),salt,IT,32);ct=AESGCM(key).encrypt(iv,raw,None)
shutil.rmtree('docs',ignore_errors=True);os.makedirs('docs');shutil.copy('web/index.html','docs/index.html');shutil.copy('web/sw.js','docs/sw.js')
json.dump({'salt':base64.b64encode(salt).decode(),'iv':base64.b64encode(iv).decode(),'iter':IT,'ct':base64.b64encode(ct).decode()},open('docs/payload.bin','w'))
open('docs/robots.txt','w').write('User-agent: *\nDisallow: /\n');open('docs/.nojekyll','w').write('')
print('edition',ED,'pool',len(pool),'clips',len(CL),'payload KB',len(ct)//1024,'seed' if usedSeed else '')

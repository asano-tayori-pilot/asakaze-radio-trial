# news.json -> 番組の部品音声(無料TTS) -> パスワードで暗号化 -> docs/ （静的サイト）
# 必須の環境変数: ASAKAZE_PASSWORD（共通パスワード。リポジトリには書かない）
import pyopenjtalk,numpy as np,json,subprocess,sys,os,re,hashlib,base64,shutil,datetime,tempfile
from pathlib import Path
from scipy.signal import resample_poly
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
JST=datetime.timezone(datetime.timedelta(hours=9));NOW=datetime.datetime.now(JST);ED=NOW.date().isoformat()
PW=os.environ['ASAKAZE_PASSWORD']
if not re.fullmatch(r'[abcdefghjkmnpqrstuvwxyz23456789]{4}(?:-[abcdefghjkmnpqrstuvwxyz23456789]{4}){3}', PW):
    sys.exit('ASAKAZE_PASSWORD must use the trial password format')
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
        x=resample_poly(x,SR,sr);peak=np.abs(x).max()
        if not np.isfinite(peak) or peak<=0: raise ValueError('Invalid synthesized audio')
        x=(x/peak*.8*32767).astype(np.int16)
        subprocess.run([os.environ.get('FFMPEG','ffmpeg'),'-y','-loglevel','error','-f','s16le','-ar',str(SR),'-ac','1','-i','-','-b:a','32k',fn],input=x.tobytes(),check=True)
    CL[key]=base64.b64encode(open(fn,'rb').read()).decode()
with open('news.json', encoding='utf-8') as source:
    news=json.load(source)
if news.get('edition')!=ED:
    sys.exit('Collected edition does not match today')
pool=news['items']
if len(pool)<10:
    sys.exit('At least 10 current items are required')
def body(item):
    return re.sub(r'【[^】]*】','',item['title'])+'。'
wd='月火水木金土日'[datetime.date.fromisoformat(ED).weekday()];d=datetime.date.fromisoformat(ED)
FIX={'greet0':'おはようございます。','bye0':'いってらっしゃい。','date':f'今日は、{d.month}月{d.day}日、{wd}曜日です。','weather':'今朝は、天気の情報を取得できなかったため、天気予報はお休みします。','common':'まず、県全体に関わる、大きなニュースから。','filler':'ここからは、ほかの地域やジャンルの話題も、お届けします。','lk1':'続いて、','lk2':'次です。','lk3':'そして、','lk4':'もうひとつ。','end1':'ここまでの話題の続きは、大分県の公式サイトで。今朝の記事は、のちほど「今朝のお話」から確認できます。','end2':'今日も、自分のペースでいきましょう。'}
NAMES='たろう じろう いちろう けんた けんじ けんいち こうた こうじ しょうた しゅん だいき たくみ たけし てつや とも ともちか ともや なおき ひろし まこと まさし みのる ゆうき ゆうた ゆうすけ りょう れん はると あきら あおい あかり あや あやか ありさ えみ かおり かな さくら さやか しおり ちひろ なつみ なな ひなた ひろこ まい まお まゆみ みお みき ももこ ゆい ゆうこ ゆか よしこ りか りさ はなこ きょうこ ようこ めぐみ みさき かずき かずや しんご たかし だいすけ ひろき まなぶ ゆきこ'.split()
REG={'大分市':'おおいたし','別府市':'べっぷし','中津市':'なかつし','日田市':'ひたし','佐伯市':'さいきし','臼杵市':'うすきし','津久見市':'つくみし','竹田市':'たけたし','豊後高田市':'ぶんごたかだし','杵築市':'きつきし','宇佐市':'うさし','豊後大野市':'ぶんごおおのし','由布市':'ゆふし','国東市':'くにさきし','姫島村':'ひめしまむら','日出町':'ひじまち','九重町':'ここのえまち','玖珠町':'くすまち'}
AREA={'北部':['中津市','豊後高田市','宇佐市','国東市','姫島村'],'中部':['大分市','別府市','由布市','臼杵市','津久見市','杵築市','日出町'],'南部':['佐伯市','豊後大野市','竹田市'],'西部':['日田市','九重町','玖珠町']}  # 気象庁の区分との対応は要確認
for k,v in FIX.items():clip('f:'+k,v)
for r,y in REG.items():clip('r:'+r,f'ここからは、{y}にお住まいのあなたに向けた、ニュースです。')
for n in NAMES:clip('n:'+n,f'おはようございます、{n}さん。');clip('b:'+n,f'{n}さん、いってらっしゃい。')
for i in pool:clip('i:'+i['id'],body(i))
for a,w in news.get('weather',{}).items():
    if a in AREA:clip('w:'+a,f"{a}の天気です。今日は、{w['weather']}。"+(f"降水確率は、多いところで{w['pop']}パーセントです。" if w.get('pop') is not None else ''))
for p in pool:p.pop('lead',None)
meta={'date':ED,'generated':NOW.isoformat(),'pool':pool,'regs':list(REG),'names':NAMES,'area':{r:a for a,rs in AREA.items() for r in rs},'weather':sorted(k for k in news.get('weather',{}) if k in AREA),'seed':False}
raw=json.dumps({'meta':meta,'clips':CL},ensure_ascii=False).encode();salt=os.urandom(16);iv=os.urandom(12);IT=200000
key=hashlib.pbkdf2_hmac('sha256',PW.encode(),salt,IT,32);ct=AESGCM(key).encrypt(iv,raw,None)
out=Path(os.environ.get('ASAKAZE_OUTPUT', 'dist'))
out.mkdir(exist_ok=True)
shutil.copy('web/index.html',out/'index.html')
(out/'robots.txt').write_text('User-agent: *\nDisallow: /\n')
(out/'.nojekyll').touch()
with tempfile.NamedTemporaryFile(mode='w',dir=out,delete=False) as file:
    json.dump({'salt':base64.b64encode(salt).decode(),'iv':base64.b64encode(iv).decode(),'iter':IT,'ct':base64.b64encode(ct).decode()},file)
os.replace(file.name,out/'payload.bin')
print('edition',ED,'pool',len(pool),'clips',len(CL),'payload KB',len(ct)//1024)

# あさかぜラジオ ニュース収集（標準ライブラリのみ）。出力: news.json
# 取得元と既定:  気象庁(天気)=有効 / 大分県=PREF_APPROVED=true のときだけ / 大分合同新聞Gate=GATE_APPROVED=true のときだけ。
# 公開ページのみ参照。ログイン・制限の回避はしない。robots.txt順守・2秒間隔。
import urllib.request,urllib.robotparser,urllib.parse,re,json,time,html,datetime,email.utils,os,hashlib,xml.etree.ElementTree as ET
JST=datetime.timezone(datetime.timedelta(hours=9))
GATE_OK=os.environ.get('GATE_APPROVED')=='true';PREF_OK=os.environ.get('PREF_APPROVED')=='true'
UA='AsakazeRadioTrial/1.0'
if os.environ.get('CONTACT'):
    UA+=' ('+os.environ['CONTACT'].encode('ascii','ignore').decode().strip()+')'
REGS=['大分市','別府市','中津市','日田市','佐伯市','臼杵市','津久見市','竹田市','豊後高田市','杵築市','宇佐市','豊後大野市','由布市','国東市','姫島村','日出町','九重町','玖珠町']
GK={'事件・事故':'逮捕 容疑 詐欺 事故 衝突 死亡 火災 不明 搬送 求刑 判決 殺害','政治・行政':'県議会 市議会 知事 市長 条例 予算 議案 方針 委員会 公務員 採用','経済':'企業 銀行 出展 半導体 経済 雇用 求人 景気 工場 賞与 ボーナス','医療・健康':'インフル 医療 病院 健康 感染 栄養 診療','福祉':'福祉 介護 高齢 障害 支援 被災','教育・子育て':'小学 中学 高校 大学 学校 児童 生徒 保育 子育て 教育 コンクール 壮行会','スポーツ':'トリニータ 大会 優勝 バスケ 野球 サッカー 駅伝 マラソン 全国大会 Ｂリーグ','文化・芸術':'展 公演 音楽 劇 文化 日展 芸術 神楽','観光・グルメ':'観光 温泉 グルメ イルミネーション カフェ 出店 フェス マップ','地域':'移住 地域 交流 復興 自治会'}
def classify(t):
    r=next((x for x in REGS if x in t),None);g=[k for k,v in GK.items() if any(w in t for w in v.split())] or ['地域']
    return r,g[:2],min(1+(r is None and g[0] in('政治・行政','事件・事故'))+(1 if re.search('消息不明|過去最悪|速報|緊急|臨時',t) else 0),3)
def past_event(t,ed):
    m=re.search(r'(\d{1,2})月(\d{1,2})日',t)
    if not m:return False
    try:d=datetime.date(int(ed[:4]),int(m[1]),int(m[2]))
    except ValueError:return False
    return bool(d<datetime.date.fromisoformat(ed) and re.search('開催|実施|フェア|イベント|式典|説明会|セミナー',t) and not re.search('結果|報告|終了|閉幕|優勝|表彰|受賞',t))
def parse_rss(x):
    root=ET.fromstring(x);out=[]
    for e in root.iter():
        if e.tag.split('}')[-1] in('item','entry'):
            g=lambda n:next((c.text or '' for c in e if c.tag.split('}')[-1]==n),'')
            l=g('link') or next((c.get('href') for c in e if c.tag.split('}')[-1]=='link'),'')
            out.append(dict(title=g('title').strip(),link=l.strip(),date=(g('date') or g('pubDate') or g('updated')).strip()))
    return out
def parse_jma(text,ed,now):
    d=json.loads(text)[0];rep=datetime.datetime.fromisoformat(d['reportDatetime'])
    age=(now-rep).total_seconds()
    if age<0:raise ValueError('予報の発表時刻が未来です')
    if age>20*3600:raise ValueError('予報の発表が古い')
    ts=d['timeSeries'][0];idx=[k for k,t in enumerate(ts['timeDefines']) if t[:10]==ed]
    if not idx:raise ValueError('対象日の予報がない')
    pops={a['area']['name']:a['pops'] for a in d['timeSeries'][1]['areas']};pt=d['timeSeries'][1]['timeDefines'];W={}
    for a in ts['areas']:
        n=a['area']['name'];pp=[int(p) for t,p in zip(pt,pops.get(n,[])) if t[:10]==ed and p.isdigit()]
        W[n]=dict(weather=re.sub(r'[\s　]+','',a['weathers'][idx[0]]),pop=max(pp) if pp else None)
    return W,rep.isoformat()
class Collector:
    def __init__(s,ed=None,now=None):
        s.now=now or datetime.datetime.now(JST);s.ed=ed or os.environ.get('EDITION') or s.now.strftime('%Y-%m-%d');s.err=[];s.rp={};s.items=[];s.weather={};s.sources=[]
    def ok(s,u):
        b='{0.scheme}://{0.netloc}'.format(urllib.parse.urlparse(u))
        if b not in s.rp:
            s.rp[b]=urllib.robotparser.RobotFileParser(b+'/robots.txt')
            try:s.rp[b].read()
            except Exception as e:s.err.append(f'robots.txt取得失敗 {b}')
        return s.rp[b].can_fetch(UA,u)
    def get(s,u):
        if not s.ok(u):s.err.append(f'robots.txtで不許可のため取得せず: {u}');return None
        time.sleep(2.0)
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=25);dh=r.headers.get('Date')
            if dh and abs((s.now-email.utils.parsedate_to_datetime(dh)).total_seconds())>6*3600:s.err.append(f'古いキャッシュの疑い: {u}');return None
            return r.read().decode('utf-8','replace')
        except Exception as e:s.err.append(f'取得失敗 {u}: {type(e).__name__}');return None
    def meta(s,h,*ns):
        for n in ns:
            m=re.search(r'<meta[^>]+(?:name|property)=["\']%s["\'][^>]+content=["\']([^"\']*)'%re.escape(n),h)
            if m:return html.unescape(m.group(1)).strip()
    def add(s,**k):
        k.setdefault('fetched',s.now.strftime('%Y-%m-%d %H:%M'));k.setdefault('asof',None);s.items.append(k)
    def jma(s):
        x=s.get('https://www.jma.go.jp/bosai/forecast/data/forecast/440000.json')
        if not x:return
        try:s.weather,rep=parse_jma(x,s.ed,s.now);s.sources.append(dict(name='気象庁 天気予報',url='https://www.jma.go.jp/bosai/forecast/',note='出典: 気象庁。取得日時 '+s.now.strftime('%Y-%m-%d %H:%M')+'／発表 '+rep[:16]))
        except Exception as e:s.err.append('天気を使わず: '+str(e))
    def pref(s):
        if not PREF_OK:s.err.append('大分県: 利用確認(PREF_APPROVED)が未設定のため取得せず');return
        P='https://www.pref.oita.jp'
        rss=os.environ.get('PREF_RSS_URL')
        if rss and urllib.parse.urlsplit(rss)[:2]!=('https','www.pref.oita.jp'):
            s.err.append('大分県: 公式ドメインのRSS URLが必要です')
            rss=None
        if rss:
            x=s.get(rss)
            for e in (parse_rss(x) if x else [])[:30]:
                r,g,i=classify(e['title']);s.add(id='R'+hashlib.sha256(e['link'].encode()).hexdigest()[:24],source='大分県',title=e['title'],short=e['title'][:24],region=r,genres=g,importance=1,published=e['date'][:10],url=e['link'],lead=None,content='headline',via='公式RSS（見出しのみ）')
        lst=s.get(P+'/site/chiji/list10-21.html') or ''
        for path in list(dict.fromkeys(re.findall(r'href="(/site/chiji/\d+kaiken\.html)"',lst)))[:2]:
            h=s.get(P+path)
            if not h:continue
            u=re.search(r'更新日：(\d{4})年(\d+)月(\d+)日',h);pub='%s-%02d-%02d'%(u[1],int(u[2]),int(u[3])) if u else ''
            for t in re.findall(r'<h2[^>]*>(.*?)</h2>',h,re.S):
                t=re.sub('<[^>]+>','',t).strip()
                if t and 'お問い合わせ' not in t:
                    r,g,i=classify(t);s.add(id='P'+path[-14:-5]+str(len(s.items)),source='大分県',title=t,short=t[:24],region=r,genres=g if g!=['地域'] else ['政治・行政'],importance=1,published=pub,url=P+path,lead=None,content='headline',via='公開ページ（見出しのみ）')
        s.sources.append(dict(name='大分県ホームページ',url=P+'/',note='出典: 大分県。見出しの内容のみ使用。'))
    def gate(s):
        if not GATE_OK:s.err.append('大分合同新聞Gate: 利用確認(GATE_APPROVED)が未設定のため取得せず');return
        G='https://www.oita-press.co.jp';paths=[]
        for lp in ['/','/oitanews']:
            h=s.get(G+lp)
            if h:paths+=re.findall(r'href="(/(?:1010000000|kenko)/\d{4}/\d{2}/\d{2}/[A-Za-z0-9_]+)"',h)
        for path in list(dict.fromkeys(paths))[:40]:
            h=s.get(G+path)
            if not h:continue
            t=re.sub(r'\s*[-－]\s*大分のニュースなら.*$','',s.meta(h,'og:title') or '').strip();lead=s.meta(h,'twitter:description','og:description','description') or ''
            d=re.search(r'/(\d{4})/(\d{2})/(\d{2})/',path)
            if not t:continue
            r,g,i=classify(t+lead);lead=lead if len(lead)>30 and lead!=t else None
            s.add(id=path.rsplit('/',1)[1],source='大分合同新聞 Gate',title=t,short=t[:24],region=r,genres=g,importance=i,published=f'{d[1]}-{d[2]}-{d[3]}',url=G+path,lead=lead,content='lead' if lead else 'headline',via='公開ページのmeta情報（'+(s.meta(h,'oitagodo:gate:articleauth') or '不明')+'）')
        s.sources.append(dict(name='大分合同新聞 Gate',url=G+'/',note='出典: 大分合同新聞。見出しと公開リードのみ。会員限定の本文は使用しない。'))
    def run(s):
        s.jma();s.pref();s.gate();seen=set();out=[]
        for i in s.items:
            k=re.sub(r'\s|【.*?】','',i['title'])
            if k in seen:continue
            seen.add(k)
            if past_event(i['title'],s.ed):s.err.append('開催済みの可能性で1件除外');continue
            out.append(i)
        return dict(edition=s.ed,fetchedAt=s.now.isoformat(),items=out,weather=s.weather,sources=s.sources,errors=s.err,approvals=dict(gate=GATE_OK,pref=PREF_OK))
if __name__=='__main__':
    d=Collector().run();json.dump(d,open('news.json','w'),ensure_ascii=False,indent=1)
    print(len(d['items']),'件・天気',len(d['weather']),'地域・エラー',len(d['errors']));[print(' -',e) for e in d['errors']]

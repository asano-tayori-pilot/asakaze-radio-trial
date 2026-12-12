import sys,json,datetime,os;sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','scripts'))
import collect as C
JST=C.JST;now=datetime.datetime(2026,12,13,5,30,tzinfo=JST)
# ※ 気象庁JSONの形式に基づく合成データ（実データでの検証は未実施）
J=json.dumps([{'reportDatetime':'2026-12-13T05:00:00+09:00','timeSeries':[{'timeDefines':['2026-12-13T05:00:00+09:00','2026-12-14T00:00:00+09:00'],'areas':[{'area':{'name':'中部'},'weathers':['くもり　時々　晴れ','雨']},{'area':{'name':'北部'},'weathers':['晴れ','くもり']}]},{'timeDefines':['2026-12-13T06:00:00+09:00','2026-12-13T12:00:00+09:00','2026-12-13T18:00:00+09:00','2026-12-14T00:00:00+09:00'],'areas':[{'area':{'name':'中部'},'pops':['10','30','20','40']},{'area':{'name':'北部'},'pops':['0','10','10','20']}]}]}])
def t(n,f):
    try:f();print('PASS',n)
    except Exception as e:print('FAIL',n,repr(e));sys.exit(1)
def a():
    W,rep=C.parse_jma(J,'2026-12-13',now);assert W['中部']=={'weather':'くもり時々晴れ','pop':30} and W['北部']['pop']==10
def b():
    try:C.parse_jma(J,'2026-12-13',now+datetime.timedelta(hours=30));assert 0
    except ValueError as e:assert '古い' in str(e)
def c():
    try:C.parse_jma(J,'2026-12-20',now);assert 0
    except ValueError as e:assert '対象日' in str(e)
def d():
    r=C.parse_rss('<?xml version="1.0"?><rss><channel><item><title>テスト 見出し</title><link>https://example.com/1</link><pubDate>Sat, 12 Dec 2026 09:00:00 +0900</pubDate></item></channel></rss>');assert r[0]['title']=='テスト 見出し' and r[0]['link'].endswith('/1')
    r=C.parse_rss('<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns="http://purl.org/rss/1.0/" xmlns:dc="http://purl.org/dc/elements/1.1/"><item><title>RDF見出し</title><link>https://example.com/2</link><dc:date>2026-12-12T10:00:00+09:00</dc:date></item></rdf:RDF>');assert r[0]['date'].startswith('2026-12-12')
def e():
    assert C.past_event('飲酒運転根絶フェアを12月8日に開催','2026-12-12') and not C.past_event('12月16日にセミナーを開催','2026-12-12') and not C.past_event('12月8日の大会で優勝','2026-12-12')
    assert C.classify('別府市で詐欺被害')[0]=='別府市' and C.classify('別府市で詐欺被害')[1][0]=='事件・事故'
def f():
    c=C.Collector(ed='2026-12-13',now=now);c.pref();c.gate();assert not c.items and any('PREF_APPROVED' in x for x in c.err) and any('GATE_APPROVED' in x for x in c.err)
for n,fn in [('気象庁JSON解析',a),('古い予報を拒否',b),('対象日なしを拒否',c),('RSS解析(RSS2.0/RDF)',d),('開催済み除外と分類',e),('未承認の取得元は取得しない',f)]:t(n,fn)

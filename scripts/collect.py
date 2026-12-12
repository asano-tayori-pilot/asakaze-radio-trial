"""Collect official Oita headlines and the same-day JMA forecast."""
import datetime
import email.utils
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET

JST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(JST)
EDITION = NOW.date()
UA = "AsakazeRadioTrial/1.0"
PREF = "https://www.pref.oita.jp"
JMA = "https://www.jma.go.jp"
LAST_REQUEST = {}
REGS=['大分市','別府市','中津市','日田市','佐伯市','臼杵市','津久見市','竹田市','豊後高田市','杵築市','宇佐市','豊後大野市','由布市','国東市','姫島村','日出町','九重町','玖珠町']
GK={'事件・事故':'逮捕 容疑 詐欺 事故 衝突 死亡 火災 不明 搬送 求刑 判決 殺害','政治・行政':'県議会 市議会 知事 市長 条例 予算 議案 方針 委員会 公務員 採用','経済':'企業 銀行 出展 半導体 経済 雇用 求人 景気 工場 賞与 ボーナス','医療・健康':'インフル 医療 病院 健康 感染 栄養 診療','福祉':'福祉 介護 高齢 障害 支援 被災','教育・子育て':'小学 中学 高校 大学 学校 児童 生徒 保育 子育て 教育 コンクール 壮行会','スポーツ':'トリニータ 大会 優勝 バスケ 野球 サッカー 駅伝 マラソン 全国大会 Ｂリーグ','文化・芸術':'展 公演 音楽 劇 文化 日展 芸術 神楽','観光・グルメ':'観光 温泉 グルメ イルミネーション カフェ 出店 フェス マップ','地域':'移住 地域 交流 復興 自治会'}
def classify(t):
    r=next((x for x in REGS if x in t),None);g=[k for k,v in GK.items() if any(w in t for w in v.split())] or ['地域']
    imp=1+(r is None and g[0] in('政治・行政','事件・事故'))+(1 if re.search('消息不明|過去最悪|速報|緊急|臨時',t) else 0)
    return r,g[:2],min(imp,3)

def fetch(url, limit):
    origin = urllib.parse.urlsplit(url).netloc
    time.sleep(max(0, LAST_REQUEST.get(origin, 0) + 2 - time.monotonic()))
    LAST_REQUEST[origin] = time.monotonic()
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=15) as response:
        if response.geturl() != url:
            raise ValueError("Unexpected redirect")
        date = response.headers.get("Date")
        if date and abs((NOW - email.utils.parsedate_to_datetime(date)).total_seconds()) > 21600:
            raise ValueError("Stale response")
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("Response too large")
        return raw


def get(url, limit=2000000):
    origin = urllib.parse.urlsplit(url)
    rules = urllib.robotparser.RobotFileParser()
    try:
        raw = fetch(f"{origin.scheme}://{origin.netloc}/robots.txt", 500000)
        rules.parse(raw.decode("utf-8", "replace").splitlines())
    except urllib.error.HTTPError as error:
        if error.code not in (404, 410):
            raise
        rules.allow_all = True
    if not rules.can_fetch(UA, url):
        raise ValueError("Source excludes this URL in robots.txt")
    return fetch(url, limit)


def headlines():
    feed = ET.fromstring(get(PREF + "/rss/10/list1.xml"))
    items = []
    seen = set()
    for item in feed.findall(".//{*}item"):
        title = " ".join((item.findtext("{*}title") or "").split())
        link = urllib.parse.urljoin(PREF, item.findtext("{*}link") or "")
        if not title or urllib.parse.urlsplit(link).netloc != "www.pref.oita.jp":
            continue
        if not link.startswith(PREF + "/") or link == PREF + "/" or link in seen:
            continue
        if re.search(r"逮捕|容疑|行方不明|個人情報|職員人事|合格発表|合格者名", title):
            continue
        try:
            published = datetime.date.fromisoformat(item.findtext("{*}date")[:10])
            end = item.findtext("{*}event_edate")
            if not 0 <= (EDITION - published).days <= 14:
                continue
            if end and datetime.date.fromisoformat(end[:10]) < EDITION:
                continue
        except (TypeError, ValueError):
            continue
        seen.add(link)
        region, genres, importance = classify(title)
        items.append(dict(
            id=hashlib.sha256(link.encode()).hexdigest()[:24],
            source="大分県", title=title[:250], short=title[:24], region=region,
            genres=genres, importance=importance, published=published.isoformat(),
            url=link, fetched=NOW.isoformat(),
        ))
    return sorted(items, key=lambda item: item["published"], reverse=True)[:24]


def weather():
    try:
        data = json.loads(get(JMA + "/bosai/forecast/data/forecast/440000.json"))[0]
        report = datetime.datetime.fromisoformat(data["reportDatetime"])
        if not 0 <= (NOW - report).total_seconds() <= 72000:
            return {}
        series = data["timeSeries"][0]
        day = next(i for i, date in enumerate(series["timeDefines"]) if date[:10] == EDITION.isoformat())
        probabilities = data["timeSeries"][1]
        pops = {area["area"]["name"]: area["pops"] for area in probabilities["areas"]}
        result = {}
        for area in series["areas"]:
            name = area["area"]["name"]
            values = [int(pop) for date, pop in zip(probabilities["timeDefines"], pops.get(name, []))
                      if date[:10] == EDITION.isoformat() and pop.isdigit()]
            result[name] = {"weather": re.sub(r"\s+", "", area["weathers"][day]),
                            "pop": max(values, default=None)}
        return result
    except (OSError, ValueError, IndexError, KeyError, StopIteration):
        return {}


if __name__ == "__main__":
    items = headlines()
    if len(items) < 10:
        raise SystemExit(f"Only {len(items)} eligible headlines; the previous edition stays live.")
    forecast = weather()
    with open("news.json", "w", encoding="utf-8") as output:
        json.dump(dict(edition=EDITION.isoformat(), items=items, weather=forecast), output, ensure_ascii=False)
    print(f"{EDITION}: {len(items)} official headlines; weather for {len(forecast)} areas")

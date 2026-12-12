"""Report edition metadata without printing articles, audio or credentials."""
import argparse
import base64
from collections import Counter
import datetime
import hashlib
import json
import os
import time
import urllib.request
from urllib.parse import urljoin, urlsplit

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

parser = argparse.ArgumentParser()
parser.add_argument("url")
parser.add_argument("--require-today", action="store_true")
args = parser.parse_args()
url = urlsplit(args.url)
if url.scheme != "https" or url.username or url.password or url.fragment or url.query:
    parser.error("Supply the HTTPS player URL only")
password = os.environ["ASAKAZE_PASSWORD"]
request = urllib.request.Request(urljoin(args.url.rstrip("/") + "/", f"payload.bin?check={time.time_ns()}"),
                                 headers={"Cache-Control": "no-cache"})
with urllib.request.urlopen(request, timeout=20) as response:
    raw = response.read(25 * 1024 * 1024 + 1)
if len(raw) > 25 * 1024 * 1024 or "大分".encode() in raw or password.encode() in raw:
    raise SystemExit("Unexpected plaintext or payload size")
envelope = json.loads(raw)
if set(envelope) != {"salt", "iv", "iter", "ct"}:
    raise SystemExit("Unexpected payload fields")
value = lambda key: base64.b64decode(envelope[key], validate=True)
key = hashlib.pbkdf2_hmac("sha256", password.encode(), value("salt"), envelope["iter"], 32)
edition = json.loads(AESGCM(key).decrypt(value("iv"), value("ct"), None))
meta = edition["meta"]
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()
if args.require_today and today != meta["date"]:
    raise SystemExit(f"Previous edition still deployed ({meta['date']})")
if len(meta["pool"]) < 10 or meta["seed"]:
    raise SystemExit("Current edition does not have enough live items")
print(json.dumps({
    "date": meta["date"], "generated": meta["generated"],
    "sources": Counter(item["source"] for item in meta["pool"]),
    "clips": len(edition["clips"]), "seed": meta["seed"],
    "sha256": hashlib.sha256(raw).hexdigest(),
}, ensure_ascii=False))

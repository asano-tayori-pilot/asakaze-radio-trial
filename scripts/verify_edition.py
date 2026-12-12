"""Verify the encrypted publication files and decode each audio segment."""
import base64
import datetime
import hashlib
import json
import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

root = Path(os.environ.get("ASAKAZE_OUTPUT", "dist"))
payload = root / "payload.bin"
if {path.name for path in root.iterdir()} != {"index.html", "sw.js", "payload.bin", "robots.txt", ".nojekyll"}:
    raise SystemExit("Unexpected files in publication directory")
if not 0 < payload.stat().st_size < 25 * 1024 * 1024:
    raise SystemExit("Publication payload rejected by size limits")
envelope = json.loads(payload.read_bytes())
decode = lambda key: base64.b64decode(envelope[key], validate=True)
key = hashlib.pbkdf2_hmac("sha256", os.environ["ASAKAZE_PASSWORD"].encode(),
                         decode("salt"), envelope["iter"], 32)
edition = json.loads(AESGCM(key).decrypt(decode("iv"), decode("ct"), None))
meta = edition["meta"]
clips = edition["clips"]
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()
if meta["date"] != today or len(meta["pool"]) < 10:
    raise SystemExit("Wrong edition date or insufficient headlines")
if not all("i:" + item["id"] in clips for item in meta["pool"]):
    raise SystemExit("Audio missing for one or more headlines")
def verify_audio(value):
    audio = base64.b64decode(value, validate=True)
    subprocess.run([os.environ.get("FFMPEG", "ffmpeg"), "-v", "error", "-xerror",
                    "-f", "mp3", "-i", "-", "-f", "null", "-"], input=audio, check=True)


with ThreadPoolExecutor(max_workers=4) as executor:
    list(executor.map(verify_audio, clips.values()))
print(f"Verified encrypted {today} edition generated at {meta['generated']}, "
      f"with {len(meta['pool'])} stories and {len(clips)} audio clips.")

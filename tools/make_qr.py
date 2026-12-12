"""Create meeting QR codes locally. Read the optional password from stdin."""
import argparse
from pathlib import Path
import sys
from urllib.parse import urlencode, urlsplit

import qrcode

parser = argparse.ArgumentParser()
parser.add_argument("url")
parser.add_argument("directory", type=Path)
parser.add_argument("--private-qr", action="store_true")
args = parser.parse_args()
url = urlsplit(args.url)
if url.scheme != "https" or not url.hostname or url.username or url.password or url.fragment or url.query:
    parser.error("Use an HTTPS URL without credentials, a query or a fragment")
args.directory.mkdir(parents=True, exist_ok=True)
qrcode.make(args.url, box_size=12, border=4).save(args.directory / "qr-url-only.png")
if args.private_qr:
    password = sys.stdin.read().strip()
    if not password:
        parser.error("Supply the password on stdin")
    path = args.directory / "qr-with-password.png"
    with path.open("wb") as output:
        path.chmod(0o600)
        qrcode.make(args.url + "#" + urlencode({"pw": password}), box_size=12, border=4).save(output, format="PNG")

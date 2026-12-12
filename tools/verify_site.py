"""Test listening in isolated Chromium contexts without printing credentials."""
import argparse
import datetime
import os
from urllib.parse import urlencode, urlsplit

from playwright.sync_api import expect, sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("url")
parser.add_argument("--browser")
parser.add_argument("--old", action="store_true")
args = parser.parse_args()
password = os.environ["ASAKAZE_PASSWORD"]

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=args.browser, headless=True)
    context = browser.new_context()
    page = context.new_page()
    page.goto(args.url, wait_until="domcontentloaded")
    expect(page.get_by_label("共通パスワード")).to_be_visible()
    expect(page.get_by_role("button", name="私のラジオを作る")).to_be_hidden()
    page.get_by_label("共通パスワード").fill("invalid")
    page.get_by_role("button", name="ひらく").click()
    expect(page.get_by_text("パスワードが違います")).to_be_visible(timeout=20000)
    page.get_by_label("共通パスワード").fill(password)
    page.get_by_role("button", name="ひらく").click()
    expect(page.get_by_role("button", name="私のラジオを作る")).to_be_visible(timeout=20000)
    page.locator("#nm").fill("たろう")
    page.get_by_label("お住まいの地域").select_option("中津市")
    page.get_by_role("button", name="地域", exact=True).click()
    page.get_by_role("button", name="私のラジオを作る").click()
    play = page.get_by_role("button", name="再生", exact=True)
    expect(play).to_be_enabled(timeout=30000)
    expect(page.get_by_text("おはようございます、たろうさん")).to_be_visible()
    if not args.old:
        today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
        expect(page.locator("#dt")).to_have_text(f"{today.month}月{today.day}日の朝")
    play.click()
    page.wait_for_function("() => { const a=document.querySelector('audio'); return !a.paused && a.currentTime > 0.5; }")
    duration = page.locator("audio").evaluate("audio => audio.duration")
    assert duration > 30
    assert page.evaluate("localStorage.getItem('asakaze-pw')") is None
    page.reload(wait_until="domcontentloaded")
    expect(page.get_by_label("共通パスワード")).to_be_visible()
    context.close()
    # A second clean session verifies QR compatibility and immediate removal from the URL.
    qr_context = browser.new_context()
    qr = qr_context.new_page()
    try:
        qr.goto(args.url + "#" + urlencode({"pw": password}), wait_until="domcontentloaded")
        expect(qr.get_by_role("button", name="私のラジオを作る")).to_be_visible(timeout=20000)
        assert not urlsplit(qr.url).fragment
    except Exception:
        raise SystemExit("Private QR browser flow failed") from None
    qr_context.close()
    print(f"Isolated Chromium sessions: correct password, invalid password, playback ({duration:.1f}s), reload, and private QR verified.")

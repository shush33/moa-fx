"""하이닉스·삼성전자 추정가 사이드바 띠 3장 (2026-12-31 네이비+골드 카드, 환율은 strips.py).
하이퍼리퀴드 xyz:SKHX·xyz:SMSN 선물 가격(달러) × 원/달러(Yahoo KRW=X) = 원화 추정가.
비교 기준: 장 마감 뒤·휴장일엔 마지막 정규장 종가, 장중엔 전날 종가 (Yahoo 000660.KS / 005930.KS).
제목은 시간에 따라: 장중 참고가 / 장 마감 후 추정가 / 주말 추정가 / 휴장일 추정가.
out/kr_head.png, out/kr_hynix.png, out/kr_samsung.png (170x30 띠, 2배 크기 340x60).
"""
import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
FONTS = HERE / "fonts"
KST = timezone(timedelta(hours=9))
K = 4   # 4배로 그려 2배로 줄임
W, H = 170 * K, 30 * K
STOCKS = [("kr_hynix", "SK하이닉스", "000660.KS", "xyz:SKHX"), ("kr_samsung", "삼성전자", "005930.KS", "xyz:SMSN")]
INK, SUB = (15, 23, 42), (71, 85, 105)
NAVY_T = dict(head=(20, 32, 72), line=(176, 188, 216), dot=(250, 204, 21))      # 추정가
GOLD_T = dict(head=(146, 104, 28), line=(226, 204, 158), dot=(255, 236, 190))   # 환율
DOWN, UP, FLAT = ((37, 99, 235), (239, 246, 255)), ((220, 38, 38), (254, 242, 242)), ((71, 85, 105), (241, 245, 249))


def F(w, s):
    return ImageFont.truetype(str(FONTS / f"Pretendard-{w}.otf"), int(s * K))


def save(im, key):
    OUT.mkdir(exist_ok=True)
    im.resize((340, 60), Image.LANCZOS).save(OUT / f"{key}.png")


def head(key, th, title, r1, r2):
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=6 * K, fill=th["head"])
    d.ellipse([8 * K, 12 * K, 14 * K, 18 * K], fill=th["dot"])
    d.text((19 * K, 15 * K), title, font=F("ExtraBold", 12.5), fill="white", anchor="lm")
    d.text((W - 8 * K, 10 * K), r1, font=F("Bold", 7.5), fill=(226, 240, 240), anchor="rm")
    d.text((W - 8 * K, 20.5 * K), r2, font=F("Bold", 7.5), fill=(226, 240, 240), anchor="rm")
    save(im, key)


def row(key, th, name, val, pct):
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=6 * K, fill="white", outline=th["line"], width=K)
    d.text((9 * K, 8.5 * K), name, font=F("Bold", 9), fill=SUB, anchor="lm")
    f = F("ExtraBold", 14)
    d.text((9 * K, 20.5 * K), val, font=f, fill=INK, anchor="lm")
    d.text((9 * K + d.textlength(val, font=f) + 2 * K, 21 * K), "원", font=F("Bold", 9), fill=SUB, anchor="lm")
    p = round(pct, 1)
    c, bg = FLAT if p == 0 else UP if p > 0 else DOWN
    t = "보합" if p == 0 else f"{'▲' if p > 0 else '▼'}{abs(p):.1f}%"
    f = F("ExtraBold", 11)
    w = d.textlength(t, font=f) + 11 * K
    d.rounded_rectangle([W - 7 * K - w, 6.5 * K, W - 7 * K, 23.5 * K], radius=6 * K, fill=bg)
    d.text((W - 7 * K - w / 2, 15 * K), t, font=f, fill=c, anchor="mm")
    save(im, key)


def get(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=20))


def yahoo(t):
    return get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=5d&interval=1d")["chart"]["result"][0]["meta"]


def status(now, last_trade):
    """last_trade: 마지막 정규장 거래 시각(KST)."""
    wd, hm = now.weekday(), now.hour * 100 + now.minute
    weekend = wd == 5 or wd == 6 or (wd == 4 and hm >= 1530) or (wd == 0 and hm < 900)
    if weekend:
        return "주말 추정가", False
    if 900 <= hm < 1530:
        if last_trade.date() != now.date() and hm >= 930:   # 장중인데 오늘 거래가 없으면 휴장
            return "휴장일 추정가", False
        return "장중 참고가", True
    if hm >= 1530 and last_trade.date() != now.date():
        return "휴장일 추정가", False
    return "장 마감 후 추정가", False


def main():
    now = datetime.now(KST)
    meta, ctx = get("https://api.hyperliquid.xyz/info", json.dumps({"type": "metaAndAssetCtxs", "dex": "xyz"}).encode())
    px = {u["name"]: float(c["markPx"]) for u, c in zip(meta["universe"], ctx)}
    fx = float(yahoo("KRW=X")["regularMarketPrice"])
    rows, title = [], None
    for key, name, yt, hl in STOCKS:
        m = yahoo(yt)
        last = datetime.fromtimestamp(m["regularMarketTime"], KST)
        if title is None:
            title, open_ = status(now, last)
        base = float(m.get("chartPreviousClose") or m["previousClose"]) if open_ else float(m["regularMarketPrice"])
        est = px[hl] * fx
        rows.append((key, name, est, (est / base - 1) * 100))
    head("kr_head", NAVY_T, title, now.strftime("%H:%M 기준"), "공식 시세 아님")
    for key, name, est, pct in rows:
        row(key, NAVY_T, name, f"{est:,.0f}", pct)
    print(title, fx, [(n, round(e), round(p, 2)) for _, n, e, p in rows])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:   # 실패하면 예전 그림을 그대로 둔다
        print("실패:", e)
        sys.exit(1)

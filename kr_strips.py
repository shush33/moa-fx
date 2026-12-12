"""하이닉스·삼성전자 추정가 사이드바 띠 3장 (2026-12-12 사용자 요청, 시안 B 다크).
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
S = 2
W, H = 170 * S, 30 * S
RED, BLUE, GOLD = (226, 48, 56), (36, 99, 235), (255, 210, 77)
BG_HEAD, BG_ROW, NAME, VAL, SUB = (18, 24, 40), (28, 36, 58), (170, 180, 200), (255, 255, 255), (130, 140, 165)
STOCKS = [("kr_hynix", "SK하이닉스", "000660.KS", "xyz:SKHX"), ("kr_samsung", "삼성전자", "005930.KS", "xyz:SMSN")]


def F(w, s):
    return ImageFont.truetype(str(FONTS / f"Pretendard-{w}.otf"), int(s))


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
    OUT.mkdir(exist_ok=True)
    # 제목 띠
    im = Image.new("RGB", (W, H), BG_HEAD)
    d = ImageDraw.Draw(im)
    d.ellipse([7 * S, 12 * S, 13 * S, 18 * S], fill=GOLD)
    d.text((17 * S, 15 * S), title, font=F("ExtraBold", 11.5 * S), fill=GOLD, anchor="lm")
    d.text((W - 5 * S, 10 * S), now.strftime("%H:%M 기준"), font=F("Bold", 7 * S), fill=SUB, anchor="rm")
    d.text((W - 5 * S, 21 * S), "공식 시세 아님", font=F("Bold", 7 * S), fill=SUB, anchor="rm")
    im.save(OUT / "kr_head.png")
    for key, name, est, pct in rows:
        im = Image.new("RGB", (W, H), BG_ROW)
        d = ImageDraw.Draw(im)
        d.text((7 * S, 9 * S), name, font=F("Bold", 8 * S), fill=NAME, anchor="lm")
        d.text((7 * S, 21 * S), f"{est:,.0f}원", font=F("ExtraBold", 12 * S), fill=VAL, anchor="lm")
        col = RED if pct >= 0 else BLUE
        t = f"{'▲' if pct >= 0 else '▼'}{abs(pct):.2f}%"
        f = F("ExtraBold", 11 * S)
        w = d.textlength(t, font=f) + 10 * S
        d.rounded_rectangle([W - 5 * S - w, 7 * S, W - 5 * S, 23 * S], radius=8 * S, fill=col)
        d.text((W - 5 * S - w / 2, 15 * S), t, font=f, fill="white", anchor="mm")
        im.save(OUT / f"{key}.png")
    print(title, fx, [(n, round(e), round(p, 2)) for _, n, e, p in rows])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:   # 실패하면 예전 그림을 그대로 둔다
        print("실패:", e)
        sys.exit(1)

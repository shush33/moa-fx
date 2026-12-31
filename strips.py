"""네이버 위젯용 환율 띠 3장 (2026-11-18). 네이버 직접등록 위젯은 높이를 30px로 고정해서
카드 한 장 대신 170x30 띠 3장(제목·달러·엔화)을 위젯 3개로 쌓는다.

  python widgets/fx/strips.py   → out/fx_head.png, out/fx_usd.png, out/fx_jpy.png (2배 크기 340x60)

자료(2026-11-20 바꿈, 사용자 "오늘이 11.20인데 매일 업데이트가 안 되나"):
  1순위 Yahoo Finance 시세(KRW=X, JPYKRW=X, 거의 실시간) — 제목에 "11.20 09시" 처럼 한국 시각
  실패하면 Frankfurter(유럽중앙은행, 하루 한 번 한국 자정쯤) — 제목에 "11.19 기준"
"""
import json
import urllib.request
from datetime import datetime, timedelta, timezone

from kr_strips import GOLD_T, head, row
from make_fx import fetch

KST = timezone(timedelta(hours=9))


def yahoo(sym):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1d&interval=5m"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    m = json.load(urllib.request.urlopen(req, timeout=20))["chart"]["result"][0]["meta"]
    now, prev = float(m["regularMarketPrice"]), float(m["chartPreviousClose"])
    return now, prev, datetime.fromtimestamp(m["regularMarketTime"], KST)


def fetch_live():
    """(라벨, (달러 지금, 전일), (100엔 지금, 전일))"""
    try:
        un, up, t = yahoo("KRW=X")
        jn, jp, _ = yahoo("JPYKRW=X")
        if not (900 < un < 2500 and 3 < jn < 20):      # 엉뚱한 값이면 버림
            raise ValueError((un, jn))
        return f"{t.month}.{t.day} {t:%H:%M}", (un, up), (jn * 100, jp * 100)
    except Exception as e:
        print("yahoo 실패, 유럽중앙은행 자료로:", e)
        usd, jpy = fetch()
        day = usd[-1][0]
        lab = f"{int(day[5:7])}.{int(day[8:10])} 기준"
        return lab, (usd[-1][1], usd[-2][1]), (jpy[-1][1], jpy[-2][1])


if __name__ == "__main__":
    label, usd, jpy = fetch_live()
    head("fx_head", GOLD_T, "환율", label, "시장 환율 참고")
    row("fx_usd", GOLD_T, "1달러", f"{usd[0]:,.2f}", (usd[0] / usd[1] - 1) * 100)
    row("fx_jpy", GOLD_T, "100엔", f"{jpy[0]:,.2f}", (jpy[0] / jpy[1] - 1) * 100)
    print("ok", label, usd, jpy)

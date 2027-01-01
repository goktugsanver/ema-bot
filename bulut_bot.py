import json
import os
import pandas as pd
import requests
import yfinance as yf

TOKEN = os.environ["TOKEN"].strip()
CHAT_ID = os.environ["CHAT_ID"].strip()
SEMBOLLER = {"GC=F": "ALTIN", "NQ=F": "NASDAQ", "ES=F": "S&P 500", "BTC-USD": "BITCOIN", "ETH-USD": "ETHEREUM"}
DOSYA = "durum.json"


def gonder(mesaj):
    r = requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                      data={"chat_id": CHAT_ID, "text": mesaj}, timeout=20)
    if not r.ok:
        raise SystemExit("Telegram hatasi: " + r.text)


try:
    with open(DOSYA) as f:
        durum = json.load(f)
except (OSError, ValueError):
    durum = {}

if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
    gonder("Bulut botu çalışıyor ✅")

for sembol, ad in SEMBOLLER.items():
    df = yf.Ticker(sembol).history(period="5d", interval="5m")
    if df.empty:
        print(ad, "için veri yok")
        continue
    # Kapanmamış mumu at
    if df.index[-1] + pd.Timedelta("5min") > pd.Timestamp.now(tz=df.index.tz):
        df = df.iloc[:-1]
    fark = (df["Close"].ewm(span=9, adjust=False).mean()
            - df["Close"].ewm(span=20, adjust=False).mean())
    # GitHub gecikirse diye son 12 mumda (1 saat) en yeni kesişimi ara
    yukari = (fark > 0) & (fark.shift() <= 0)
    asagi = (fark < 0) & (fark.shift() >= 0)
    son = df.index[-12:]
    kesisimler = son[(yukari | asagi).loc[son]]
    if len(kesisimler) == 0:
        print(ad, "kesişim yok")
        continue
    zaman = kesisimler[-1]
    sinyal = ("🟢 EMA 9, EMA 20'yi YUKARI kesti" if yukari.loc[zaman]
              else "🔴 EMA 9, EMA 20'yi AŞAĞI kesti")
    mum = str(zaman)
    if durum.get(sembol) != mum:
        saat = zaman.tz_convert("Europe/Istanbul")
        gonder(f"{ad} (5 dakikalık)\n{sinyal}\nFiyat: {df['Close'].loc[zaman]:.2f}\nMum: {saat:%d.%m %H:%M}")
        durum[sembol] = mum
        with open(DOSYA, "w") as f:
            json.dump(durum, f)

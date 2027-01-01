import json
import os
import pandas as pd
import requests
import yfinance as yf

TOKEN = os.environ["TOKEN"].strip()
CHAT_ID = os.environ["CHAT_ID"].strip()
SEMBOLLER = {"GC=F": "ALTIN", "NQ=F": "NASDAQ"}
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
    df = yf.Ticker(sembol).history(period="3mo", interval="1h")
    if df.empty:
        print(ad, "için veri yok")
        continue
    # Kapanmamış mumu at
    if df.index[-1] + pd.Timedelta("1h") > pd.Timestamp.now(tz=df.index.tz):
        df = df.iloc[:-1]
    fark = (df["Close"].ewm(span=9, adjust=False).mean()
            - df["Close"].ewm(span=20, adjust=False).mean())
    if fark.iloc[-2] <= 0 < fark.iloc[-1]:
        sinyal = "🟢 EMA 9, EMA 20'yi YUKARI kesti"
    elif fark.iloc[-2] >= 0 > fark.iloc[-1]:
        sinyal = "🔴 EMA 9, EMA 20'yi AŞAĞI kesti"
    else:
        print(ad, "kesişim yok")
        continue
    mum = str(df.index[-1])
    if durum.get(sembol) != mum:
        gonder(f"{ad} (1 saatlik)\n{sinyal}\nFiyat: {df['Close'].iloc[-1]:.2f}\nMum: {mum[:16]}")
        durum[sembol] = mum
        with open(DOSYA, "w") as f:
            json.dump(durum, f)

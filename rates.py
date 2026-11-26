import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pandas as pd
import requests

ARCHIVE_URL = "https://www.cbr-xml-daily.ru/archive/{:%Y/%m/%d}/daily_json.js"
DAILY_URL = "https://www.cbr-xml-daily.ru/daily_json.js"

session = requests.Session()
_cache = {}


def get_json(url):
    for attempt in range(3):
        try:
            response = session.get(url, timeout=15)
        except requests.exceptions.RequestException:
            time.sleep(1)
            continue
        if response.status_code == 200:
            return response.json()
        if response.status_code == 404:
            return None
        time.sleep(1)
    return None


def currency_list():
    data = get_json(DAILY_URL)
    if data is None:
        return {}
    return {code: v["Name"] for code, v in sorted(data["Valute"].items())}


def day_rates(day):
    if day not in _cache:
        _cache[day] = get_json(ARCHIVE_URL.format(day))
    return _cache[day]


def history(codes, days):
    start = date.today() - timedelta(days=days)
    all_days = [start + timedelta(days=i) for i in range(days + 1)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(day_rates, all_days))
    rows = []
    for day, data in zip(all_days, results):
        if data is None:
            continue
        row = {"Дата": day}
        for code in codes:
            v = data["Valute"].get(code)
            if v:
                row[code] = round(v["Value"] / v["Nominal"], 4)
        rows.append(row)
    return pd.DataFrame(rows)


def summary(df, codes):
    result = []
    for code in codes:
        if code not in df:
            continue
        s = df[code].dropna()
        result.append({
            "Валюта": code,
            "Начало": s.iloc[0],
            "Конец": s.iloc[-1],
            "Изменение, %": round((s.iloc[-1] / s.iloc[0] - 1) * 100, 2),
            "Минимум": s.min(),
            "Максимум": s.max(),
            "Среднее": round(s.mean(), 4),
        })
    return pd.DataFrame(result)

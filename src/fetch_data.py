"""Загрузка данных Банка России: курс USD/RUB, ключевая ставка, инфляция (г/г).

Запуск: python src/fetch_data.py  -> CSV-файлы в data/
"""
import re
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import pandas as pd
import requests

DATA = Path(__file__).resolve().parent.parent / "data"
START = date(2014, 1, 1)
HEADERS = {"User-Agent": "Mozilla/5.0 (student research project)"}


def fetch_usd(end: date) -> pd.DataFrame:
    url = "https://www.cbr.ru/scripts/XML_dynamic.asp"
    params = {"date_req1": START.strftime("%d/%m/%Y"), "date_req2": end.strftime("%d/%m/%Y"),
              "VAL_NM_RQ": "R01235"}
    r = requests.get(url, params=params, headers=HEADERS, timeout=60)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    rows = []
    for rec in root.findall("Record"):
        nominal = float(rec.find("Nominal").text.replace(",", "."))
        value = float(rec.find("Value").text.replace(",", "."))
        rows.append((pd.to_datetime(rec.get("Date"), dayfirst=True), value / nominal))
    return pd.DataFrame(rows, columns=["date", "usd_rub"])


def _table_cells(html: str) -> list[str]:
    return re.findall(r"<td>([^<]*)</td>", html)


def fetch_key_rate(end: date) -> pd.DataFrame:
    url = "https://www.cbr.ru/hd_base/KeyRate/"
    params = {"UniDbQuery.Posted": "True", "UniDbQuery.From": START.strftime("%d.%m.%Y"),
              "UniDbQuery.To": end.strftime("%d.%m.%Y")}
    r = requests.get(url, params=params, headers=HEADERS, timeout=60)
    r.raise_for_status()
    c = _table_cells(r.text)
    df = pd.DataFrame({"date": pd.to_datetime(c[0::2], dayfirst=True),
                       "key_rate": [float(x.replace(",", ".")) for x in c[1::2]]})
    return df.sort_values("date").reset_index(drop=True)


def fetch_inflation(end: date) -> pd.DataFrame:
    url = "https://www.cbr.ru/hd_base/infl/"
    params = {"UniDbQuery.Posted": "True", "UniDbQuery.From": START.strftime("%d.%m.%Y"),
              "UniDbQuery.To": end.strftime("%d.%m.%Y")}
    r = requests.get(url, params=params, headers=HEADERS, timeout=60)
    r.raise_for_status()
    c = _table_cells(r.text)
    df = pd.DataFrame({"month": pd.to_datetime(c[0::4], format="%m.%Y"),
                       "cpi_yoy": [float(x.replace(",", ".")) for x in c[2::4]]})
    return df.sort_values("month").reset_index(drop=True)


def main() -> None:
    DATA.mkdir(exist_ok=True)
    end = date.today()
    for name, fn in [("usd_rub", fetch_usd), ("key_rate", fetch_key_rate), ("inflation", fetch_inflation)]:
        df = fn(end)
        df.to_csv(DATA / f"{name}.csv", index=False)
        print(f"{name}: {len(df)} строк, {df.iloc[0,0].date()} — {df.iloc[-1,0].date()}")


if __name__ == "__main__":
    main()

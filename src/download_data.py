"""NYC 311 Service Requests (erm2-nwe9) verisinden 2025'te açılmış talepleri indirir.

Socrata SODA API ile indirme yapar. Yıl 12 aya bölünür ve aylar paralel
indirilir; her ay kendi içinde unique_key'e göre sayfalanır (keyset). Her sayfa
data/raw/parts/<YYYY-MM>/ altına ayrı bir parquet dosyası olarak yazılır;
script yarıda kesilirse yeniden çalıştırıldığında kaldığı yerden devam eder.
Sonunda tüm parçalar data/raw/nyc311_2025.parquet dosyasında birleştirilir.

Kullanım:
    python src/download_data.py                 # tam 2025 indirmesi
    python src/download_data.py --months 1 --max-pages 1   # deneme

İsteğe bağlı: SOCRATA_APP_TOKEN ortam değişkeni tanımlıysa istek başlığına
eklenir (hız sınırını gevşetir). Tanımlı değilse token'sız çalışır.
"""

from __future__ import annotations

import argparse
import io
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.csv"
YEAR = 2025
PAGE_SIZE = 50_000

ROOT = Path(__file__).resolve().parents[1]
PARTS_DIR = ROOT / "data" / "raw" / "parts"
OUT_FILE = ROOT / "data" / "raw" / "nyc311_2025.parquet"


def month_filter(month: int) -> str:
    start = f"{YEAR}-{month:02d}-01T00:00:00"
    end = f"{YEAR + 1}-01-01T00:00:00" if month == 12 else f"{YEAR}-{month + 1:02d}-01T00:00:00"
    return f"created_date >= '{start}' AND created_date < '{end}'"


def make_session() -> requests.Session:
    session = requests.Session()
    token = os.environ.get("SOCRATA_APP_TOKEN")
    if token:
        session.headers["X-App-Token"] = token
    return session


def fetch_page(session: requests.Session, month: int, after_key: str | None) -> pd.DataFrame:
    where = month_filter(month)
    if after_key is not None:
        where += f" AND unique_key > '{after_key}'"
    params = {"$where": where, "$order": "unique_key", "$limit": PAGE_SIZE}

    for attempt in range(1, 7):
        try:
            resp = session.get(BASE_URL, params=params, timeout=600)
            resp.raise_for_status()
            # Tüm sütunlar metin olarak okunur; tip dönüşümü hazırlık aşamasında yapılır.
            return pd.read_csv(io.StringIO(resp.text), dtype=str, keep_default_na=False,
                               na_values=[""])
        except (requests.RequestException, pd.errors.ParserError) as exc:
            wait = min(2 ** attempt * 5, 120)
            print(f"  [{YEAR}-{month:02d}] hata (deneme {attempt}): {exc} -> {wait} sn",
                  flush=True)
            time.sleep(wait)
    raise RuntimeError(f"{YEAR}-{month:02d}: sayfa 6 denemede indirilemedi.")


def download_month(month: int, max_pages: int | None, t0: float) -> int:
    """Bir ayı indirir; o ay için toplam satır sayısını döndürür."""
    mdir = PARTS_DIR / f"{YEAR}-{month:02d}"
    mdir.mkdir(parents=True, exist_ok=True)
    done_flag = mdir / "_DONE"
    parts = sorted(mdir.glob("part_*.parquet"))

    if done_flag.exists():
        n = sum(pd.read_parquet(p, columns=["unique_key"]).shape[0] for p in parts)
        print(f"[{YEAR}-{month:02d}] zaten tamam ({n:,} satır).", flush=True)
        return n

    after_key = None
    if parts:
        after_key = pd.read_parquet(parts[-1], columns=["unique_key"])["unique_key"].max()
    n_parts = len(parts)
    session = make_session()
    pages = 0

    while max_pages is None or pages < max_pages:
        df = fetch_page(session, month, after_key)
        if df.empty:
            done_flag.touch()
            break
        n_parts += 1
        df.to_parquet(mdir / f"part_{n_parts:04d}.parquet", index=False)
        after_key = df["unique_key"].max()
        pages += 1
        print(f"[{YEAR}-{month:02d}] parça {n_parts:3d}: {len(df):6,} satır "
              f"| {time.time() - t0:6.0f} sn", flush=True)
        if len(df) < PAGE_SIZE:
            done_flag.touch()
            break

    return sum(pd.read_parquet(p, columns=["unique_key"]).shape[0]
               for p in mdir.glob("part_*.parquet"))


def combine_parts() -> None:
    parts = sorted(PARTS_DIR.glob("*/part_*.parquet"))
    df = pd.concat((pd.read_parquet(p) for p in parts), ignore_index=True)
    before = len(df)
    df = df.drop_duplicates(subset="unique_key")
    df.to_parquet(OUT_FILE, index=False)
    print(f"Birleştirildi: {len(df):,} satır, {df.shape[1]} sütun "
          f"({before - len(df)} tekrar silindi) -> {OUT_FILE}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--months", type=int, nargs="*", default=list(range(1, 13)),
                        help="İndirilecek aylar (varsayılan: 1..12).")
    parser.add_argument("--max-pages", type=int, default=None,
                        help="Her ay için en fazla bu kadar yeni sayfa (deneme için).")
    parser.add_argument("--workers", type=int, default=4, help="Paralel ay sayısı.")
    args = parser.parse_args()

    PARTS_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    totals: dict[int, int] = {}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(download_month, m, args.max_pages, t0): m for m in args.months}
        for fut in as_completed(futures):
            totals[futures[fut]] = fut.result()

    for m in sorted(totals):
        print(f"{YEAR}-{m:02d}: {totals[m]:,} satır")
    print(f"Toplam: {sum(totals.values()):,} satır | {time.time() - t0:.0f} sn")

    all_done = all((PARTS_DIR / f"{YEAR}-{m:02d}" / "_DONE").exists() for m in range(1, 13))
    if all_done:
        combine_parts()
    else:
        print("Tüm aylar tamamlanmadı; birleştirme atlandı (tekrar çalıştırınca devam eder).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

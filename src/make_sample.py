"""2025 ham verisinden kapanmış talepleri seçip 400.000 kayıtlık örneklem alır.

Proje önerisi §2: 2025'te açılmış talepler arasından kapanmış olanlar
(closed_date dolu) seçilir ve random_state=42 ile 400.000 kayıtlık basit
rastgele örneklem alınır. Hedef değişken (gec_cozum) burada yalnızca bilgi
amaçlı özetlenir; asıl hedef oluşturma ve temizlik hazırlık aşamasında yapılır.

Kullanım:
    python src/make_sample.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "raw" / "nyc311_2025.parquet"
OUT_FILE = ROOT / "data" / "processed" / "sample_400k.parquet"

SAMPLE_SIZE = 400_000
RANDOM_STATE = 42


def main() -> None:
    df = pd.read_parquet(RAW_FILE)
    print(f"2025'te açılmış talep: {len(df):,}")

    closed = df[df["closed_date"].notna()].sort_values("unique_key").reset_index(drop=True)
    print(f"Kapanmış talep:        {len(closed):,}")

    sample = closed.sample(n=SAMPLE_SIZE, random_state=RANDOM_STATE).reset_index(drop=True)
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    sample.to_parquet(OUT_FILE, index=False)
    print(f"Örneklem:              {len(sample):,} satır, {sample.shape[1]} sütun -> {OUT_FILE}")

    created = pd.to_datetime(sample["created_date"])
    closed_dt = pd.to_datetime(sample["closed_date"])
    days = (closed_dt - created).dt.total_seconds() / 86_400
    print(f"Örneklemde >7 gün oranı: {(days > 7).mean():.4f}")
    print(f"Örneklemde negatif süre: {(days < 0).sum():,} kayıt")


if __name__ == "__main__":
    main()

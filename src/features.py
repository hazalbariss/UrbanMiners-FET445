"""Veri temizliği, hedef değişken ve öznitelik türetme.

Proje önerisi §3–§4'teki kararları uygular. Burada yalnızca satır bazında,
eğitim verisinden bir şey öğrenmeyen dönüşümler yapılır (tip dönüşümü, hedef,
tarih öznitelikleri, sütun seçimi). Eksik doldurma, kodlama ve ölçekleme gibi
veriden öğrenilen adımlar src/pipeline.py içindeki Pipeline'da yapılır.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_FILE = ROOT / "data" / "processed" / "sample_400k.parquet"

TARGET = "gec_cozum"
THRESHOLD_DAYS = 7

# Talep açıldığı anda bilinmeyen (sızıntı) sütunlar.
LEAKAGE_COLS = ["closed_date", "status", "resolution_description",
                "resolution_action_updated_date", "due_date"]

# Kimlik, adres düzeyinde metin veya tekrar eden bilgi.
ID_TEXT_COLS = ["unique_key", "bbl", "incident_address", "street_name",
                "cross_street_1", "cross_street_2", "intersection_street_1",
                "intersection_street_2", "landmark", "location", "agency_name",
                # lat/lon ile aynı bilgiyi farklı koordinat sisteminde taşır
                "x_coordinate_state_plane", "y_coordinate_state_plane",
                # borough ile neredeyse aynı
                "park_borough"]

# %95'ten fazlası boş olan sütunlar (EDA §3).
SPARSE_COLS = ["taxi_company_borough", "taxi_pick_up_location", "road_ramp",
               "bridge_highway_direction", "bridge_highway_segment",
               "bridge_highway_name", "vehicle_type", "facility_type",
               "park_facility_name"]

# Modelde kullanılacak öznitelikler.
NUMERIC_FEATURES = ["latitude", "longitude", "saat", "haftanin_gunu", "ay"]
BINARY_FEATURES = ["hafta_sonu", "mesai_disi", "kavsak"]
LOW_CARD_FEATURES = ["agency", "borough", "open_data_channel_type", "address_type"]
HIGH_CARD_FEATURES = ["complaint_type", "descriptor", "descriptor_2", "location_type",
                      "incident_zip", "city", "community_board", "council_district",
                      "police_precinct"]
CATEGORICAL_FEATURES = LOW_CARD_FEATURES + HIGH_CARD_FEATURES
FEATURES = NUMERIC_FEATURES + BINARY_FEATURES + CATEGORICAL_FEATURES

PLACEHOLDERS = ["Unspecified", "UNSPECIFIED", "N/A", "NA", "0 Unspecified"]


def load_sample(path: Path = SAMPLE_FILE) -> pd.DataFrame:
    return pd.read_parquet(path)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Tipleri dönüştürür, yer tutucu değerleri eksik yapar, hatalı süreleri atar."""
    df = df.copy()
    for c in ["created_date", "closed_date", "due_date", "resolution_action_updated_date"]:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    for c in ["latitude", "longitude", "x_coordinate_state_plane", "y_coordinate_state_plane"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    obj_cols = df.select_dtypes(include=["object", "str"]).columns
    df[obj_cols] = df[obj_cols].replace(PLACEHOLDERS, np.nan)

    # Posta kodu: yalnızca 5 haneli geçerli kodlar tutulur.
    zip5 = df["incident_zip"].astype("string").str.extract(r"^(\d{5})", expand=False)
    df["incident_zip"] = zip5.astype(object).where(zip5.notna(), np.nan)

    # NYC sınırları dışındaki koordinatlar hatalı kabul edilir.
    bad_geo = ~(df["latitude"].between(40.45, 40.95) & df["longitude"].between(-74.3, -73.65))
    df.loc[bad_geo, ["latitude", "longitude"]] = np.nan

    # Kapanışı açılıştan önce olan kayıtlar çıkarılır.
    dur = (df["closed_date"] - df["created_date"]).dt.total_seconds()
    df = df[dur >= 0].reset_index(drop=True)
    return df


def add_target(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    days = (df["closed_date"] - df["created_date"]).dt.total_seconds() / 86_400
    df[TARGET] = (days > THRESHOLD_DAYS).astype(int)
    return df


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    cd = df["created_date"]
    df["saat"] = cd.dt.hour
    df["haftanin_gunu"] = cd.dt.day_of_week  # 0 = Pazartesi
    df["ay"] = cd.dt.month
    df["hafta_sonu"] = (df["haftanin_gunu"] >= 5).astype(int)
    # Mesai: hafta içi 09:00–16:59
    df["mesai_disi"] = (~cd.dt.hour.between(9, 16) | (df["hafta_sonu"] == 1)).astype(int)
    df["kavsak"] = (df["address_type"] == "INTERSECTION").astype(int)
    return df


def build_dataset(df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Örneklemden model tablosunu üretir: FEATURES + hedef + created_date.

    created_date modele girmez; yalnızca zamansal kayma kontrolünde ayırım için tutulur.
    """
    if df is None:
        df = load_sample()
    df = add_time_features(add_target(clean(df)))
    out = df[["unique_key", "created_date"] + FEATURES + [TARGET]].copy()
    for c in CATEGORICAL_FEATURES:
        out[c] = out[c].astype(object)
    return out


def dropped_columns_table() -> pd.DataFrame:
    rows = ([(c, "sızıntı") for c in LEAKAGE_COLS]
            + [(c, "kimlik / adres metni / tekrar") for c in ID_TEXT_COLS]
            + [(c, "%95'ten fazla boş") for c in SPARSE_COLS])
    return pd.DataFrame(rows, columns=["sütun", "çıkarılma nedeni"])

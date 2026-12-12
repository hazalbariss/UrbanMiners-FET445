"""Ortak ön işleme (ColumnTransformer), veri ayırımı ve değerlendirme yardımcıları.

Tüm veriden öğrenilen adımlar (eksik doldurma, kodlama, ölçekleme) burada
Pipeline içinde tanımlanır; böylece çapraz doğrulamada her katta yalnızca o
katın eğitim verisinden öğrenilir ve test kümesine bilgi sızmaz.

Üç ön işleme türü vardır:
  * "linear": lojistik regresyon için. Sayısallar medyanla doldurulup
    StandardScaler ile ölçeklenir; tüm kategorikler "Bilinmiyor" ile doldurulup
    one-hot kodlanır (nadir kategoriler min_frequency ile "infrequent" altında
    birleşir). Seyrek (sparse) çıktı verir.
  * "tree": Random Forest için. Sayısallar medyanla doldurulur (ölçekleme yok);
    düşük kardinaliteli kategorikler one-hot, yüksek kardinaliteli olanlar
    TargetEncoder ile kodlanır. Yoğun (dense) çıktı.
  * "hgb": HistGradientBoosting için. Sayısal eksikler doldurulmaz (model NaN'ı
    doğrudan işler); düşük kardinaliteli kategorikler OrdinalEncoder ile doğal
    kategorik öznitelik olarak verilir; yüksek kardinaliteliler TargetEncoder.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import (average_precision_score, f1_score, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler, TargetEncoder

from features import (BINARY_FEATURES, CATEGORICAL_FEATURES, FEATURES, HIGH_CARD_FEATURES,
                      LOW_CARD_FEATURES, NUMERIC_FEATURES, TARGET, build_dataset)

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
TRAIN_FILE = PROCESSED / "train.parquet"
TEST_FILE = PROCESSED / "test.parquet"

RANDOM_STATE = 42
TEST_SIZE = 0.20
MIN_FREQUENCY = 100
UNKNOWN = "Bilinmiyor"


# --------------------------------------------------------------------------- #
# Ön işleme
# --------------------------------------------------------------------------- #
def _cat_imputer() -> SimpleImputer:
    return SimpleImputer(strategy="constant", fill_value=UNKNOWN)


def _onehot(sparse: bool) -> OneHotEncoder:
    return OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=MIN_FREQUENCY,
                         sparse_output=sparse)


def make_preprocessor(kind: str = "linear") -> ColumnTransformer:
    if kind == "linear":
        num = Pipeline([("impute", SimpleImputer(strategy="median")),
                        ("scale", StandardScaler())])
        cat = Pipeline([("impute", _cat_imputer()), ("onehot", _onehot(sparse=True))])
        transformers = [
            ("num", num, NUMERIC_FEATURES),
            ("bin", "passthrough", BINARY_FEATURES),
            ("cat", cat, CATEGORICAL_FEATURES),
        ]
        return ColumnTransformer(transformers, sparse_threshold=1.0)

    if kind == "tree":
        num = SimpleImputer(strategy="median")
        low = Pipeline([("impute", _cat_imputer()), ("onehot", _onehot(sparse=False))])
        high = Pipeline([("impute", _cat_imputer()),
                         ("target", TargetEncoder(target_type="binary", cv=cv_splitter()))])
        transformers = [
            ("num", num, NUMERIC_FEATURES),
            ("bin", "passthrough", BINARY_FEATURES),
            ("low", low, LOW_CARD_FEATURES),
            ("high", high, HIGH_CARD_FEATURES),
        ]
        return ColumnTransformer(transformers, sparse_threshold=0.0)

    if kind == "hgb":
        # Eksik sayısal değerler doldurulmaz: HistGradientBoosting NaN'ı doğrudan işler.
        # Düşük kardinaliteli kategorikler tamsayıya çevrilir ve modele doğal kategorik
        # olarak verilir (HGB_CATEGORICAL_MASK); eksik/bilinmeyen değer NaN kalır.
        low = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan,
                             encoded_missing_value=np.nan)
        high = Pipeline([("impute", _cat_imputer()),
                         ("target", TargetEncoder(target_type="binary", cv=cv_splitter()))])
        transformers = [
            ("num", "passthrough", NUMERIC_FEATURES),
            ("bin", "passthrough", BINARY_FEATURES),
            ("low", low, LOW_CARD_FEATURES),
            ("high", high, HIGH_CARD_FEATURES),
        ]
        return ColumnTransformer(transformers, sparse_threshold=0.0)

    raise ValueError(f"Bilinmeyen tür: {kind!r} ('linear', 'tree' veya 'hgb')")


# make_preprocessor("hgb") çıktısında doğal kategorik sütunların konumu
HGB_CATEGORICAL_MASK = ([False] * (len(NUMERIC_FEATURES) + len(BINARY_FEATURES))
                        + [True] * len(LOW_CARD_FEATURES) + [False] * len(HIGH_CARD_FEATURES))


# --------------------------------------------------------------------------- #
# Veri ayırımı
# --------------------------------------------------------------------------- #
def make_split(save: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Model tablosunu üretir ve tabakalı %80/20 ayırır (bir kez, random_state=42)."""
    data = build_dataset()
    train, test = train_test_split(data, test_size=TEST_SIZE, stratify=data[TARGET],
                                   random_state=RANDOM_STATE)
    train = train.reset_index(drop=True)
    test = test.reset_index(drop=True)
    if save:
        PROCESSED.mkdir(parents=True, exist_ok=True)
        train.to_parquet(TRAIN_FILE, index=False)
        test.to_parquet(TEST_FILE, index=False)
    return train, test


def load_split() -> tuple[pd.DataFrame, pd.DataFrame]:
    if not (TRAIN_FILE.exists() and TEST_FILE.exists()):
        return make_split(save=True)
    return pd.read_parquet(TRAIN_FILE), pd.read_parquet(TEST_FILE)


def xy(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    X = df[FEATURES].copy()
    for c in CATEGORICAL_FEATURES:
        X[c] = X[c].astype(object)
    return X, df[TARGET]


def temporal_split(df: pd.DataFrame, holdout_months: tuple[int, ...] = (11, 12)):
    """Zamansal kayma kontrolü: son iki ayı (Kasım–Aralık) ayrı tutar."""
    month = pd.to_datetime(df["created_date"]).dt.month
    mask = month.isin(holdout_months)
    return df[~mask].reset_index(drop=True), df[mask].reset_index(drop=True)


def cv_splitter(n_splits: int = 5) -> StratifiedKFold:
    return StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=RANDOM_STATE)


# --------------------------------------------------------------------------- #
# Değerlendirme
# --------------------------------------------------------------------------- #
def best_f1_threshold(y_true, proba) -> tuple[float, float]:
    """F1'i en yükselten karar eşiğini döndürür (out-of-fold tahminlerde kullanılır)."""
    prec, rec, thr = precision_recall_curve(y_true, proba)
    f1 = np.where(prec + rec > 0, 2 * prec * rec / (prec + rec), 0)[:-1]
    i = int(np.argmax(f1))
    return float(thr[i]), float(f1[i])


MODELS_DIR = ROOT / "models"
CV_RESULTS_FILE = ROOT / "reports" / "cv_sonuclari.csv"


def save_oof(name: str, proba, index=None) -> Path:
    """Out-of-fold olasılıklarını models/oof_<name>.parquet olarak kaydeder."""
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    path = MODELS_DIR / f"oof_{name}.parquet"
    pd.DataFrame({"proba": np.asarray(proba)}, index=index).to_parquet(path)
    return path


def record_cv(name: str, metrics: dict, params: dict | None = None) -> pd.DataFrame:
    """Modelin çapraz doğrulama sonucunu reports/cv_sonuclari.csv'ye yazar (aynı ad güncellenir)."""
    row = {"model": name, **{k: round(float(v), 4) for k, v in metrics.items()},
           "parametreler": "" if not params else str(params)}
    if CV_RESULTS_FILE.exists():
        table = pd.read_csv(CV_RESULTS_FILE, encoding="utf-8-sig")
        table = table[table["model"] != name]
        table = pd.concat([table, pd.DataFrame([row])], ignore_index=True)
    else:
        table = pd.DataFrame([row])
    CV_RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(CV_RESULTS_FILE, index=False, encoding="utf-8-sig")
    return table


def evaluate(y_true, proba, threshold: float = 0.5) -> dict[str, float]:
    pred = (np.asarray(proba) >= threshold).astype(int)
    return {
        "PR-AUC": average_precision_score(y_true, proba),
        "ROC-AUC": roc_auc_score(y_true, proba),
        "F1": f1_score(y_true, pred, zero_division=0),
        "Precision": precision_score(y_true, pred, zero_division=0),
        "Recall": recall_score(y_true, pred, zero_division=0),
        "Eşik": threshold,
    }

# UrbanMiners — FET445 Veri Madenciliği Projesi

**Araştırma sorusu:** Bir NYC 311 şikâyeti, açıldığı anda bilinen bilgilere göre 7 günden uzun sürede mi çözülür?

- **Rota:** İkili sınıflandırma
- **Hedef:** `gec_cozum` = 1 eğer `closed_date − created_date > 7 gün`, aksi hâlde 0 (örneklemde pozitif oran %15,96)
- **Veri seti:** [NYC 311 Service Requests from 2020 to Present](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9) — 2025'te açılmış 3.655.759 talepten kapanmış olanlar (3.601.555) arasından `random_state=42` ile 400.000 kayıtlık örneklem (indirme tarihi: 12.12.2026)
- **Başarı ölçütü:** Test kümesinde PR-AUC ≥ 0,45; pozitif sınıf F1'i çoğunluk sınıfı modelinden ve basit lojistik regresyondan yüksek

## Sonuçlar (test kümesi, 79.980 kayıt)

| Model | PR-AUC | ROC-AUC | F1 | Precision | Recall | Eşik (OOF) |
|---|---|---|---|---|---|---|
| Dummy (çoğunluk sınıfı) | 0,160 | 0,500 | 0,000 | 0,000 | 0,000 | 0,50 |
| Basit lojistik regresyon | 0,786 | 0,958 | 0,739 | 0,691 | 0,793 | 0,50 |
| Lojistik regresyon (balanced, ayarlı) | 0,787 | 0,959 | 0,756 | 0,667 | 0,873 | 0,74 |
| Random Forest | 0,820 | 0,965 | 0,768 | 0,681 | 0,880 | 0,39 |
| HistGradientBoosting | 0,827 | 0,967 | 0,773 | 0,692 | 0,876 | 0,40 |
| Ensemble: soft Voting | 0,823 | 0,966 | 0,766 | 0,683 | 0,873 | 0,52 |
| **Ensemble: Stacking** | **0,828** | **0,967** | **0,774** | 0,695 | 0,873 | 0,42 |

Başarı ölçütünün tüm maddeleri karşılandı. Karar eşikleri yalnızca eğitim kümesindeki out-of-fold tahminlerden seçildi; test kümesi en sonda bir kez kullanıldı.
Zamansal kayma kontrolünde (Ocak–Ekim'de eğit, Kasım–Aralık'ta test et) HistGradientBoosting'in PR-AUC'si 0,827'den 0,773'e düşüyor.

## Defterler

| Defter | İçerik |
|---|---|
| [01_eda](notebooks/01_eda.ipynb) | Keşifsel veri analizi: hedef, eksik değerler, kardinalite, kurum/şikâyet/zaman/konuma göre gecikme, sızıntı kontrolü |
| [02_hazirlik](notebooks/02_hazirlik.ipynb) | Temizlik, öznitelikler, çıkarılan sütunlar, %80/20 ayırım, `ColumnTransformer`, Dummy temel model |
| [03_lojistik_regresyon](notebooks/03_lojistik_regresyon.ipynb) | Basit ve balanced LR, `alpha` araması, doğrulama eğrisi (bias–variance), katsayı yorumu |
| [04_random_forest](notebooks/04_random_forest.ipynb) | Derinlik/yaprak doğrulama eğrileri, öğrenme eğrisi, arama, permütasyon önemi |
| [05_hist_gradient_boosting](notebooks/05_hist_gradient_boosting.ipynb) | İterasyon eğrisi ve erken durdurma, arama, permütasyon önemi |
| [06_degerlendirme](notebooks/06_degerlendirme.ipynb) | Voting ve Stacking ensemble, adım adım iyileşme, test değerlendirmesi, zamansal kayma, ilçe/kurum hata analizi |

## Ekip

| Ad Soyad | Sorumluluk |
|---|---|
| Abdullah Hamza Savdır | Veri hazırlığı ve pipeline, lojistik regresyon, HistGradientBoosting |
| Hazal Barış | Keşifsel veri analizi (EDA), Random Forest, değerlendirme ve eşik seçimi |

## Klasör yapısı

```
data/raw/          ham indirilen veri (repoda yok; src/download_data.py ile üretilir)
data/processed/    400 bin satırlık örneklem ve train/test (repoda yok; src/make_sample.py ve 02 defteri ile üretilir)
notebooks/         01–06 defterleri (çıktıları içinde kayıtlı)
src/               indirme, örneklem, öznitelik, pipeline ve grafik stili kodu
reports/           cv_sonuclari.csv, test_sonuclari.csv ve figures/ altındaki grafikler
models/            eğitilmiş modeller ve OOF tahminleri (repoda yok)
```

## Yeniden üretme

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\download_data.py
.\.venv\Scripts\python.exe src\make_sample.py
```

Ardından `notebooks/` altındaki defterleri 01'den 06'ya sırayla çalıştırın. Veri her gün güncellendiği için farklı bir tarihte indirilen veriyle sayılar küçük farklar gösterebilir.

## Yöntem özeti

- Sızıntı yapan sütunlar çıkarılır: `closed_date`, `status`, `resolution_description`, `resolution_action_updated_date`, `due_date`
- `created_date`'ten saat, gün, ay, hafta sonu ve mesai dışı; `address_type`'tan kavşak öznitelikleri türetilir
- scikit-learn `Pipeline` / `ColumnTransformer`; one-hot (`min_frequency`), `TargetEncoder`, HGB için doğal kategorik ve NaN desteği
- Modeller: DummyClassifier, lojistik regresyon (basit ve `class_weight="balanced"`), Random Forest, HistGradientBoosting, Voting ve Stacking ensemble
- %80/20 tabakalı ayırım, eğitimde 5 katlı `StratifiedKFold` + `RandomizedSearchCV`
- Düzenlileştirme ve bias–variance: LR'de `alpha`, RF'de derinlik/yaprak, HGB'de iterasyon, erken durdurma ve `l2_regularization`
- Birincil metrik PR-AUC; ikincil F1, recall, ROC-AUC; eşik out-of-fold tahminlerde F1'e göre seçilir
- Son iki ayı ayrı tutan zamansal kayma kontrolü; ilçe ve kurum bazında hata analizi

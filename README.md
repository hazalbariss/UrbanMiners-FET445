# UrbanMiners — FET445 Veri Madenciliği Projesi

**Araştırma sorusu:** Bir NYC 311 şikâyeti, açıldığı anda bilinen bilgilere göre 7 günden uzun sürede mi çözülür?

- **Rota:** İkili sınıflandırma
- **Hedef:** `gec_cozum` = 1 eğer `closed_date − created_date > 7 gün`, aksi hâlde 0 (2025'te pozitif oran ≈ %14,8)
- **Veri seti:** [NYC 311 Service Requests from 2020 to Present](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9) — 2025'te açılmış ve kapanmış taleplerden `random_state=42` ile 400.000 kayıtlık örneklem
- **Başarı ölçütü:** Test kümesinde PR-AUC ≥ 0,45; pozitif sınıf F1'i çoğunluk sınıfı modelinden ve basit lojistik regresyondan yüksek

## Ekip

| Ad Soyad | Sorumluluk |
|---|---|
| Abdullah Hamza Savdır | Veri hazırlığı ve pipeline, lojistik regresyon, HistGradientBoosting |
| Hazal Barış | Keşifsel veri analizi (EDA), Random Forest, değerlendirme ve eşik seçimi |

## Klasör yapısı

```
data/raw/          ham indirilen veri (repoda yok)
data/processed/    400 bin satırlık örneklem (repoda yok)
notebooks/         EDA, modelleme ve değerlendirme defterleri
src/               yeniden kullanılabilir Python kodu (indirme, öznitelik, pipeline)
reports/figures/   rapordaki grafikler
models/            eğitilmiş modeller (repoda yok)
```

## Kurulum

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Yöntem özeti

- Sızıntı yapan sütunlar çıkarılır: `closed_date`, `status`, `resolution_description`, `resolution_action_updated_date`, `due_date`
- `created_date`'ten saat, gün, ay, hafta sonu ve mesai dışı öznitelikleri türetilir
- scikit-learn `Pipeline` / `ColumnTransformer`; one-hot (`min_frequency`) ve `TargetEncoder`
- Modeller: DummyClassifier, Lojistik Regresyon (`class_weight="balanced"`), Random Forest, HistGradientBoosting
- %80/20 tabakalı ayrım, eğitimde 5 katlı `StratifiedKFold` + `RandomizedSearchCV`
- Birincil metrik PR-AUC; ikincil F1, recall, ROC-AUC; eşik out-of-fold tahminlerde F1'e göre seçilir
- Son iki ayı ayrı tutan zamansal kayma kontrolü

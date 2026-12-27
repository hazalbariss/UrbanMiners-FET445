# UrbanMiners — FET445 Veri Madenciliği Projesi

**Araştırma sorusu:** Bir NYC 311 şikâyeti, açıldığı anda bilinen bilgilere göre 7 günden uzun sürede mi çözülür?

- **Rota:** İkili sınıflandırma
- **Hedef:** `gec_cozum` = 1 eğer `closed_date − created_date > 7 gün`, aksi hâlde 0 (örneklemde pozitif oran %15,96)
- **Veri seti:** [NYC 311 Service Requests from 2020 to Present](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9) — 2025'te açılmış 3.655.759 talepten kapanmış olanlar (3.601.555) arasından `random_state=42` ile 400.000 kayıtlık örneklem (indirme tarihi: 12.12.2026)
- **Depodaki veri dosyası:** [data/processed/sample_400k.parquet](data/processed/sample_400k.parquet) (400.000 satır, 44 sütun, 49 MB); projede kullanılan örneklemin kendisidir
- **Başarı ölçütü:** Test kümesinde PR-AUC ≥ 0,45; pozitif sınıf F1'i çoğunluk sınıfı modelinden ve basit lojistik regresyondan yüksek
- **Rapor:** [HazalBaris_23040101040_UrbanMiners_FET445_ProjectReport.pdf](reports/HazalBaris_23040101040_UrbanMiners_FET445_ProjectReport.pdf) ([Word sürümü](reports/HazalBaris_23040101040_UrbanMiners_FET445_ProjectReport.docx))
- **Proje önerisi:** [HazalBaris_23040101040_UrbanMiners_FET445_ProjectOutline.pdf](reports/HazalBaris_23040101040_UrbanMiners_FET445_ProjectOutline.pdf)
- **PowerPoint sunumu:** [HazalBaris_23040101040_UrbanMiners_FET445_Presentation.pptx](reports/HazalBaris_23040101040_UrbanMiners_FET445_Presentation.pptx)
- **Sunum videosu:** [YouTube](https://youtu.be/Pd7uxgl8p0k) · [HazalBaris_23040101040_UrbanMiners_FET445_Presentation.mp4](reports/HazalBaris_23040101040_UrbanMiners_FET445_Presentation.mp4)

## Ekip

| Ad Soyad | Öğrenci no | Sorumluluk |
|---|---|---|
| Hazal Barış | 23040101040 | EDA, karar ağacı, Random Forest, ensemble ve test değerlendirmesi |
| Abdullah Hamza Savdır | 23040101050 | Veri hazırlığı ve pipeline, lojistik regresyon, HistGradientBoosting |

## Sonuçlar

Çapraz doğrulama: eğitim kümesinde 5 katlı `StratifiedKFold`, tüm modeller için aynı katlar (ortalama ± standart sapma).
Test: 79.980 kayıt; model, hiperparametre veya eşik seçiminde kullanılmadı. İlk test değerlendirmesinden sonra karşılaştırmaya karar ağacı eklendi ve ek bir öznitelik denemesi (kurum iş yükü) de testte ölçüldü; bu deneme final modele alınmadı. Eşikler eğitim kümesindeki out-of-fold tahminlerde F1'e göre seçildi.

| Model | ÇD PR-AUC | ÇD F1 | Test PR-AUC | Test ROC-AUC | Test F1 | Test precision | Test recall |
|---|---|---|---|---|---|---|---|
| Dummy (çoğunluk sınıfı) | 0,160 ± 0,000 | 0,000 ± 0,000 | 0,160 | 0,500 | 0,000 | 0,000 | 0,000 |
| Basit lojistik regresyon | 0,777 ± 0,004 | 0,733 ± 0,004 | 0,786 | 0,958 | 0,739 | 0,691 | 0,793 |
| Lojistik regresyon (balanced, ayarlı) | 0,781 ± 0,004 | 0,756 ± 0,003 | 0,787 | 0,959 | 0,756 | 0,667 | 0,873 |
| Karar ağacı (ayarlı) | 0,792 ± 0,005 | 0,756 ± 0,006 | 0,799 | 0,961 | 0,756 | 0,658 | 0,889 |
| Random Forest | 0,814 ± 0,004 | 0,764 ± 0,004 | 0,820 | 0,965 | 0,768 | 0,681 | 0,880 |
| HistGradientBoosting | 0,819 ± 0,004 | 0,769 ± 0,004 | 0,827 | 0,967 | 0,773 | 0,692 | 0,876 |
| Ensemble: soft Voting | 0,816 ± 0,004 | 0,764 ± 0,004 | 0,823 | 0,966 | 0,766 | 0,683 | 0,873 |
| **Ensemble: Stacking** | **0,819 ± 0,004** | **0,769 ± 0,005** | **0,828** | **0,967** | **0,774** | 0,695 | 0,873 |

Başarı ölçütünün tüm maddeleri karşılandı. Kat bazındaki tüm metrikler `reports/cv_kat_sonuclari.csv` dosyasındadır.
Zamansal kayma kontrolünde (Ocak–Ekim'de eğit, Kasım–Aralık'ta test et) HistGradientBoosting'in PR-AUC'si 0,827'den 0,773'e düşüyor.

## Notebook'lar

Numara sırasıyla çalıştırılır; her notebook'u adındaki ekip üyesi hazırlamıştır.

| # | Notebook | Sorumlu | İçerik |
|---|---|---|---|
| 1 | [HazalBaris_23040101040_UrbanMiners_FET445_1](notebooks/HazalBaris_23040101040_UrbanMiners_FET445_1.ipynb) | Hazal Barış | Keşifsel veri analizi: hedef, eksik değerler, kardinalite, kurum/şikâyet/zaman/konuma göre gecikme, sızıntı kontrolü |
| 2 | [AbdullahHamzaSavdir_23040101050_UrbanMiners_FET445_2](notebooks/AbdullahHamzaSavdir_23040101050_UrbanMiners_FET445_2.ipynb) | Abdullah Hamza Savdır | Temizlik, öznitelikler, çıkarılan sütunlar, %80/20 ayırım, `ColumnTransformer`, Dummy temel model |
| 3 | [AbdullahHamzaSavdir_23040101050_UrbanMiners_FET445_3](notebooks/AbdullahHamzaSavdir_23040101050_UrbanMiners_FET445_3.ipynb) | Abdullah Hamza Savdır | Basit ve balanced lojistik regresyon, `alpha` araması, doğrulama eğrisi (bias–variance), katsayı yorumu |
| 4 | [HazalBaris_23040101040_UrbanMiners_FET445_4](notebooks/HazalBaris_23040101040_UrbanMiners_FET445_4.ipynb) | Hazal Barış | Karar ağacı: derinlik/yaprak doğrulama eğrileri, arama, ağacın ilk seviyeleri |
| 5 | [HazalBaris_23040101040_UrbanMiners_FET445_5](notebooks/HazalBaris_23040101040_UrbanMiners_FET445_5.ipynb) | Hazal Barış | Random Forest: doğrulama eğrileri, öğrenme eğrisi, arama, permütasyon önemi |
| 6 | [AbdullahHamzaSavdir_23040101050_UrbanMiners_FET445_6](notebooks/AbdullahHamzaSavdir_23040101050_UrbanMiners_FET445_6.ipynb) | Abdullah Hamza Savdır | HistGradientBoosting: iterasyon eğrisi ve erken durdurma, arama, permütasyon önemi |
| 7 | [HazalBaris_23040101040_UrbanMiners_FET445_7](notebooks/HazalBaris_23040101040_UrbanMiners_FET445_7.ipynb) | Hazal Barış | Voting ve Stacking, kat bazında ortalama ± std, test değerlendirmesi, zamansal kayma, ilçe/kurum hata analizi |

## Klasör yapısı

```
data/raw/          ham indirilen veri (repoda yok; src/download_data.py ile üretilir)
data/processed/    400 bin satırlık örneklem (sample_400k.parquet, repoda); train/test 2 numaralı notebook ile üretilir
notebooks/         1–7 numaralı notebook'lar (çıktıları içinde kayıtlı)
src/               indirme, örneklem, öznitelik, pipeline ve grafik stili kodu
reports/           rapor, proje önerisi, sonuç tabloları (*.csv) ve figures/ altındaki grafikler
models/            eğitilmiş modeller ve OOF tahminleri (repoda yok; notebook'lar üretir)
```

## Yeniden üretme

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\download_data.py
.\.venv\Scripts\python.exe src\make_sample.py
```

Örneklem depoda hazır olduğu için `download_data.py` ve `make_sample.py` adımları isteğe bağlıdır. Yalnızca ham veriyi yeniden indirmek isterseniz çalıştırın; `make_sample.py` depodaki örneklemin üzerine yazar.

Ardından `notebooks/` altındaki notebook'ları 1'den 7'ye sırayla çalıştırın. 2 numara eğitim/test ayırımını kaydeder; 3–6 modelleri ve OOF tahminlerini `models/` altına yazar; 7 numara ensemble'ı kurar ve modelleri test kümesinde değerlendirir. Ortam: Python 3.12, sürümler `requirements.txt`'te sabit, tüm rastgele işlemlerde `random_state=42`. Veri her gün güncellendiği için farklı bir tarihte indirilen veriyle sayılar küçük farklar gösterebilir.

## Veri sözlüğü (modelde kullanılan öznitelikler)

| Öznitelik | Tür | Birim / aralık | Açıklama |
|---|---|---|---|
| `agency` | kategorik | 15 düzey | Talebi üstlenen kurum (NYPD, HPD, DSNY …) |
| `borough` | kategorik | 5 düzey | İlçe |
| `open_data_channel_type` | kategorik | 5 düzey | Başvuru kanalı |
| `address_type` | kategorik | 6 düzey | Adres türü |
| `complaint_type` | kategorik | 171 düzey | Şikâyet türü |
| `descriptor` | kategorik | 826 düzey | Şikâyet ayrıntısı |
| `descriptor_2` | kategorik | 700 düzey | İkinci düzey ayrıntı (%62 boş) |
| `location_type` | kategorik | 133 düzey | Konum türü |
| `incident_zip` | kategorik | 246 düzey | 5 haneli posta kodu |
| `city` | kategorik | 71 düzey | Şehir/semt adı |
| `community_board` | kategorik | 76 düzey | Topluluk kurulu |
| `council_district` | kategorik | 51 düzey | Belediye meclisi bölgesi |
| `police_precinct` | kategorik | 77 düzey | Polis bölgesi |
| `latitude`, `longitude` | sayısal | derece | Konum (NYC dışı değerler eksik) |
| `saat` | sayısal | 0–23 | Açılış saati |
| `haftanin_gunu` | sayısal | 0–6 | Açılış günü (0 = Pazartesi) |
| `ay` | sayısal | 1–12 | Açılış ayı |
| `hafta_sonu` | ikili | 0 / 1 | Cumartesi veya Pazar |
| `mesai_disi` | ikili | 0 / 1 | Hafta içi 09:00–16:59 dışı ya da hafta sonu |
| `kavsak` | ikili | 0 / 1 | `address_type` = INTERSECTION |
| `gec_cozum` | ikili (hedef) | 0 / 1 | `closed_date − created_date` > 7 gün |

## Yöntem özeti

- Sızıntı yapan sütunlar çıkarılır: `closed_date`, `status`, `resolution_description`, `resolution_action_updated_date`, `due_date`
- `created_date`'ten saat, gün, ay, hafta sonu ve mesai dışı; `address_type`'tan kavşak öznitelikleri türetilir
- scikit-learn `Pipeline` / `ColumnTransformer`; one-hot (`min_frequency`), `TargetEncoder`, HGB için doğal kategorik ve NaN desteği
- Modeller: DummyClassifier, lojistik regresyon (basit ve `class_weight="balanced"`), karar ağacı, Random Forest, HistGradientBoosting, Voting ve Stacking ensemble
- %80/20 tabakalı ayırım, eğitimde 5 katlı `StratifiedKFold` + `RandomizedSearchCV`
- Düzenlileştirme ve bias–variance: LR'de `alpha`, karar ağacı ve RF'de derinlik/yaprak, HGB'de iterasyon, erken durdurma ve `l2_regularization`
- Birincil metrik PR-AUC; ikincil F1, recall, ROC-AUC; eşik out-of-fold tahminlerde F1'e göre seçilir
- Son iki ayı ayrı tutan zamansal kayma kontrolü; ilçe ve kurum bazında hata analizi

# UrbanMiners — FET445 sunum videosu konuşma metni

Ekip: Hazal Barış (23040101040), Abdullah Hamza Savdır (23040101050)
Video sınırı: en fazla 10 dakika. Hesap dakikada ~130 kelime: tahmini 8:43. Sayılar sesli okununca 9–9,5 dakikaya çıkar; 10 dakikayı geçmez.
Slayt sırası sunum dosyasındaki `deck.json` sırasıdır (16 slayt).

Sayılar README, `reports/test_sonuclari.csv`, `reports/cv_kat_sonuclari.csv` ve slaytlardan alınmıştır. Metinde ondalıklar konuşma diliyle yazıldı ("sıfır virgül sekiz yüz yirmi sekiz" diye okunabilir).

---

## 1. Kapak — Hazal · ~0:24

Merhaba, biz UrbanMiners ekibiyiz. Ben Hazal Barış, yanımda Abdullah Hamza Savdır var. FET445 Veri Madenciliği dersi final projemizi anlatacağız. Sorumuz şu: New York'ta açılan bir 311 talebi, yedi günden uzun sürer mi? Ve bunu talep açıldığı anda tahmin edebilir miyiz? Kod, notebook'lar ve rapor GitHub depomuzda.

## 2. Araştırma sorusu — Hazal · ~0:38

311, New York'un belediye şikâyet hattı. 2025'te yaklaşık 3,65 milyon talep açılmış. Biz kapanmış talepler arasından rastgele 400 bin kayıtlık bir örneklem aldık. Hedefimiz ikili: kapanış ile açılış arasındaki süre yedi günü aşıyorsa bir, aşmıyorsa sıfır. Taleplerin yaklaşık yüzde on altısı yedi günü aşıyor. Yani pozitif sınıf azınlıkta. Bu yüzden birincil metriğimiz PR-AUC. Başarı ölçütümüz de baştan belliydi: test PR-AUC en az 0,45 olacak. Pozitif sınıfın F1'i de Dummy modelden ve basit lojistik regresyondan yüksek olacak.

## 3. Veri ve hazırlık — Abdullah · ~0:46

Ben veri hazırlığı ve pipeline kısmını anlatayım. Yalnızca talep açıldığı anda bilinen 21 öznitelik kullandık. Kurum, şikâyet türü, ilçe, konum türü, başvuru kanalı, açılış saati ve konum bunların başında. Bazı sütunları bilerek çıkardık. Kapanış tarihi, durum ve çözüm açıklaması gibi sütunlar talep kapandıktan sonra bilinir. Bunları kullansaydık sonuç yapay olarak iyi görünürdü; bu bir sızıntı. Yüzde doksan beşten fazlası boş on sütunu ve kapanışı açılıştan önce görünen 102 kaydı da attık. Veriyi tabakalı olarak yüzde seksen, yüzde yirmi ayırdık: 319.918 eğitim, 79.980 test kaydı. Tüm kodlama adımları Pipeline içinde, böylece teste bilgi sızmıyor.

## 4. Keşifsel analiz: çözüm süresi — Hazal · ~0:27

Keşifsel analizden iki bulgu göstereceğim. Birincisi süre dağılımı. Medyan çözüm süresi 0,28 gün, yani yaklaşık yedi saat. Ama yüzde doksan beşlik dilim 52,7 gün, en uzun süre 684 gün. Dağılım çok sağa çarpık. Bu yüzden süreyi doğrudan tahmin etmek yerine yedi gün eşiğiyle sınıflandırma yaptık. Bu hem daha kararlı hem daha kolay yorumlanıyor.

## 5. Keşifsel analiz: kurum ve şikâyet türü — Hazal · ~0:36

İkinci bulgu: gecikmeyi en çok kurum ayırıyor. Verinin yaklaşık yarısı NYPD'nin ve bu talepler neredeyse hiç yedi günü aşmıyor. Buna karşılık EDC'de oran yüzde yüz, TLC'de yüzde yetmiş yedi, DOB'da yüzde elli beş. Aynı kurumun içinde bile fark büyük. HPD'de sıcak su şikâyetleri yüzde sıfır, kapı-pencere şikâyetleri yüzde altmış dört geç. Mesai saatinde açılan talepler de gece açılanlardan daha sık gecikiyor. Bu güçlü ayrışma, iyi bir PR-AUC'nin mümkün olduğunu erkenden gösterdi.

## 6. Yöntem — Abdullah · ~0:37

Yöntemimiz basitten karmaşığa ilerledi. Önce Dummy, yani her talebe "geç değil" diyen model. Sonra lojistik regresyon, karar ağacı, Random Forest, HistGradientBoosting ve son olarak Voting ve Stacking ensemble'ları. Ön işleme Pipeline ve ColumnTransformer ile yapıldı. Kodlama her çapraz doğrulama katında yalnızca o katın eğitim verisinden öğreniliyor. Hiperparametreleri beş katlı StratifiedKFold içinde RandomizedSearchCV ile aradık, seçim metriği PR-AUC. Karar eşiğini out-of-fold tahminlerde F1'e göre seçtik. Test kümesini ise en sonda yalnızca bir kez kullandık.

## 7. Düzenlileştirme: LR ve Random Forest — Abdullah, sonra Hazal · ~0:35

**Abdullah:** Her model ailesinde karmaşıklığı kontrol eden parametreyi taradık. Lojistik regresyonda bu, düzenlileştirme gücü alpha. Alpha büyüdükçe eğitim ve doğrulama skorları birlikte düşüyor; bu yüksek bias. Küçük alpha'da iki skor arasındaki fark yalnızca 0,011, yani aşırı öğrenme yok. Seçilen alpha 0,746.

**Hazal:** Random Forest'ta ise ağaç derinliğine baktık. Derinlik arttıkça eğitim skoru 0,96'ya çıkıyor, doğrulama 0,79 civarında kalıyor. Tek ağaçlar ezberliyor, yani variance yüksek. Ama bagging ile ortalama alınınca doğrulama skoru düşmüyor.

## 8. Düzenlileştirme: HistGradientBoosting — Abdullah · ~0:27

Boosting'de karmaşıklık iterasyon sayısıyla artıyor. Eğitim kaybı sürekli düşüyor. Doğrulama kaybı ise önce düşüp sonra yükseliyor: klasik U eğrisi. Öğrenme oranı 0,3'te en düşük doğrulama kaybı 70. iterasyonda, 0,1'de 310. iterasyonda. Erken durdurma bu noktayı eğitimin yüzde onunu ayırarak buluyor. Final modelimiz 676 iterasyonda durdu. l2 düzenlileştirmesi olmadan eğitim kaybı bile kararsızlaştı.

## 9. Sonuçlar: adım adım — Hazal · ~0:26

Şimdi sonuçlara geçelim. Dummy'den HGB'ye kadar her adım bir öncekini geçti. En büyük sıçrama Dummy'den lojistik regresyona geçişte. İkinci sıçrama tek karar ağacından RF ve HGB gibi ağaç topluluklarına geçişte. Ağaçlar kurum, şikâyet türü ve ay arasındaki etkileşimleri yakalıyor. Test skorları çapraz doğrulamaya çok yakın, fark 0,01'in altında. Yani aşırı öğrenme görmüyoruz.

## 10. Test tablosu — Hazal · ~0:28

Test kümesinde 79.980 talep var. PR-AUC sıralaması şöyle: Dummy 0,160. Balanced lojistik regresyon 0,787. Karar ağacı 0,799. Random Forest 0,820. HistGradientBoosting 0,827. En iyisi Stacking, 0,828. Stacking ile HGB arasındaki fark yalnızca 0,001. Çünkü modeller aynı bilgiye dayanıyor ve hataları büyük ölçüde örtüşüyor. Pratikte HGB tek başına da yeterli. Stacking, 12.764 geç talebin 11.149'unu yakaladı.

## 11. Başarı ölçütü — Hazal · ~0:22

Proje önerisinde koyduğumuz dört ölçütün dördü de karşılandı. Hedef PR-AUC 0,45 idi, test PR-AUC 0,828. Bu, temel çizginin 5,2 katı. F1 0,774; Dummy'nin sıfırından ve basit lojistik regresyonun 0,739'undan yüksek. Recall 0,873, yani geç çözülecek her sekiz talepten yedisi baştan yakalanıyor.

## 12. Öznitelik önemi — Abdullah · ~0:33

Peki model neye bakıyor? Permütasyon önemiyle ölçtük: bir özniteliği karıştırınca PR-AUC ne kadar düşüyor? Şikâyet türü 0,202, kurum 0,141, şikâyet açıklaması 0,123 düşüş getiriyor. Yani kararı talebin ne olduğu ve kime gittiği belirliyor. Ay dördüncü sırada. Hafta sonu, mesai dışı ve kavşak neredeyse etkisiz, çünkü bu bilgi şikâyet türü ve saatte zaten var. Random Forest'ta ise descriptor birinci; modeller ilişkili sütunlar arasında bilgiyi farklı paylaştırıyor.

## 13. Zamansal kayma — Hazal · ~0:35

Rastgele ayırımda eğitim ve test aynı aylardan geliyor. Gerçek kullanımı taklit etmek için son iki ayı ayrı tuttuk. HGB'yi yalnızca Ocak–Ekim verisiyle yeniden eğittik ve Kasım–Aralık'ta test ettik. PR-AUC 0,827'den 0,773'e düştü. ROC-AUC ise neredeyse aynı kaldı: 0,966'dan 0,964'e. Olası nedenler: mevsimsel şikâyet karışımı, eğitimde görülmemiş ay değerleri, daha düşük pozitif oran ve sağdan sansürlenme. Düşüş var ama model hâlâ temel çizginin çok üzerinde. Gerçek kullanımda düzenli yeniden eğitim gerekir.

## 14. Hata analizi — Hazal · ~0:34

Hataları ilçe ve kurum bazında da inceledik. Manhattan ve Queens'te PR-AUC 0,86'nın üzerinde, Bronx'ta 0,77. Bronx'ta recall 0,92 ama taleplerin yüzde yirmi ikisi geç tahmin ediliyor; gerçek oran yüzde on altı. Kurumlarda en zor grup DEP: PR-AUC 0,44, recall 0,25. DSNY'de 0,60, DHS'de 0,56. Bu kurumlarda geç oranı düşük ve aynı şikâyet türü içinde süreler çok değişken. 311 kullanımı mahalleye göre değiştiği için bu farklar adalet açısından izlenmeli.

## 15. Sınırlılıklar — Abdullah · ~0:48

Sonuçları bazı sınırlılıklarla birlikte okumak gerekiyor. Sınıf dengesizliği için PR-AUC ve eşik seçimi kullandık. Yıl sonunda açılıp hâlâ açık olan talepler örneklemde yok; bu sağdan sansürlenme. Zamansal kaymayı ayrı testle ölçtük. İlçeler arasında hata profilleri farklı, izlenmeli. Önem değerleri ilişkisel, nedensel değil. Son olarak veri her gün güncelleniyor: pozitif oran öneri aşamasındaki yüzde 14,8'den yüzde 15,96'ya çıktı. Bu yüzden sonuçların yeniden üretilebilir olmasına dikkat ettik. Python 3.12 kullandık, sürümler requirements dosyasında sabit, tüm rastgele işlemlerde random_state 42. İndirme ve örneklem script'leri, ardından bir'den yediye notebook'lar çalıştırılınca aynı sonuçlar alınıyor. Farklı tarihte indirilen veriyle sayılar küçük farklar gösterebilir.

## 16. Sonuç — Hazal, kapanış ikisi · ~0:27

**Hazal:** Özetle, gecikme riski talep açıldığı anda tahmin edilebiliyor. Stacking ile PR-AUC 0,828, F1 0,774, recall 0,873. HGB tek başına da neredeyse aynı, 0,827. Tahmin gücünün çoğu kurum ve şikâyet türünden geliyor. Sırada kuruma özel modeller, sağkalım analizi, olasılık kalibrasyonu ve maliyete duyarlı eşik var.

**Abdullah:** Kod, notebook'lar ve rapor GitHub depomuzda.

**İkisi:** Dinlediğiniz için teşekkürler.

---

## Toplam süre

Süreler kelime sayısından hesaplandı (dakikada ~130 kelime, slayt geçişi için her slayta birkaç saniye pay).

| # | Slayt | Konuşmacı | Kelime | Süre |
|---|---|---|---|---|
| 1 | Kapak | Hazal | 46 | 0:24 |
| 2 | Araştırma sorusu | Hazal | 76 | 0:38 |
| 3 | Veri ve hazırlık | Abdullah | 93 | 0:46 |
| 4 | Keşifsel analiz: çözüm süresi | Hazal | 53 | 0:27 |
| 5 | Keşifsel analiz: kurum ve şikâyet türü | Hazal | 71 | 0:36 |
| 6 | Yöntem | Abdullah | 73 | 0:37 |
| 7 | Düzenlileştirme: LR ve Random Forest | Abdullah, sonra Hazal | 70 | 0:35 |
| 8 | Düzenlileştirme: HistGradientBoosting | Abdullah | 52 | 0:27 |
| 9 | Sonuçlar: adım adım | Hazal | 49 | 0:26 |
| 10 | Test tablosu | Hazal | 55 | 0:28 |
| 11 | Başarı ölçütü | Hazal | 41 | 0:22 |
| 12 | Öznitelik önemi | Abdullah | 65 | 0:33 |
| 13 | Zamansal kayma | Hazal | 70 | 0:35 |
| 14 | Hata analizi | Hazal | 68 | 0:34 |
| 15 | Sınırlılıklar | Abdullah | 97 | 0:48 |
| 16 | Sonuç | Hazal, kapanış ikisi | 53 | 0:27 |
| | **Toplam** | | **1032** | **8:43** |

Tahmini toplam 8:43; 10 dakika sınırının altında yaklaşık 77 saniye pay kalıyor. Ondalık sayılar sesli okununca kelime sayısından biraz uzun sürer; bu pay onun için. Hazal 1, 2, 4, 5, 9, 10, 11, 13, 14 ve 16 numaralı slaytları; Abdullah 3, 6, 8, 12 ve 15 numaralı slaytları anlatır. 7 ve 16 numaralı slaytlar ortaktır.

---

## Çekim önerisi

- **Kayıt:** Sunumu tam ekran açıp ekran kaydı alın (OBS Studio ya da Windows'ta Win+Alt+R / Xbox Game Bar). 1920×1080, 30 fps yeterli.
- **Ses:** İki kişinin sesi olsun. En kolayı aynı odada tek mikrofonla sırayla konuşmak. Ayrı yerdeyseniz Zoom/Teams toplantısında ekran paylaşıp toplantıyı kaydedin. Kayıttan önce 10 saniyelik deneme yapıp ses seviyesini kontrol edin.
- **Akış:** Metni ikinci ekranda ya da çıktı olarak okuyun. Her slayt geçişinde bir saniye bekleyin; hata olursa o slayttan yeniden başlayıp kurguda birleştirin (Clipchamp, DaVinci Resolve).
- **Süre:** Bitmiş video 10 dakikayı geçmemeli. Kurgudan sonra süreyi kontrol edin; uzarsa önce 7, 12 ve 15 numaralı slaytlarda kısaltın.
- **Dosya adı:** `HazalBaris_23040101040_UrbanMiners_FET445_Presentation.mp4` (H.264, MP4).
- **YouTube:** Görünürlüğü "Liste dışı" (Unlisted) seçerek yükleyin. Bağlantıyı README'deki "Sunum videosu" satırına ekleyin.
- **GitHub:** GitHub tek dosyada 100 MB sınırı koyuyor. Yönerge .mp4'ün depoda olmasını istiyor. Dosya 100 MB'ı aşarsa önce HandBrake ile sıkıştırın (720p, düşük bit hızı); 10 dakikalık bir ekran kaydı genelde bu sınırın altına iner. Yine de aşarsa Git LFS ile ekleyin.

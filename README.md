# Çamaşır Etiketi Yıkama Sembollerini Okuma

**Dijital Görüntü Çözümleme dersi dönem projesi.** Telefonla çekilmiş bir çamaşır etiketi fotoğrafındaki bakım sembollerini **klasik görüntü işleme** yöntemleriyle (derin öğrenme olmadan) bulan, tanıyan ve Türkçe talimata çeviren bir sistem.

> Örnek çıktı (`etiket_02`):
> 1. Yıkanabilir, en fazla 30 °C.
> 2. Ağartıcı (çamaşır suyu) kullanılmaz.
> 3. Kurutma makinesinde düşük ısıda kurutulabilir.
> 4. Düşük ısıda ütülenir (en fazla 110 °C).
> 5. Kuru temizleme yapılmaz.

![Test fotoğrafları](sonuclar/grafikler/06_test.png)

## Problem

Etiketteki semboller herkesin bildiği şeyler değil: üçgen ne demek, ütüdeki iki nokta kaç derece, leğenin altındaki çizgi ne anlama geliyor? Yanlış yıkama giysiyi bozabiliyor. Bu proje fotoğraftan sembolleri okuyup sade bir Türkçe talimat veriyor.

**Neden zor?**
- Etikette semboller dışında çok fazla yazı var
- Kumaş dokusu ve kıvrımlar fotoğrafta gürültü oluşturuyor
- Semboller küçük, eğik ya da soluk basılmış olabiliyor
- İnternette bu iş için klasik yöntemle hazırlanmış örnek çok az

## Tanınan semboller

| Ana şekil | Anlamı | Okunan ayrıntılar |
|---|---|---|
| Leğen | Yıkama | çarpı (yıkanmaz), sıcaklık rakamı 30/40/60, alt çizgi (hassas / çok hassas) |
| Üçgen | Ağartma | çarpı (ağartıcı kullanılmaz) |
| Kare içinde daire | Kurutma makinesi | çarpı, nokta sayısı (ısı) |
| Ütü | Ütüleme | çarpı, nokta sayısı (110 / 150 / 200 °C) |
| Daire | Profesyonel temizleme | çarpı (kuru temizleme yapılmaz), içindeki P harfi çarpı sanılmaz |
| Leğen içinde el | Sadece elde yıkama | (07'de eklendi) |
| Kare içinde yatay çizgi | Sererek kurutma | (07'de eklendi) |
| Kare içinde dikey çizgi | Asarak kurutma | (07'de eklendi) |

## Yöntem

```
Fotoğraf
  → 01 Ön işleme     : 1500 px'e küçült → gri → Gaussian 5x5 → adaptif eşik (blok 51, C 20)
  → 02 Sembol ayırma : açma (leke silme) → genişletme → bağlı parçalar → boyut/oran/tek-parça/doluluk kuralları
                       → yan yana aynı boydaki kutuları satır yap → en yüksek puanlı satırı seç
  → 03 Ana şekil     : 48x48'e normalleştir → kendi fotoğraflarımızdan kesilmiş 28 şablonla
                       matchTemplate (TM_CCOEFF_NORMED) → en yakın komşu; benzerlik < 0,25 ise "bilinmiyor"
  → 04 Ayrıntılar    : çarpı (merkezden 4 çapraz kol), nokta (içteki küçük dolu parçalar),
                       alt çizgi (alttaki yassı çizgi), sıcaklık (30/40/60 rakam şablonları)
                       → if kurallarıyla Türkçe talimat
  → 05 Değerlendirme : doğru cevap tablosuyla 3 ölçüt, karışıklık tablosu, hata galerisi
  → 06 Geliştirme    : yeni fotoğraflarla hata inceleme, 5 değişiklik, ayrı test setinde ölçüm
  → 07 Gölgeli etiket: oranlı eşik (%12), elde yıkama, sererek ve asarak kurutma sembolleri
```

Her eşik bir **deneyle** seçildi (deneyler ilgili notebook'larda):

| Ayar | Seçilen | Deney |
|---|---|---|
| Adaptif eşik blok boyutu | 51 | 01 Deney 1 |
| Adaptif eşik C | 20 | 01 Deney 2 |
| Gaussian bulanıklaştırma | 5x5 | 01 Deney 3 |
| CLAHE (kontrast artırma) | kullanılmadı | 01 Deney 4: kumaş dokusunu artırdı |
| Genişletme boyutu | 3-5-7-9-11 hepsi denenir | 02 Deney 1: tek boyut 24/30, hepsi 28/30 |
| Tek parça eşiği | 0,35 | 02 Deney 2 |
| Üst üste binme kuralı | var | 02 Deney 3: olmadan QR kod sembol sanıldı |
| Şekil yöntemi | matchTemplate | 03: matchTemplate 22/28, matchShapes (Hu) 11/28 |
| Şablon boyutu / bulanıklık | 48x48, yok | 03 Deney 1 |
| Bilinmiyor eşiği | 0,25 | 03 Deney 2 |
| Çarpı yöntemi / eşiği | 4 kol, 0,75 | 04: HoughLinesP 20/28, 4 kol 22/28 |

06'da yeni fotoğraflarla değiştirilenler (50 sembollük geliştirme setinde):

| Değişiklik | Eski → yeni | Etkisi |
|---|---|---|
| Kutunun en/boy sınırı, üst üste binme payı | 2,2 → 3,0 ve 0,05 → 0,25 | bulunan sembol 37 → 43 |
| Şablonu kaydırarak eşleme + ek şablonlar | yok → 4 piksel, 28 → 43 şablon | doğru şekil 32 → 37 |
| Çarpı puanı | en zayıf kol → 4 kolun ortalaması | doğru çarpı 36 → 40 |
| Bilinmiyor eşiği | 0,25 → 0,35 | tehlikeli hata 2 → 0 |

![Ön işleme adımları](sonuclar/grafikler/01_adimlar.png)
![Sembol ayırma](sonuclar/grafikler/02_tum_sonuclar.png)

## Sonuçlar

**Test seti (4 fotoğraf, 20 sembol):** Kura ile ayrıldı, ayarlar seçilirken hiç kullanılmadı.

| Ölçüt | Eski sistem (01-05) | Yeni sistem (06) |
|---|---|---|
| Sembol bulma | 19 / 20 | 19 / 20 |
| Doğru ana şekil | 11 / 20 | 13 / 20 |
| Tam anlam doğruluğu | 11 / 20 (%55) | **13 / 20 (%65)** |
| Tehlikeli hata | 0 | 0 |

Test seti küçük olduğu için bu oranlar kesin değildir. En zayıf sonuç siyah zeminli dokuma etiketteydi (1/5).

Bu fotoğrafa bakarak yapılan düzeltmelerden sonra (06, 5. bölüm) aynı 4 fotoğrafta 18 / 20 doğru okunuyor. Ama bu rakam **tarafsız değil**, çünkü düzeltme bu fotoğraflara bakılarak yapıldı; tarafsız sonuç %65'tir. Bu son düzeltmede kesit 48x48'e gerilip 7x7 Gaussian ile yumuşatılıyor, bilinmiyor eşiği 0,50, en küçük en/boy oranı 0,6 ve koyu zemin otomatik algılanıyor. 

**Gölgeli etiket (07):** Sabit eşik (C = 20) gölgedeki sembolleri siliyordu ve sistem marka yazısını okuyordu. Şimdi bir piksel çevresinden **%12 daha koyuysa** çizgi sayılıyor. `etiket_12` 0/6'dan 5/6'ya, 50 sembollük geliştirme setinde bulunan sembol 41'den 45'e, tam doğru 29'dan 32'ye çıktı; tehlikeli hata 0. Elde yıkama, sererek kurutma ve asarak kurutma sembolleri eklendi. Dairenin içindeki P harfi ve leğenin içindeki rakam artık çarpı sanılmıyor. Dokuma etiketlerin kopuk çizgileri birleştiriliyor; 2'den az sembol tanınırsa yazı sembol diye gösterilmiyor, "bulunamadı" deniyor (6 zor fotoğrafta tam doğru 11/30'dan 15/30'a). Bu sonuçlar da tarafsız değildir. Uygulama 07'deki son ayarları kullanıyor.

![Aşamalar](sonuclar/grafikler/06_asamalar.png)

**05'teki ilk değerlendirme (eski sistem):** 6 geliştirme fotoğrafı, 30 sembol. Her fotoğraf **kendi şablonları dışarıda bırakılarak** okundu (bir fotoğrafı dışarıda bırakma).

| Ölçüt | Sonuç |
|---|---|
| Sembol bulma | **28 / 30** (%93), yanlış kutu: 0 |
| Ana şekil doğruluğu (bulunanlar içinde) | **21 / 28** (%75) |
| Tam anlam doğruluğu (talimat tamamen doğru) | **17 / 30** (%57) |
| Sadece sıcaklık okunamadı, gerisi doğru | 2 |
| Tehlikeli hata (yasak olana "yapılabilir") | 2 |

Net fotoğraflarda (`etiket_02-05`) 20 sembolün 15'i tamamen doğru. Hataların çoğu kıvrık (`etiket_01`) ve soluk baskılı (`etiket_06`) fotoğraflardan geliyor.

![Karışıklık tablosu](sonuclar/grafikler/05_karisiklik.png)
![Hata galerisi](sonuclar/grafikler/05_hata_galerisi.png)

## Sınırlamalar

- **Veri az:** 10 geliştirme ve 4 test fotoğrafı var. Geliştirme sonuçları, eşikler o fotoğraflara göre seçildiği için iyimserdir.
- **Siyah zeminli etiketler:** Koyu zemin otomatik algılanıyor, ama sadece bir net siyah etiketle denendi.
- **Fotoğraf kalitesi:** Kıvrık, soluk, bulanık ya da WhatsApp ile sıkıştırılmış fotoğraflarda başarı çok düşüyor (`veri/zor_ornekler/`).
- **Çok satırlı etiketler** (`etiket_07`) okunmuyor: yöntem tek bir sembol satırı arıyor.
- **Kapsam:** 5 ana şekil + elde yıkama, sererek ve asarak kurutma (her biri tek örnekle denendi). Çözücü harfleri (P, F), ıslak temizleme (W) okunmuyor.
- **Sıcaklık rakamı** sadece çok net fotoğraflarda okunuyor. Okunamazsa sistem sıcaklık söylemiyor.
- **Çarpının kaçırılması** en tehlikeli hata türü.
- **Kararlılık:** Aynı fotoğrafın farklı JPEG kalitesiyle kaydedilmesi bile seçilen kutuları değiştirip sonucu etkileyebildi.

## Klasör yapısı

```
camasir-etiketi-okuma/
├── notebooks/
│   ├── 01_on_isleme.ipynb
│   ├── 02_sembol_ayirma.ipynb
│   ├── 03_ana_sekil_tanima.ipynb
│   ├── 04_ayrinti_okuma.ipynb
│   ├── 05_degerlendirme.ipynb
│   ├── 06_yeni_fotograflarla_gelistirme.ipynb
│   ├── 07_golgeli_etiket.ipynb
│   └── yardimci.py           # 01-04'teki fonksiyonların toplu hâli (05, 06 ve 07 bunu kullanır)
├── veri/
│   ├── gelistirme/           # eşikleri seçtiğimiz 7 fotoğraf
│   ├── gelistirme_yeni/      # sonradan eklenen 4 geliştirme fotoğrafı
│   ├── gelistirme_golge/     # 07'de kullanılan gölgeli etiket (etiket_12)
│   ├── test/                 # kura ile ayrılmış 4 test fotoğrafı
│   ├── zor_ornekler/         # düşük kaliteli / siyah zeminli fotoğraflar
│   ├── sablonlar/            # 03'ün ürettiği şekil şablonları
│   ├── sablonlar_ek/         # 06'nın ürettiği ek şablonlar
│   └── etiketler*.csv        # elle hazırlanmış doğru cevaplar
├── sonuclar/
│   ├── 01_on_islenmis/       # siyah-beyaz görüntüler
│   ├── semboller/            # 02'nin kestiği semboller
│   └── grafikler/            # sunum görselleri
├── uygulama/                 # tarayıcıda çalışan sürüm (index.html)
└── requirements.txt
```

## Çalıştırma

```
py -m pip install -r requirements.txt
```

Sonra VS Code'da `notebooks/` klasöründeki notebook'ları **sırayla** (01 → 07) açıp "Run All" ile çalıştırın. 03 şablonları ürettiği için 04 ve 05'ten önce çalışmalı.

Kendi fotoğrafınızı okumak için 05'in 8. bölümündeki `YENI_FOTO` yolunu değiştirin.

**Tarayıcı uygulaması:** `uygulama/index.html` aynı adımların JavaScript karşılığı. Fotoğrafı da OpenCV ile aynı yöntemle (INTER_AREA) kendisi küçültüyor; 21 fotoğrafta Python ile aynı sonucu verdi. Ders için değerlendirilen kod notebook'lardır.

"Fotoğraf çek" butonu:
- **Telefonda:** Telefonun kamerası açılır (claude.ai bağlantısında da).
- **Bilgisayarda:** Uygulamayı kendi bilgisayarında çalıştırınca canlı kamera penceresi açılır. Birden çok kamera varsa listeden seçilebilir. claude.ai bağlantısında tarayıcı güvenliği bilgisayar kamerasını engellediği için orada dosya seçici açılır.

Bilgisayar kamerasıyla kullanmak için proje klasöründe:

```
py -m http.server 8765 --directory uygulama
```

Sonra tarayıcıda `http://localhost:8765` adresini açın ve tarayıcı sorduğunda kameraya izin verin.

## Kaynaklar

- ISO 3758:2023, *Textiles: Care labelling code using symbols*. Sembol anlamları ve ütü sıcaklıkları
- OpenCV belgeleri: `adaptiveThreshold`, `morphologyEx`, `connectedComponentsWithStats`, `matchTemplate`, `matchShapes`, `HoughLinesP`
- R. C. Gonzalez, R. E. Woods, *Digital Image Processing*. Eşikleme, morfoloji, şablon eşleme

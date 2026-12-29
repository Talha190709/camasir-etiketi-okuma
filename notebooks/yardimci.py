# yardimci.py
# Çamaşır etiketi okuma projesinin son hâli: 01-04 numaralı notebook'larda
# adım adım anlatılan fonksiyonların hepsi burada toplanmıştır.
# 05, 06 ve 07 numaralı notebook'lar bu dosyayı "import yardimci" ile kullanır.

import os
import cv2
import numpy as np

# ---------------------------------------------------------------
# AYARLAR (her birinin seçilme nedeni ilgili notebook'taki deneydedir)
# ---------------------------------------------------------------
HEDEF_GENISLIK = 1500          # 01: tüm fotoğraflar bu genişliğe küçültülür
BLOK_BOYUTU = 51               # 01: adaptif eşikleme komşuluk boyutu
C_DEGERI = 20                  # 01: adaptif eşikleme sabiti
GENISLETME_LISTESI = [3, 5, 7, 9, 11]   # 02: denenen genişletme boyutları
EN_KUCUK_KUTU = 40             # 02: bundan küçük kutular sembol olamaz (piksel)
EN_BUYUK_KUTU = 450            # 02: bundan büyük kutular sembol olamaz (piksel)
EN_BUYUK_PARCA_ESIGI = 0.35    # 02: kutunun en az bu kadarını tek parça kaplamalı
DOLULUK_ESIGI = 0.55           # 02: bundan dolu kutular leke/yazı bloğudur
SABLON_BOYUTU = 48             # 03: karşılaştırma için her sembol 48x48 yapılır
BILINMIYOR_ESIGI = 0.25        # 03: benzerlik bunun altındaysa "bilinmiyor"
CARPI_ESIGI = 0.75             # 04: çapraz kolların doluluk oranı eşiği
SICAKLIK_ESIGI = 0.30          # 04: rakam şablonu benzerliği bunun altındaysa okunamadı

# 06'da yeni fotoğraflarla değiştirilen kurallar. Buradaki ilk değerler 02-05'in
# kullandığı eski kurallardır; yeni_kurallara_gec() bunları 06'da seçilenlerle değiştirir.
EN_BUYUK_EN_BOY = 2.2          # kutunun genişlik/yükseklik oranı en fazla bu olabilir
ORTUSME_PAYI = 0.05            # yan yana iki kutu en fazla bu kadar üst üste binebilir (boya oranla)
KAYDIRMA = 0                   # şablon her yöne en fazla bu kadar piksel kaydırılarak denenir
CARPI_ORTALAMA = False         # False: en zayıf kol, True: 4 kolun ortalaması


def yeni_kurallara_gec():
    # 06_yeni_fotograflarla_gelistirme.ipynb'de deneylerle seçilen değerler
    global EN_BUYUK_EN_BOY, ORTUSME_PAYI, KAYDIRMA, CARPI_ORTALAMA, BILINMIYOR_ESIGI
    EN_BUYUK_EN_BOY = 3.0
    ORTUSME_PAYI = 0.25
    KAYDIRMA = 4
    CARPI_ORTALAMA = True
    BILINMIYOR_ESIGI = 0.35


# 06'nın 5. bölümünde siyah/dokuma etiketler için değiştirilen kurallar (ilk değerler: eski)
EN_KUCUK_EN_BOY = 0.5          # kutunun genişlik/yükseklik oranı en az bu olmalı
KAREYE_GER = False             # False: siyah kenar ekleyip kare yap, True: kesiti kareye ger
SABLON_BULANIKLIK = 1          # 48x48 resme uygulanan Gaussian boyutu (1 = yok)
NOKTA_EN_BOY = 0.5             # noktanın genişlik/yükseklik oranı en az bu olmalı
NOKTA_UST_SINIR = 0.0          # noktanın merkezi sembolün bu kadar altında olmalı (boya oranla)


def son_kurallara_gec():
    # Uygulamanın da kullandığı son hâl. Şablonlar bu ayarlarla küçültüldüğü için
    # bu fonksiyon sablonlari_yukle'den ÖNCE çağrılmalıdır.
    global EN_KUCUK_EN_BOY, KAREYE_GER, SABLON_BULANIKLIK, NOKTA_EN_BOY, NOKTA_UST_SINIR, BILINMIYOR_ESIGI
    yeni_kurallara_gec()
    EN_KUCUK_EN_BOY = 0.6
    KAREYE_GER = True
    SABLON_BULANIKLIK = 7
    NOKTA_EN_BOY = 0.4
    NOKTA_UST_SINIR = 0.45
    BILINMIYOR_ESIGI = 0.5


# 07'de gölgeli etiket için değiştirilen kurallar (ilk değerler: eski)
ORANLI_ESIK = False            # False: çevresinden sabit C kadar koyu, True: yüzde olarak koyu
KOYULUK_ORANI = 0.12           # piksel çevresinden en az %12 daha koyu olmalı
EN_AZ_FARK = 8                 # çok karanlık yerde gürültüyü önlemek için en küçük fark
LEGEN_CARPI_ESIGI = 0.75       # leğende çarpı eşiği (içindeki rakam/el çarpı sanılmasın)
LEGEN_KALINLASTIR = True       # False: leğende çarpı ararken çizgiler kalınlaştırılmaz
DAIRE_IC_KONTROL = False       # True: dairenin içindeki P harfi çarpı sanılmasın diye ikinci kontrol
DAIRE_IC_ESIGI = 0.5           # ayrı duran iç parçalar silinince çarpı puanı en az bu olmalı
SERME_KURALI = False           # True: "sererek kurutma" karesi de aranır
PARCA_BIRLESTIRME = 1          # tek parça kontrolünden önce kopuk çizgiler bu kadar kalınlaştırılır (1 = yok)
CARPI_BELIRSIZ = 1.0           # çarpı puanı bununla eşik arasındaysa karar verme, "tanınamadı" de
EN_AZ_TANINAN = 0              # bundan az sembol tanındıysa satır büyük ihtimalle yazıdır, gösterme
UTU_NOKTA_ARALIGI = None       # ütüde nokta merkezinin olabileceği yükseklikler (boya oranla)
SICAKLIK_FARKI = 0             # iki sıcaklığın benzerliği bundan yakınsa düşük olanı söyle


def golge_kurallarina_gec():
    # 07'nin (ve uygulamanın) son hâli. Bu da sablonlari_yukle'den ÖNCE çağrılır.
    global ORANLI_ESIK, LEGEN_CARPI_ESIGI, SERME_KURALI, SICAKLIK_FARKI, BILINMIYOR_ESIGI
    global LEGEN_KALINLASTIR, DAIRE_IC_KONTROL, PARCA_BIRLESTIRME, CARPI_BELIRSIZ, EN_AZ_TANINAN
    global UTU_NOKTA_ARALIGI
    son_kurallara_gec()
    ORANLI_ESIK = True
    LEGEN_CARPI_ESIGI = 0.85
    LEGEN_KALINLASTIR = False
    DAIRE_IC_KONTROL = True
    PARCA_BIRLESTIRME = 7
    CARPI_BELIRSIZ = 0.72
    EN_AZ_TANINAN = 2
    UTU_NOKTA_ARALIGI = (0.53, 0.77)
    SERME_KURALI = True
    SICAKLIK_FARKI = 0.05
    BILINMIYOR_ESIGI = 0.53


SEKIL_ADLARI = {
    "legen": "Yıkama (leğen)",
    "ucgen": "Ağartma (üçgen)",
    "kare_daire": "Kurutma makinesi (kare içinde daire)",
    "utu": "Ütüleme (ütü)",
    "daire": "Profesyonel temizleme (daire)",
    "elde_yikama": "Elde yıkama (leğende el)",
    "serme": "Sererek kurutma (kare içinde yatay çizgi)",
    "asma": "Asarak kurutma (kare içinde dikey çizgi)",
    "bilinmiyor": "Tanınamadı",
}


# ---------------------------------------------------------------
# 01 - ÖN İŞLEME
# ---------------------------------------------------------------
def kucult(resim, hedef_genislik=HEDEF_GENISLIK):
    oran = hedef_genislik / resim.shape[1]
    yeni_yukseklik = int(resim.shape[0] * oran)
    return cv2.resize(resim, (hedef_genislik, yeni_yukseklik), interpolation=cv2.INTER_AREA)


def oranli_esikle(bulanik):
    # Her pikseli çevresinin ortalamasıyla karşılaştırır. Gölgede hem zemin hem çizgi
    # karardığı için aradaki FARK küçülür ama ORAN pek değişmez.
    ortalama = cv2.GaussianBlur(bulanik, (BLOK_BOYUTU, BLOK_BOYUTU), 0, borderType=cv2.BORDER_REPLICATE)
    ortalama = ortalama.astype(np.float32)
    fark = ortalama - bulanik
    gereken_fark = np.maximum(EN_AZ_FARK, KOYULUK_ORANI * ortalama)
    ikili = np.zeros_like(bulanik)
    ikili[fark >= gereken_fark] = 255
    return ikili


def on_isle(resim, koyu_etiket=False):
    kucuk = kucult(resim)
    gri = cv2.cvtColor(kucuk, cv2.COLOR_BGR2GRAY)
    if koyu_etiket:
        gri = cv2.bitwise_not(gri)          # siyah etiketlerde renkleri ters çevir
    bulanik = cv2.GaussianBlur(gri, (5, 5), 0)
    if ORANLI_ESIK:
        return kucuk, oranli_esikle(bulanik)
    ikili = cv2.adaptiveThreshold(bulanik, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                  cv2.THRESH_BINARY_INV, BLOK_BOYUTU, C_DEGERI)
    return kucuk, ikili


# ---------------------------------------------------------------
# 02 - SEMBOL AYIRMA
# ---------------------------------------------------------------
def en_buyuk_parca_orani(ikili, x, y, w, h):
    # Kutunun içindeki en büyük beyaz parçanın kutuyu ne kadar kapladığı.
    # Sembol tek parça çizgidir (oran yüksek), yazı satırı çok parçalıdır (oran düşük).
    kesit = ikili[y:y + h, x:x + w]
    if PARCA_BIRLESTIRME > 1:
        # dokuma etiketlerde çizgiler nokta nokta kopuktur, önce birleştir
        kesit = cv2.dilate(kesit, np.ones((PARCA_BIRLESTIRME, PARCA_BIRLESTIRME), np.uint8))
    sayi, etiketler, istatistik, merkezler = cv2.connectedComponentsWithStats(kesit)
    en_buyuk = 0
    for i in range(1, sayi):
        parca_alani = istatistik[i, 2] * istatistik[i, 3]     # parçanın kutu alanı
        en_buyuk = max(en_buyuk, parca_alani / (w * h))
    return en_buyuk


def aday_kutular(ikili, genisletme):
    # 1) küçük kumaş lekelerini sil  2) çizgileri kalınlaştırıp kopuklukları birleştir
    # 3) bağlı parçaları bul  4) boyut/oran kurallarıyla sembol olmayanları ele
    temiz = cv2.morphologyEx(ikili, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    cekirdek = cv2.getStructuringElement(cv2.MORPH_RECT, (genisletme, genisletme))
    kalin = cv2.dilate(temiz, cekirdek)
    sayi, etiketler, istatistik, merkezler = cv2.connectedComponentsWithStats(kalin)

    kutular = []
    for i in range(1, sayi):
        x = int(istatistik[i, 0])
        y = int(istatistik[i, 1])
        w = int(istatistik[i, 2])
        h = int(istatistik[i, 3])
        if w < EN_KUCUK_KUTU or h < EN_KUCUK_KUTU:
            continue                        # çok küçük: harf veya leke
        if w > EN_BUYUK_KUTU or h > EN_BUYUK_KUTU:
            continue                        # çok büyük: etiketin kenarı vb.
        if w / h < EN_KUCUK_EN_BOY or w / h > EN_BUYUK_EN_BOY:
            continue                        # çok uzun/ince: yazı satırı
        if en_buyuk_parca_orani(ikili, x, y, w, h) < EN_BUYUK_PARCA_ESIGI:
            continue                        # çok parçalı: kelime
        if np.mean(ikili[y:y + h, x:x + w] > 0) > DOLULUK_ESIGI:
            continue                        # içi dolu: leke
        kutular.append((x, y, w, h))
    return kutular


def kok_bul(ebeveyn, i):
    # Birleşim-bul (union-find) yapısında bir elemanın grubunun başını bulur
    while ebeveyn[i] != i:
        i = ebeveyn[i]
    return i


def satirlara_grupla(kutular):
    # Yan yana duran, boyları benzer kutuları aynı satıra koyar.
    # Her kutu, sağındaki en yakın uygun komşusuyla zincirlenir.
    kutular = sorted(kutular)               # x koordinatına göre soldan sağa
    ebeveyn = list(range(len(kutular)))
    for i in range(len(kutular)):
        x, y, w, h = kutular[i]
        en_iyi_komsu = -1
        en_kucuk_bosluk = 100000
        for j in range(i + 1, len(kutular)):
            x2, y2, w2, h2 = kutular[j]
            if h2 / h < 0.65 or h2 / h > 1.5:
                continue                    # boyları çok farklı
            if abs((y + h / 2) - (y2 + h2 / 2)) > 0.5 * max(h, h2):
                continue                    # aynı yükseklikte değil
            bosluk = x2 - (x + w)
            if bosluk < -ORTUSME_PAYI * h or bosluk > 1.2 * max(h, h2):
                continue                    # üst üste biniyor ya da çok uzak
            if bosluk < en_kucuk_bosluk:
                en_kucuk_bosluk = bosluk
                en_iyi_komsu = j
        if en_iyi_komsu >= 0:
            ebeveyn[kok_bul(ebeveyn, en_iyi_komsu)] = kok_bul(ebeveyn, i)

    gruplar = {}
    for i in range(len(kutular)):
        kok = kok_bul(ebeveyn, i)
        if kok not in gruplar:
            gruplar[kok] = []
        gruplar[kok].append(kutular[i])
    return list(gruplar.values())


def satir_puani(satir):
    # İyi bir sembol satırı: en az 3 kutu, kutular büyük ve boyları birbirine yakın,
    # kutular birbirinin üstüne binmiyor.
    if len(satir) < 3:
        return 0
    satir = sorted(satir)
    for i in range(len(satir) - 1):
        if satir[i + 1][0] < satir[i][0] + satir[i][2] - max(0.1, ORTUSME_PAYI) * satir[i][3]:
            return 0
    boylar = []
    for kutu in satir:
        boylar.append(kutu[3])
    boylar = np.array(boylar, dtype=float)
    duzgunluk = max(0.0, 1 - boylar.std() / boylar.mean())
    return min(len(satir), 6) * np.median(boylar) * duzgunluk


def sembolleri_bul(ikili):
    # Farklı genişletme boyutlarını dener, en yüksek puanlı satırı döndürür.
    en_iyi_puan = 0
    en_iyi_satir = []
    en_iyi_genisletme = None
    for genisletme in GENISLETME_LISTESI:
        kutular = aday_kutular(ikili, genisletme)
        for satir in satirlara_grupla(kutular):
            puan = satir_puani(satir)
            if puan > en_iyi_puan:
                en_iyi_puan = puan
                en_iyi_satir = sorted(satir)
                en_iyi_genisletme = genisletme
    return en_iyi_satir, en_iyi_genisletme


# ---------------------------------------------------------------
# 03 - ANA ŞEKİL TANIMA
# ---------------------------------------------------------------
def kareye_tamamla(kesit):
    # Dikdörtgen kesiti, oranı bozulmasın diye siyah kenar ekleyerek kare yapar
    h, w = kesit.shape
    kenar = max(h, w)
    kare = np.zeros((kenar, kenar), np.uint8)
    ust = (kenar - h) // 2
    sol = (kenar - w) // 2
    kare[ust:ust + h, sol:sol + w] = kesit
    return kare


def normallestir(kesit):
    # Kare yap ve 48x48'e küçült (03 Deney 1: bulanıklaştırma işe yaramadı)
    if KAREYE_GER:
        kare = kesit                         # resize kesiti doğrudan 48x48'e gerer
    else:
        kare = kareye_tamamla(kesit)
    kucuk = cv2.resize(kare, (SABLON_BOYUTU, SABLON_BOYUTU), interpolation=cv2.INTER_AREA)
    if SABLON_BULANIKLIK > 1:
        kucuk = cv2.GaussianBlur(kucuk, (SABLON_BULANIKLIK, SABLON_BULANIKLIK), 0)
    return kucuk.astype(np.float32)


def sablonlari_yukle(klasor):
    # Dosya adı biçimi: <sekil>__<kaynak_foto>__<sira>.png  ör: utu__etiket_02__4.png
    sablonlar = []
    for dosya in sorted(os.listdir(klasor)):
        if not dosya.endswith(".png"):
            continue
        parcalar = dosya[:-4].split("__")
        sekil = parcalar[0]
        kaynak = parcalar[1]
        resim = cv2.imread(os.path.join(klasor, dosya), cv2.IMREAD_GRAYSCALE)
        sablonlar.append((sekil, kaynak, normallestir(resim)))
    return sablonlar


def elde_yikama_sablonu():
    # Leğen içinde el sembolünü çizer (fotoğraftan kesilmedi, 04'teki rakamlar gibi çizim)
    resim = np.zeros((100, 140), np.uint8)
    legen = np.array([(4, 12), (22, 95), (118, 95), (136, 12)])
    sol_bilek = np.array([(18, 30), (40, 34), (56, 4)])
    sag_bilek = np.array([(84, 4), (94, 34), (122, 30)])
    bas_parmak = np.array([(40, 34), (52, 50), (52, 75)])
    serce_parmak = np.array([(94, 34), (90, 75)])
    cv2.polylines(resim, [legen], False, 255, 8)
    cv2.polylines(resim, [sol_bilek], False, 255, 7)
    cv2.polylines(resim, [sag_bilek], False, 255, 7)
    cv2.polylines(resim, [bas_parmak], False, 255, 6)
    cv2.polylines(resim, [serce_parmak], False, 255, 6)
    cv2.line(resim, (64, 45), (64, 80), 255, 6)
    cv2.line(resim, (76, 45), (76, 80), 255, 6)
    return ("elde_yikama", "cizim", normallestir(resim))


def cizgili_kare_mi(kesit, en_fazla_bosluk):
    # Dört kenarı olan kare + ortada yatay çizgi + çizginin üstü ve altı boş mu?
    temiz = cv2.morphologyEx(kesit, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    k = cv2.resize(temiz, (48, 48), interpolation=cv2.INTER_AREA) > 60
    sol = k[6:42, :9].any(axis=1).mean()         # satırların kaçında sol kenar çizgisi var
    sag = k[6:42, 39:].any(axis=1).mean()
    ust = k[:9, 6:42].any(axis=0).mean()
    alt = k[39:, 6:42].any(axis=0).mean()
    orta = k[18:30, 15:33].any(axis=0).mean()    # ortadaki yatay çizgi
    bosluk = max(k[10:17, 12:36].mean(), k[31:38, 12:36].mean())   # çizginin üstü ve altı
    return min(sol, sag, ust, alt) >= 0.85 and orta >= 0.8 and bosluk <= en_fazla_bosluk


def serme_mi(kesit):
    # "Sererek kurutma": kare içinde yatay çizgi
    return cizgili_kare_mi(kesit, 0.15)


def asma_mi(kesit):
    # "Asarak kurutma": kare içinde dikey çizgi. Kesiti yan çevirince dikey çizgi
    # yatay olur, aynı kontrol kullanılır.
    yan = cv2.transpose(kesit)
    return cizgili_kare_mi(yan, 0.05)


def benzerlik(a, b):
    # İki aynı boyutlu resim için normalize korelasyon: 1 = aynı, 0 = ilgisiz
    sonuc = cv2.matchTemplate(a, b, cv2.TM_CCOEFF_NORMED)
    return float(sonuc[0, 0])


def kaydirarak_benzerlik(a, b, kaydirma):
    # a'nın çevresine siyah kenar ekler; matchTemplate b'yi a'nın üzerinde her yöne
    # "kaydirma" piksel gezdirir. En iyi oturduğu yerdeki benzerliği alırız.
    genis = cv2.copyMakeBorder(a, kaydirma, kaydirma, kaydirma, kaydirma, cv2.BORDER_CONSTANT)
    sonuc = cv2.matchTemplate(genis, b, cv2.TM_CCOEFF_NORMED)
    return float(sonuc.max())


def sekil_tani(kesit, sablonlar, haric_kaynak=None, kaydirma=0):
    # En benzer şablonun şeklini döndürür (en yakın komşu).
    # haric_kaynak: değerlendirmede, sembolün geldiği fotoğrafın şablonlarını
    # kullanmamak için (kendi kendine benzetmeyi önler).
    hazir = normallestir(kesit)
    en_iyi_sekil = "bilinmiyor"
    en_iyi_skor = -1.0
    for sekil, kaynak, sablon in sablonlar:
        if kaynak == haric_kaynak:
            continue
        skor = kaydirarak_benzerlik(hazir, sablon, kaydirma)
        if skor > en_iyi_skor:
            en_iyi_skor = skor
            en_iyi_sekil = sekil
    if en_iyi_skor < BILINMIYOR_ESIGI:
        en_iyi_sekil = "bilinmiyor"
    return en_iyi_sekil, en_iyi_skor


# ---------------------------------------------------------------
# 04 - AYRINTI OKUMA
# ---------------------------------------------------------------
def kol_dolulugu(ikili, cx, cy, aci_derece):
    # Merkezden verilen açıyla kenara doğru giden ışın üzerindeki
    # 20 noktanın kaçının beyaz (çizgi) olduğunu oran olarak verir.
    h, w = ikili.shape
    aci = np.radians(aci_derece)
    yon_x = np.cos(aci)
    yon_y = -np.sin(aci)
    uzunluk = min((w / 2) / max(abs(yon_x), 1e-6), (h / 2) / max(abs(yon_y), 1e-6))
    beyaz = 0
    toplam = 0
    for oran in np.linspace(0.15, 0.85, 20):
        x = int(cx + yon_x * oran * uzunluk)
        y = int(cy + yon_y * oran * uzunluk)
        if 0 <= x < w and 0 <= y < h:
            toplam = toplam + 1
            if ikili[y, x] > 0:
                beyaz = beyaz + 1
    if toplam == 0:
        return 0
    return beyaz / toplam


def carpi_puani(kesit, kalinlastir=True):
    # Çarpı = merkezden 4 çapraz yöne (sağ üst, sol üst, sol alt, sağ alt) giden çizgi.
    # Her yön için 25-65 derece arasında en dolu ışını bul; 4 yönün EN ZAYIFI puandır.
    # Böylece sadece 4 kolun hepsi varsa puan yüksek çıkar.
    # (06: tek bir kopuk kol çarpıyı kaçırtıyordu, yeni kuralda 4 kolun ORTALAMASI alınır)
    if kalinlastir:
        kalin = cv2.dilate(kesit, np.ones((3, 3), np.uint8))
    else:
        kalin = kesit
    h, w = kalin.shape
    en_iyi = 0
    for kayma_x in [-0.08, 0, 0.08]:            # merkez tam ortada olmayabilir
        for kayma_y in [-0.08, 0, 0.08]:
            cx = w * (0.5 + kayma_x)
            cy = h * (0.5 + kayma_y)
            kollar = []
            for ceyrek in range(4):
                en_dolu = 0
                for aci in range(25, 66, 5):
                    en_dolu = max(en_dolu, kol_dolulugu(kalin, cx, cy, aci + 90 * ceyrek))
                kollar.append(en_dolu)
            if CARPI_ORTALAMA:
                puan = sum(kollar) / 4
            else:
                puan = min(kollar)
            en_iyi = max(en_iyi, puan)
    return en_iyi


def ayri_parcalari_sil(kesit):
    # Dış çizgiye DEĞMEYEN iç parçaları siler. Çarpının kolları daireye değer ve kalır;
    # dairenin ortasında ayrı duran P harfi silinir.
    h, w = kesit.shape
    sayi, etiketler, istatistik, merkezler = cv2.connectedComponentsWithStats(kesit)
    temiz = kesit.copy()
    for i in range(1, sayi):
        x, y, pw, ph, alan = istatistik[i]
        if x <= 1 or y <= 1 or x + pw >= w - 1 or y + ph >= h - 1:
            continue                         # kenara değiyor: dış çizgi
        if pw > 0.6 * w or ph > 0.6 * h:
            continue                         # büyük parça: dış çizgi ya da çarpı
        temiz[etiketler == i] = 0
    return temiz


def ic_parcalar(kesit):
    # Kesitin içindeki, kenara değmeyen küçük parçaları (nokta, rakam) bulur
    kesit = cv2.morphologyEx(kesit, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))   # kumaş lekelerini sil
    h, w = kesit.shape
    sayi, etiketler, istatistik, merkezler = cv2.connectedComponentsWithStats(kesit)
    en_buyuk = 0                             # en büyük parça = sembolün dış çizgisi
    for i in range(1, sayi):
        if en_buyuk == 0 or istatistik[i, 4] > istatistik[en_buyuk, 4]:
            en_buyuk = i
    parcalar = []
    for i in range(1, sayi):
        x, y, pw, ph, alan = istatistik[i]
        if i == en_buyuk:
            continue                         # sembolün kendisi
        if x <= 1 or y <= 1 or x + pw >= w - 1 or y + ph >= h - 1:
            continue                         # kenara değiyor: komşu yazı/leke
        if max(pw, ph) > 0.6 * min(h, w):
            continue                         # çok büyük: çizginin kopmuş bir parçası
        if alan < 8:
            continue                         # tek tük piksel: gürültü
        parcalar.append((int(x), int(y), int(pw), int(ph), int(alan)))
    return parcalar


def nokta_say(kesit, aralik=None):
    # Nokta: küçük (sembol boyunun %6-%28'i), yaklaşık kare, içi dolu parça
    h, w = kesit.shape
    nokta = 0
    for x, y, pw, ph, alan in ic_parcalar(kesit):
        boyut = max(pw, ph)
        if boyut < 0.06 * h or boyut > 0.28 * h:
            continue
        if pw / ph < NOKTA_EN_BOY or pw / ph > 2.0:
            continue
        if y + ph / 2 < NOKTA_UST_SINIR * h:
            continue                         # üstte: çizgiden kopmuş parça
        if aralik is not None and not (aralik[0] <= (y + ph / 2) / h <= aralik[1]):
            continue                         # ütüde bu yükseklikte nokta olmaz: kopuk çizgi
        if alan / (pw * ph) < 0.45:
            continue                         # içi boş: halka ya da rakam parçası
        nokta = nokta + 1
    return nokta


def rakam_sablonu(yazi):
    # "30", "40" gibi sıcaklık yazılarının şablonunu bilgisayarın yazı tipiyle çizer
    resim = np.zeros((60, 100), np.uint8)
    cv2.putText(resim, yazi, (8, 48), cv2.FONT_HERSHEY_SIMPLEX, 1.6, 255, 5)
    return resim


def sicaklik_oku(kesit):
    # Leğenin içindeki rakam parçalarını birleştirip 30/40/60 şablonlarıyla karşılaştırır
    h, w = kesit.shape
    rakam_kutulari = []
    for x, y, pw, ph, alan in ic_parcalar(kesit):
        if 0.15 * h <= ph <= 0.5 * h and pw <= 0.4 * w and 0.15 * w < x + pw / 2 < 0.85 * w:
            rakam_kutulari.append((x, y, pw, ph))
    if len(rakam_kutulari) < 1:
        return None, 0.0                    # rakam yok
    x1 = min(k[0] for k in rakam_kutulari)
    y1 = min(k[1] for k in rakam_kutulari)
    x2 = max(k[0] + k[2] for k in rakam_kutulari)
    y2 = max(k[1] + k[3] for k in rakam_kutulari)
    yazi_kesiti = cv2.resize(kesit[y1:y2, x1:x2], (84, 40), interpolation=cv2.INTER_AREA)
    yazi_kesiti = cv2.GaussianBlur(yazi_kesiti, (5, 5), 0).astype(np.float32)

    en_iyi_yazi = None
    en_iyi_skor = -1.0
    for yazi in ["30", "40", "60"]:
        sablon = rakam_sablonu(yazi)
        ys, xs = np.where(sablon > 0)
        sablon = sablon[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        sablon = cv2.resize(sablon, (84, 40), interpolation=cv2.INTER_AREA)
        sablon = cv2.GaussianBlur(sablon, (5, 5), 0).astype(np.float32)
        skor = benzerlik(yazi_kesiti, sablon)
        # 30'dan 60'a doğru deniyoruz. Yüksek sıcaklık ancak AÇIK FARKLA kazanabilir:
        # kararsız kalınca düşük sıcaklık söylemek giysi için daha güvenli.
        if skor > en_iyi_skor + SICAKLIK_FARKI:
            en_iyi_skor = skor
            en_iyi_yazi = yazi
    return en_iyi_yazi, en_iyi_skor


def alt_cizgi_say(ikili, kutu):
    # Sembolün hemen altındaki yatay çizgileri sayar (hassas program işareti)
    x, y, w, h = kutu
    bas = y + int(0.6 * h)
    son = min(ikili.shape[0], y + int(1.45 * h))
    bolge = ikili[bas:son, x:x + w]
    # kesik kesik basılmış çizgileri birleştirmek için yatay kapama
    bolge = cv2.morphologyEx(bolge, cv2.MORPH_CLOSE, np.ones((1, 15), np.uint8))
    sayi, etiketler, istatistik, merkezler = cv2.connectedComponentsWithStats(bolge)
    cizgi = 0
    for i in range(1, sayi):
        pw = istatistik[i, 2]
        ph = istatistik[i, 3]
        alt_kenar = istatistik[i, 1] + ph
        if pw > 0.5 * w and ph < 0.2 * h and alt_kenar < bolge.shape[0] - 1:   # bölgenin altından taşan = alttaki yazı
            cizgi = cizgi + 1
    return cizgi


def anlam_uret(sekil, carpi, nokta, alt_cizgi, sicaklik):
    # Basit if kuralları ile Türkçe talimat
    if sekil == "bilinmiyor":
        return "Bu sembol tanınamadı."
    if sekil == "elde_yikama":
        if carpi:
            return "Yıkanmaz."
        return "Sadece elde yıkanır."
    if sekil == "asma":
        return "Asarak kurutulur."
    if sekil == "serme":
        return "Sererek kurutulur (düz bir yere yatırarak)."
    if sekil == "legen":
        if carpi:
            return "Yıkanmaz."
        metin = "Yıkanabilir"
        if sicaklik is not None:
            metin = metin + ", en fazla " + sicaklik + " °C"
        if alt_cizgi == 1:
            metin = metin + ", hassas programda"
        if alt_cizgi >= 2:
            metin = metin + ", çok hassas (yünlü) programda"
        return metin + "."
    if sekil == "ucgen":
        if carpi:
            return "Ağartıcı (çamaşır suyu) kullanılmaz."
        return "Ağartıcı kullanılabilir."
    if sekil == "kare_daire":
        if carpi:
            return "Kurutma makinesine atılmaz."
        if nokta == 1:
            return "Kurutma makinesinde düşük ısıda kurutulabilir."
        if nokta >= 2:
            return "Kurutma makinesinde normal ısıda kurutulabilir."
        return "Kurutma makinesinde kurutulabilir."
    if sekil == "utu":
        if carpi:
            return "Ütülenmez."
        if nokta == 1:
            return "Düşük ısıda ütülenir (en fazla 110 °C)."
        if nokta == 2:
            return "Orta ısıda ütülenir (en fazla 150 °C)."
        if nokta >= 3:
            return "Yüksek ısıda ütülenir (en fazla 200 °C)."
        return "Ütülenebilir."
    if sekil == "daire":
        if carpi:
            return "Kuru temizleme yapılmaz."
        return "Profesyonel (kuru/ıslak) temizleme yapılabilir."
    return "Bu sembol tanınamadı."


def sembolu_oku(ikili, kutu, sablonlar, haric_kaynak=None):
    # Tek bir sembolün tüm bilgilerini çıkarır
    x, y, w, h = kutu
    kesit = ikili[y:y + h, x:x + w]
    sekil, skor = sekil_tani(kesit, sablonlar, haric_kaynak, KAYDIRMA)
    puan = carpi_puani(kesit)
    if sekil == "legen" or sekil == "elde_yikama":
        puan = carpi_puani(kesit, LEGEN_KALINLASTIR)
        carpi = puan > LEGEN_CARPI_ESIGI
    else:
        carpi = puan > CARPI_ESIGI
        if not carpi and puan > CARPI_BELIRSIZ:
            sekil = "bilinmiyor"            # çarpı var mı yok mu belli değil: tahmin etme
    if DAIRE_IC_KONTROL and sekil == "daire" and carpi:
        ic_puan = carpi_puani(ayri_parcalari_sil(kesit))
        if ic_puan < DAIRE_IC_ESIGI:
            puan = ic_puan                  # çarpı değil, içeride ayrı duran harf (P)
            carpi = False
    if SERME_KURALI and sekil == "bilinmiyor" and serme_mi(kesit):
        sekil = "serme"
        carpi = False
    if SERME_KURALI and not carpi and sekil in ["bilinmiyor", "kare_daire"] and asma_mi(kesit):
        sekil = "asma"                      # dairede bakılmaz: P harfi dikey çizgiye benziyor
    nokta = 0
    sicaklik = None
    alt_cizgi = 0
    if not carpi and sekil == "utu":        # nokta sadece ütü ve kurutmada anlamlı
        nokta = nokta_say(kesit, UTU_NOKTA_ARALIGI)
    if not carpi and sekil == "kare_daire":
        nokta = nokta_say(kesit)
    if sekil == "legen" and not carpi:
        sicaklik, sicaklik_skor = sicaklik_oku(kesit)
        if sicaklik_skor < SICAKLIK_ESIGI:
            sicaklik = None                 # rakam okunamadı
        alt_cizgi = alt_cizgi_say(ikili, kutu)
    return {
        "kutu": kutu, "sekil": sekil, "benzerlik": skor,
        "carpi": carpi, "carpi_puani": puan, "nokta": nokta,
        "sicaklik": sicaklik, "alt_cizgi": alt_cizgi,
        "anlam": anlam_uret(sekil, carpi, nokta, alt_cizgi, sicaklik),
    }


def satir_benzerligi(ikili, satir, sablonlar, haric_kaynak=None):
    # Satırdaki kutuların şablonlara ortalama benzerliği (sembole ne kadar benziyor?)
    toplam = 0.0
    for x, y, w, h in satir:
        sekil, skor = sekil_tani(ikili[y:y + h, x:x + w], sablonlar, haric_kaynak)
        toplam = toplam + skor
    return toplam / len(satir)


def sembol_satirini_sec(ikili, sablonlar, haric_kaynak=None):
    # 02'deki geometrik puanı, satırın şablonlara benzerliğiyle çarpar.
    # Böylece büyük harfli yazı satırları (aynı boyda, yan yana) sembol satırı sanılmaz.
    en_iyi_puan = 0
    en_iyi_satir = []
    for genisletme in GENISLETME_LISTESI:
        kutular = aday_kutular(ikili, genisletme)
        for satir in satirlara_grupla(kutular):
            puan = satir_puani(satir)
            if puan <= 0:
                continue
            puan = puan * max(0.0, satir_benzerligi(ikili, satir, sablonlar, haric_kaynak))
            if puan > en_iyi_puan:
                en_iyi_puan = puan
                en_iyi_satir = sorted(satir)
    return en_iyi_satir


def etiketi_oku(resim, sablonlar, koyu_etiket=False, haric_kaynak=None):
    # Bütün adımları sırayla çalıştırır: ön işleme -> sembol bulma -> okuma
    kucuk, ikili = on_isle(resim, koyu_etiket)
    satir = sembol_satirini_sec(ikili, sablonlar, haric_kaynak)
    sonuclar = []
    for kutu in satir:
        sonuclar.append(sembolu_oku(ikili, kutu, sablonlar, haric_kaynak))
    return kucuk, ikili, sonuclar


def taninan_sayisi(sonuclar):
    sayi = 0
    for sonuc in sonuclar:
        if sonuc["sekil"] != "bilinmiyor":
            sayi = sayi + 1
    return sayi


def etiketi_oku_otomatik(resim, sablonlar, haric_kaynak=None):
    # Etiketin zemini açık mı koyu mu bilmiyorsak: önce normal oku. 4'ten az sembol
    # tanındıysa ters çevirip tekrar oku, daha çok sembol tanınan sonucu kullan.
    sonuc = etiketi_oku(resim, sablonlar, False, haric_kaynak)
    if taninan_sayisi(sonuc[2]) < 4:
        ters = etiketi_oku(resim, sablonlar, True, haric_kaynak)
        if taninan_sayisi(ters[2]) > taninan_sayisi(sonuc[2]):
            sonuc = ters
    if taninan_sayisi(sonuc[2]) < EN_AZ_TANINAN:
        return sonuc[0], sonuc[1], []       # sembol satırı bulunamadı (harfleri gösterme)
    return sonuc


# ---------------------------------------------------------------
# 05 - DEĞERLENDİRME YARDIMCILARI
# ---------------------------------------------------------------
def etiketleri_oku(csv_yolu):
    # etiketler.csv dosyasını okur: { "etiket_02": [ {sira, sekil, ...}, ... ], ... }
    import csv
    dogrular = {}
    with open(csv_yolu, encoding="utf-8") as dosya:
        for satir in csv.DictReader(dosya):
            if satir["dosya"] not in dogrular:
                dogrular[satir["dosya"]] = []
            dogrular[satir["dosya"]].append(satir)
    return dogrular


def eslesen_dogru(kutu, dogru_listesi):
    # Bulunan kutunun içine merkezi düşen gerçek sembolü döndürür (yoksa None)
    x, y, w, h = kutu
    for dogru in dogru_listesi:
        mx = int(dogru["merkez_x"])
        my = int(dogru["merkez_y"])
        if x <= mx <= x + w and y <= my <= y + h:
            return dogru
    return None

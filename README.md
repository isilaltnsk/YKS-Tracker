# 📈 YKS Net Takip

Öğrencilerin TYT ve AYT denemelerini ders ders girip gelişimlerini grafiklerle izlediği Streamlit uygulaması.

## Neler var?

**Öğrenci**
- Kendi kullanıcı adı ve şifresiyle kayıt olur, giriş yapar (alanını seçer: SAY / EA / SÖZ / DİL).
- **Deneme ekler:** sınav türü (TYT/AYT), tarih, yayın, deneme adı; her ders için doğru ve yanlış sayısı. Boş ve net (D − Y/4) anında hesaplanır, soru sayısını aşan giriş kaydedilmez.
  - TYT: Türkçe 40 · Tarih 5 · Coğrafya 5 · Felsefe 5 · Din 5 · Matematik 40 · Fizik 7 · Kimya 7 · Biyoloji 6
  - AYT: Matematik 40 · Fizik 14 · Kimya 13 · Biyoloji 13 · Edebiyat 24 · Tarih-1 10 · Coğrafya-1 6 · Tarih-2 11 · Coğrafya-2 11 · Felsefe Grubu 12 · Din 6 · Yabancı Dil 80
  - AYT'de öğrencinin alanındaki dersler gelir; istersen diğerleri de açılır. 0/0 bırakılan AYT dersi "çözülmedi" sayılır.
- **Gelişimim paneli** (TYT ve AYT ayrı):
  - Son net, ortalama, en iyi net, aylık trend
  - Otomatik yorumlar: yükseliş/düşüş, hedefe kalan net, en güçlü/zayıf ders, en hızlı gelişen ders, isabet oranı düşük ders, yayın farkları
  - Zaman serisi: toplam net + 3 deneme ortalaması + trend çizgisi + hedef çizgisi
  - Test bazında (Türkçe / Sosyal / Matematik / Fen…) net grafiği
  - Ders ders: her denemede doğru-yanlış-boş ve net
  - Yayın analizi: yayın başına ortalama, en düşük ve en yüksek net, zaman içinde yayınlar, seçilen yayında ders bazında genel ortalamaya göre fark
  - Güçlü/zayıf: ders başarı yüzdesi, son deneme ile ortalamayı karşılaştıran radar grafiği, D/Y/B dağılımı
  - Isı haritası: her deneme × her ders
  - Tarih aralığı ve yayın filtresi
- **Denemelerim:** liste, detay, düzenleme, silme, CSV indirme.
- **Hesabım:** ad, alan, hedef TYT/AYT net, şifre değiştirme.

**Öğretmen** (`TEACHER_USERNAME` / `TEACHER_PASSWORD` ile giriş)
- Sınıf özeti: her öğrencinin deneme sayısı, son/ortalama TYT-AYT neti, trendi, son deneme tarihi; tüm sınıfın netlerini CSV olarak indirme.
- Herhangi bir öğrencinin panelini ve denemelerini açma.
- Şifresini unutan öğrenciye yeni şifre verme, hesap silme.

## Yayına alma (terminal gerekmez)

### 1. Dosyaları GitHub'a yükle
Zip'i aç. GitHub'da repo → **Add file → Upload files** → açtığın klasörün **içindekilerin hepsini** (`app.py`, `requirements.txt`, `yks` klasörü, `.streamlit` klasörü, `tests` klasörü) sürükleyip bırak → **Commit changes**.

> ⚠️ Klasörleri sürükle-bırak ile yükle. "choose your files" penceresiyle seçince klasörler gitmeyebilir; önceki sürümde de bu yüzden kod eksik kalmıştı. Yükledikten sonra repoda `yks/` klasörünün içinde 6 dosya göründüğünü kontrol et.
> Mac'te `.streamlit` klasörü gizli olabilir (Finder'da **Cmd+Shift+.** ile görünür). Bu klasör sadece renk temasını içerir, yüklenmese de uygulama çalışır.

### 2. Ücretsiz veritabanı aç (Neon)
Streamlit Cloud dosyaları kalıcı saklamaz. Netlerin silinmemesi için:
1. https://neon.tech → GitHub ile giriş → **New project** (bölge: Frankfurt).
2. **Connect** penceresindeki `postgresql://...` ile başlayan bağlantı adresini kopyala.

### 3. Streamlit Cloud'da yayınla
1. https://share.streamlit.io → GitHub ile giriş → **Create app** → **Deploy a public app from GitHub**.
2. Repository: `isilaltnsk/YKS-Tracker`, Branch: `main`, Main file path: `app.py`.
3. App URL kısmına kısa bir ad yaz (ör. `yks-net-takip`).
4. **Advanced settings** → Python 3.12 → **Secrets** kutusuna şunu yapıştırıp kendi değerlerinle doldur:
   ```toml
   DATABASE_URL = "postgresql://...neon.tech/neondb?sslmode=require"
   TEACHER_USERNAME = "ogretmen"
   TEACHER_PASSWORD = "guclu-bir-sifre"
   KAYIT_KODU = "YKS2027"   # isteğe bağlı; silersen herkes kodsuz kayıt olur
   ```
5. **Deploy**. Birkaç dakika sonra `https://yks-net-takip.streamlit.app` gibi bir link oluşur.

### 4. Öğrencilere gönder
Linki ve kayıt kodunu gönder. Her öğrenci kendisi kayıt olur. Sen de aynı linkten öğretmen kullanıcı adı ve şifrenle girersin.

## Bilmen gerekenler
- Ücretsiz Streamlit uygulamaları uzun süre kullanılmazsa uyku moduna geçer. İlk açan "Yes, get this app back up" butonuna basar, 30 saniye içinde açılır. Veriler Neon'da durduğu için kaybolmaz.
- Sayfa yenilenince tekrar giriş yapmak gerekir.
- Öğrenciler yalnızca kendi denemelerini görür, düzenleyebilir ve silebilir.

## Yerelde denemek
```bash
pip install -r requirements.txt
streamlit run app.py          # DATABASE_URL yoksa yks.db (SQLite) dosyası kullanılır
python tests/test_logic.py    # hesaplama testleri
```

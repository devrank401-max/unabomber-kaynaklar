# Unabomber bölümü — Commons görsel indirme

`commons-tum-dosyalar.csv` içindeki "kullanılabilir" 142 dosyayı Wikimedia Commons'tan tam çözünürlükte indirir.

    python commons_indir.py .

- Çıktı: `kaynaklar/` klasörü (görseller + `kaynaklar.csv`).
- Wikimedia 429 verirse betik Retry-After kadar (≈10 dk) bekler; kesilirse yeniden çalıştırınca kaldığı yerden devam eder.

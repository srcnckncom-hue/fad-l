# Fadıl 🐱

Masaüstünde gezen pixel art Fadıl. Görev çubuğunun üstünde yürür, oturur, kuyruğunu sallar, esner, gerinir ve uyur.

![Fadıl'ın animasyonları](docs/sprites.png)

## İndir ve çalıştır (Windows 10/11)

1. Repodaki **Actions** sekmesine gir ve en son başarılı "Windows exe derle" çalışmasını aç.
2. Sayfanın altındaki **Artifacts** bölümünden `Fadil` dosyasını indir ve zip'i aç.
3. `Fadil.exe`'ye çift tıkla.

Windows SmartScreen "Windows bilgisayarınızı korudu" uyarısı verirse **Ek bilgi → Yine de çalıştır** de. İmzasız her exe için bu uyarı çıkar.

Sürüm yayınlamak için `v1.0` gibi bir etiket at; exe **Releases** sayfasına da otomatik eklenir:

```
git tag v1.0 && git push origin v1.0
```

## Kullanım

| Ne yaparsan | Fadıl ne yapar |
|---|---|
| Üstüne tıkla | Kalpler çıkar; uyuyorsa uyanır, yürüyorsa oturur |
| Tutup sürükle | Ayaklarını sallar, bırakınca aşağı düşer |
| Sağ tık | Menü: sev, uyut, uyandır, gerin, boyut (2x–6x), Windows ile başlat, çıkış |

## Geliştirme

```
pip install pillow
python tools/make_sprites.py   # assets/ içindeki kareleri yeniden üretir
python fadil.py                # uygulamayı çalıştırır (sadece standart kütüphane)
```

Kareler `tools/make_sprites.py` içinde karakter haritası olarak çizilir. Her harf bir renk (`K` kontur, `M` ana kahve, `D` tekir çizgisi, `T` bal rengi…). Yeni bir animasyon eklemek için oraya kare ekleyip `fadil.py` içindeki `ANIMS` tablosuna yazman yeterli.

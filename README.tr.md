# desktop-snow

[English](README.md)

X11 üzerinde GNOME masaüstü için etkileşimli kar. Kar pencerelerin arkasından yağar,
pencerelerin üst kenarında ve ekranın altında birikir; pencere taşınınca, küçültülünce ya
da kapanınca aşağı dökülür. Kartopu yuvarlayıp kardan adam yapabilir, karı küreyen küçük
aracı izleyebilirsiniz. Katman odak almaz; tıklamalar doğrudan uygulamalarınıza geçer.

![demo](docs/demo.gif)

## Özellikler

- Kar her pencerenin görünen üst kenarında (istemci taraflı çerçeveler dahil) ve dock'un
  üstünde, ekranın altında birikir.
- Kar pencerelerin içinden geçmez; başka pencerelerin arkasında kalan yığınlar çizilmez.
- Pencere taşınınca, küçültülünce ya da kapanınca üstündeki kar dökülür.
- Fare imleci biriken karı iter.
- Karın üstünde sol tuşa basılı tutup sürükleyince kartopu oluşur (en çok ~60 px yarıçap).
  Hızlı bırakınca fırlar, yavaş bırakınca düşer.
- Üç top üst üste gelince kardan adam olur (gözler, havuç burun, düğmeler, dal kollar,
  atkı). Çift tıklama topu ya da kardan adamı dağıtır. Kardan adamlar oturumlar arasında saklanır.
- Kar küreme aracı birkaç dakikada bir gelir, karı iter, kenardan döker ve alttaki
  yüzeylere zıplar. Bir yığın çok yükselince de gelir. Sürüklenebilir, tıklayınca yön
  değiştirir. İsterseniz kardan adamları yıkar.
- Kar yavaşça erir; tam ekran pencerede ve ekran kilitliyken yağış durur.
- Tepsiden Duraklat/Devam et: her şey gizlenir ve donar (işlemci kullanmaz), devam edince
  kaldığı gibi geri gelir.
- Tepsi menüsü, açılışta başlatma, tek örnek, düşük işlemci kullanımı.

## Gereksinimler

- Ubuntu 22.04 ya da 24.04 (veya GNOME kullanan başka bir Debian tabanlı dağıtım).
- **X11 oturumu.** Wayland'de çalışmaz. Giriş ekranında dişli simgesine tıklayıp
  **"Ubuntu on Xorg"** seçin. `echo $XDG_SESSION_TYPE` komutu `x11` yazmalı.
- Compositing yapan bir pencere yöneticisi (GNOME Shell yapar).
- GNOME'da tepsi simgesi için AppIndicator eklentisi (`gnome-shell-extension-appindicator`,
  Ubuntu'da varsayılan olarak açık).

## Kurulum (.deb)

[Son sürüm sayfasından](https://github.com/MehmetOKUYAR/desktop-snow/releases/latest) `desktop-snow_1.0.1_all.deb` dosyasını indirin, sonra:

```bash
sha256sum -c SHA256SUMS            # isteğe bağlı: indirmeyi doğrula
sudo apt install ./desktop-snow_1.0.1_all.deb
desktop-snow &
```

Ya da uygulama menüsünden **Masaüstü Karı**'nı açın. İlk çalıştırmada kendini
`~/.config/autostart` altına ekler ve oturum açılışında başlar; tepsi menüsünden kapatılabilir.

## Kaynaktan çalıştırma

```bash
sudo apt install python3-gi python3-gi-cairo python3-cairo python3-numpy \
    gir1.2-gtk-3.0 gir1.2-wnck-3.0 gir1.2-ayatanaappindicator3-0.1 x11-utils
git clone https://github.com/MehmetOKUYAR/desktop-snow.git
cd desktop-snow
./desktop-snow
```

Paketi kendiniz üretmek için `./packaging/build-deb.sh` (root gerekmez; çıktı `dist/` altına düşer).

## Kullanım

| Komut | Ne yapar |
|---|---|
| `desktop-snow` | başlatır (çalışıyorsa yenisini açmaz, duraklatılmışsa sürdürür) |
| `desktop-snow --intensity 0.5` | daha seyrek kar (0.2 ile 2 arası) |
| `desktop-snow --fps 24` | daha düşük kare hızı, daha az işlemci |
| `desktop-snow --max-window-pile 30 --max-ground-pile 70` | yığın yüksekliği sınırları (px) |
| `desktop-snow --plow` | kar küreme aracını şimdi gönderir |
| `desktop-snow --pause` | duraklatır: her şeyi gizler ve durdurur |
| `desktop-snow --resume` | kaldığı yerden sürdürür |
| `desktop-snow --toggle` | duraklatır ya da sürdürür |
| `desktop-snow --quit` | kapatır |
| `desktop-snow --version` | sürümü yazar |

Tek örnek çalışır; ikinci çağrı komutunu çalışan örneğe iletir.

**Tepsi menüsü:** Duraklat/Devam et (her şeyi gizler ve dondurur; yeniden açılışta da
korunur), Kar yağışı (yalnız yeni karı durdurur; yığınlar, kardan adamlar ve araç kalır), Yoğunluk (Az/Orta/Çok), Araç aralığı (1/2/5 dk, Kapalı),
Çok kar birikince gelsin, Küreyici kardan adamları yıksın, Kar küreme aracını şimdi
gönder, Karı temizle, Kardan adamları temizle, Açılışta başlat, Çıkış. Menü sistem diline
göre Türkçe ya da İngilizce görünür.

## Ayarlar ve dosyalar

| Yol | İçerik |
|---|---|
| `~/.config/desktop-snow/settings.json` | tepsi menüsü seçimleri |
| `~/.config/desktop-snow/state.json` | kaydedilen kardan adamlar ve toplar |
| `~/.config/autostart/desktop-snow.desktop` | açılışta başlatma |

## Kaldırma

```bash
desktop-snow --quit
sudo apt remove desktop-snow
rm -r ~/.config/desktop-snow ~/.config/autostart/desktop-snow.desktop   # isteğe bağlı: ayarlarınız
```

## Performans

Varsayılan ayarlarla (30 fps) 1080p ekranda bir işlemci çekirdeğinin yaklaşık %5–8'i ve
60–70 MB bellek. `--fps 24` ya da daha düşük yoğunlukla daha da azalır. Ekranın yalnız
değişen kısımları yeniden çizilir.

## SSS

**Hiçbir şey görünmüyor.** X11 oturumunda olduğunuzu kontrol edin (`echo $XDG_SESSION_TYPE`).
Wayland'de program bir mesajla kapanır.

**Kar durdu.** Tam ekran bir pencere (video, oyun) ya da kilit ekranı yağışı durdurur.
Tepsi menüsündeki *Duraklat/Devam et* ve *Kar yağışı* seçeneklerine de bakın.

**Tepsi simgesi yok.** AppIndicator eklentisini açın ya da uygulamayı yukarıdaki komutlarla yönetin.

**Karın üstüne tıklayabilir miyim?** Evet. Tıklamalar yalnız biriken karın, topların,
kardan adamların ve aracın üstünde yakalanır; başka her yerde alttaki pencereye geçer.

**Birden fazla monitörde çalışır mı?** Bütün X ekranını kaplar; çoğunlukla tek monitörde denendi.

## Lisans

MIT, bkz. [LICENSE](LICENSE).

Demo arka planı: Ubuntu varsayılan duvar kâğıdı (`warty-final-ubuntu.png`) © Canonical Ltd,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). `docs/` altındaki demo GIF ve
ekran görüntüsü de aynı lisansla paylaşılır.

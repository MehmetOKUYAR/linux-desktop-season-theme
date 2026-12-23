# Ubuntu Kar Teması — Linux için Masaüstü Karı, Noel Işıkları ve Noel Baba

Linux masaüstünüze kar yağdıran ve karı pencerelerinizin üstünde biriktiren etkileşimli bir Ubuntu kar teması (Ubuntu snow theme).

Ubuntu / GNOME için bir masaüstü kar efekti: kar pencerelerin arkasından yağar ve üst
kenarlarında birikir; kartopu yuvarlayıp kardan adam yapabilir, küçük bir kar küreme aracının
yığınları temizlemesini izleyebilirsiniz. Noel Baba'nın kızağı hediye bırakır, ekranın üst
kenarında Noel ışıkları parlar. Yılın geri kalanı için sonbahar yaprakları ve ilkbahar kiraz
çiçekleri de var. X11 üzerinde compositing yapan GNOME masaüstü için xsnow'a modern bir
alternatif.

Deponun adı `linux-desktop-season-theme`; uygulamanın, komutun ve Debian paketinin adı
`desktop-snow`.

[![Son sürüm](https://img.shields.io/github/v/release/MehmetOKUYAR/linux-desktop-season-theme)](https://github.com/MehmetOKUYAR/linux-desktop-season-theme/releases/latest)
[![Lisans: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Platform: Linux | X11](https://img.shields.io/badge/platform-Linux%20%7C%20X11-lightgrey)
![Python 3](https://img.shields.io/badge/python-3-3776AB?logo=python&logoColor=white)

[English](README.md)

![Ubuntu masaüstünde pencerelerin üstünde biriken kar, kardan adam ve kar küreme aracı](docs/demo.gif)

## Özellikler

- Pencere başlıklarında ve ekranın altında biriken, pencere taşınınca dökülen kar
- Fareyle yapılan kartopları ve kardan adamlar
- El sallayan, göz kırpan ve gözleriyle fare imlecini izleyen canlı kardan adamlar
- Yığınları temizleyen küçük bir kar küreme aracı
- Hediye bırakan Noel Baba kızağı ve fazla hediyeleri götüren Noel cücesi
- Ekranın üst kenarında ve pencerelerin üstünde Noel ışıkları
- Rüzgâr: kapalı, hafif ya da güçlü; sola, sağa ya da kendiliğinden dönen
- Sonbahar yaprakları ve ilkbahar kiraz çiçekleri (ya da aya göre *Otomatik*)
- Tıklamalar uygulamalarınıza geçer; düşük işlemci kullanımı; Türkçe ve İngilizce tepsi menüsü

**[.deb dosyasını indirin](https://github.com/MehmetOKUYAR/linux-desktop-season-theme/releases/latest)**, sonra:

```bash
sudo apt install ./desktop-snow_1.4.0_all.deb && desktop-snow &
```

Ubuntu masaüstüne kar yağdırmak istiyorsanız desktop-snow pencerelerinizin üstünde, işinize
karışmadan duran küçük bir masaüstü kar efektidir. Tıklamalar doğrudan uygulamalarınıza
geçer, katman odak almaz. Sade bir kış ya da Linux yılbaşı teması olarak kullanılabilir.

## Özellik ayrıntıları

- **GNOME için kar yağışı:** kar pencerelerin arkasından yağar, her pencerenin görünen üst
  kenarında (istemci taraflı çerçeveler dahil) ve dock'un üstünde, ekranın altında birikir.
- Kar pencerelerin içinden geçmez; başka pencerelerin arkasında kalan yığınlar çizilmez.
- Pencere taşınınca, küçültülünce ya da kapanınca üstündeki kar dökülür.
- Fare imleci biriken karı iter.
- **Kartopu:** karın üstünde sol tuşa basılı tutup sürükleyin (en çok ~60 px yarıçap).
  Hızlı bırakınca fırlar, yavaş bırakınca düşer.
- **Kardan adam:** üç top üst üste gelince gözleri, havuç burnu, düğmeleri, dal kolları ve
  atkısıyla kardan adam olur. Kollarını sallar, ara sıra el sallar, göz kırpar; gözleri ve
  başı fare imlecini izler. Çift tıklama dağıtır. Kardan adamlar oturumlar arasında saklanır.
- **Kar küreme aracı:** birkaç dakikada bir gelir, karı iter, kenardan döker, alttaki
  yüzeylere zıplar. Bir yığın çok yükselince de gelir. Sürüklenebilir, tıklayınca yön
  değiştirir. İsterseniz kardan adamları yıkar.
- **Duraklat / Devam et:** her şey gizlenir ve donar (işlemci kullanmaz), devam edince kaldığı
  gibi geri gelir.
- Kar yavaşça erir; tam ekran pencerede ve ekran kilitliyken yağış durur.
- **Mevsimler:** kış karı, sonbahar yaprak dökümü, ilkbahar kiraz çiçeği ya da aya göre *Otomatik*.
- **Noel Baba kızağı hediye bırakır** (kışın): kutuya tıklayınca konfeti, kar sağanağı,
  kardan adama şapka ya da atkı veya "Mutlu Yıllar!" çıkar. Açılmayan fazla hediyeleri küçük
  bir cüce gelip götürür.
- **Noel ışıkları** (kışın): yumuşakça parlayan ampuller ekranın üst kenarından sarkar ve en
  büyük pencerelerin karı üstünde durur (renkli ya da sıcak beyaz).
- **Rüzgâr:** kapalı, hafif ya da güçlü; sola, sağa ya da esintilerle kendiliğinden döner.
- Tepsi menüsü (Türkçe ya da İngilizce), açılışta başlatma, tek örnek, düşük işlemci kullanımı.

## Ubuntu / Debian'a kurulum (.deb)

**Ubuntu 22.04** (GNOME, Xorg) üzerinde kullanılıyor; paket **Ubuntu 24.04**'te de kurulup
çalışıyor (orada Xorg oturumu seçilmeli). **Debian** (GNOME, Xorg) ve **Linux Mint (X11)**
üzerinde de çalışması beklenir, ama denenmedi.

1. [Son sürüm sayfasından](https://github.com/MehmetOKUYAR/linux-desktop-season-theme/releases/latest)
   `desktop-snow_1.4.0_all.deb` ve `SHA256SUMS` dosyalarını indirin.
2. Kurun ve başlatın:

```bash
sha256sum -c SHA256SUMS            # isteğe bağlı: indirmeyi doğrula
sudo apt install ./desktop-snow_1.4.0_all.deb
desktop-snow &
```

Uygulama menüsünden **Masaüstü Karı**'nı da açabilirsiniz. İlk çalıştırmada kendini
`~/.config/autostart` altına ekler ve oturum açılışında başlar; tepsi menüsünden kapatılabilir.

### Kaynaktan çalıştırma

```bash
sudo apt install python3-gi python3-gi-cairo python3-cairo python3-numpy \
    gir1.2-gtk-3.0 gir1.2-wnck-3.0 gir1.2-ayatanaappindicator3-0.1 x11-utils
git clone https://github.com/MehmetOKUYAR/linux-desktop-season-theme.git
cd linux-desktop-season-theme
./desktop-snow
```

Paketi kendiniz üretmek için `./packaging/build-deb.sh` (root gerekmez; çıktı `dist/` altına düşer).

## Kullanım (kartopu, kardan adam, kar küreme aracı)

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
| `desktop-snow --santa-now` | Noel Baba'yı şimdi gönderir (yalnız kışın) |
| `desktop-snow --season autumn` | mevsimi değiştirir: `winter`, `autumn`, `spring` ya da `auto` |
| `desktop-snow --wind strong` | rüzgâr gücü: `off`, `light` (varsayılan) ya da `strong` |
| `desktop-snow --wind-dir left` | rüzgâr yönü: `left`, `right` ya da `auto` (varsayılan) |
| `desktop-snow --quit` | kapatır |
| `desktop-snow --version` | sürümü yazar |

Tek örnek çalışır; ikinci çağrı komutunu çalışan örneğe iletir.

- **Kartopu yuvarlama:** biriken karın üstüne basılı tutun, sürükleyin, bırakın.
- **Kardan adam:** bir topu başka bir topun üstüne bırakın; üçüncü top kardan adam yapar.
- **Taşıma:** duran topu, kardan adamı ya da aracı tutup başka yere bırakın.
- **Dağıtma:** topa ya da kardan adama çift tıklayın.

![Ubuntu masaüstünde el sallayan ve gözleriyle fare imlecini izleyen kardan adamlar](docs/snowman.gif)

## Mevsimler (kış karı, sonbahar yaprak dökümü, ilkbahar kiraz çiçeği)

Mevsimi tepsi menüsünden (*Mevsim*) ya da `--season` ile seçin; seçim saklanır. Mevsim
değişince mevcut yığınlar solar ve yeni mevsim yağmaya başlar. Varsayılan kış.

| Mevsim | Ne olur |
|---|---|
| **Kış** | kar, kartopu, kardan adam ve kar küreme aracı (yukarıdaki her şey) |
| **Sonbahar** | kırmızı, turuncu, sarı ve kahverengi yapraklar dönerek ve salınarak düşer, pencerelerde birikir; hızlı geçen fare onları savurur; yaprakların üstünde basılı tutup sürükleyince yaprak tepesi oluşur, tepeye tıklayınca dağılır; yeşil bir yaprak üfleyici yığınları temizler |
| **İlkbahar** | sağ üst köşeden sarkan kiraz dalı rüzgârla salınır; pembe petaller yana sürüklenerek süzülür, ince bir örtü bırakıp yavaşça solar; fareyi dalın yanında sallayınca daha çok petal düşer |
| **Otomatik** | Aralık–Şubat kış, Mart–Mayıs ilkbahar, Eylül–Kasım sonbahar; Haziran–Ağustos'ta da ilkbahar |

Kardan adamlar ve yaprak tepeleri ayrı saklanır; mevsim değiştirince kaybolmazlar.

![Ubuntu masaüstünde pencerelerin üstünde biriken sonbahar yaprakları](docs/autumn.gif)
![Ubuntu masaüstünde kiraz dalı ve düşen petaller](docs/spring.gif)

## Noel Baba kızağı ve hediyeler

Kışın (ve *Otomatik*'te kış aylarında) Noel Baba'nın kızağı 3 dakikada bir 20–30 saniyeliğine gelir
(ilki açılıştan yaklaşık bir dakika sonra): pencerelerin üstünden geçer, ekrandan çıkar ve
aynı kenardan, farklı bir yükseklikte yeniden girer. İki geçişten birinde 1–3
hediye bırakır. Kutuya tıklayınca açılır: konfeti, kısa bir kar sağanağı, en yakın kardan adama
şapka ya da yeni atkı (kalıcı) veya "Mutlu Yıllar!". Kızağa tıklarsanız Noel Baba el sallar ve
bir kutu daha bırakır. Ekranda en çok 5 açılmamış kutu kalır: fazlası gelince ya da bir kutu 10 dakika
açılmadan bekleyince küçük bir Noel cücesi gelip en eskisini başının üstünde götürür (cüceye
tıklarsanız kutuyu bırakıp kaçar). Kar küreme aracı kutuları ezmez, iter. Sıklığı ya da
hemen göndermeyi tepsideki *Noel Baba* alt menüsünden seçin.

![Ubuntu masaüstünde geyikli Noel Baba kızağı hediye bırakıyor](docs/santa.gif)

## Noel ışıkları ve rüzgâr

Kışın ekranın üst kenarı boyunca, panelin hemen altında ve pencerelerin arkasında küçük Noel
ışıklarından bir zincir kavis kavis sarkar; görünen en büyük dört pencerenin karı üstünde de
kısa bir zincir durur. Ampuller sert yanıp sönmez, dalga ve sıra desenleriyle yavaşça parlayıp
söner. Tepsideki *Işıklar* alt menüsünden kapatabilir ya da *Renkli* ile *Sıcak beyaz*
arasında seçim yapabilirsiniz. Noel Baba'nın kızağı zincirin altından geçer.

Tepsideki *Rüzgâr* alt menüsü gücü (Kapalı, Hafif, Güçlü) ve yönü (Sol, Sağ, Otomatik)
belirler. *Otomatik*'te rüzgâr yavaşça yön ve güç değiştirir, ara sıra kısa bir esinti gelir.
Kar, yaprak ve petaller rüzgârla sürüklenir; kiraz dalı ve ışıklar salınır. Varsayılan Hafif
ve Otomatik'tir.

![Ubuntu masaüstünde Noel ışıkları ve rüzgârla savrulan kar](docs/lights.gif)

## Tepsi menüsü

Duraklat/Devam et (her şeyi gizler ve dondurur; yeniden açılışta da korunur), Mevsim (Kış,
Sonbahar, İlkbahar, Otomatik), Noel Baba (1/3/5/10 dk ya da Kapalı, Noel Baba'yı şimdi
gönder), Işıklar (Açık, Renkli ya da Sıcak beyaz), Rüzgâr (Kapalı/Hafif/Güçlü,
Sol/Sağ/Otomatik), Kar yağışı (sonbaharda Yaprak dökümü, ilkbaharda Çiçek yağmuru)
(yalnız yeni karı durdurur; yığınlar, kardan adamlar ve araç kalır), Yoğunluk (Az/Orta/Çok),
Araç aralığı (1/2/5 dk, Kapalı), Çok kar birikince gelsin, Küreyici kardan adamları yıksın,
Kar küreme aracını şimdi gönder, Karı temizle, Kardan adamları temizle, Açılışta başlat,
Çıkış. Menü sistem diline göre Türkçe ya da İngilizce görünür.

| Yol | İçerik |
|---|---|
| `~/.config/desktop-snow/settings.json` | tepsi menüsü seçimleri |
| `~/.config/desktop-snow/state.json` | kaydedilen kardan adamlar ve toplar |
| `~/.config/autostart/desktop-snow.desktop` | açılışta başlatma |

## Gereksinimler (X11 / Xorg — Wayland desteklenmez)

- Ubuntu 22.04, Ubuntu 24.04 ya da GNOME kullanan başka bir Debian tabanlı dağıtım.
- **X11 (Xorg) oturumu.** Wayland desteklenmez; Wayland'de bir uygulama diğer pencerelerin
  üstüne tıklama geçiren bir katman koyamaz ve pencerelerin konumunu okuyamaz.
- Compositing yapan bir pencere yöneticisi (GNOME Shell yapar).
- GNOME'da tepsi simgesi için AppIndicator eklentisi (`gnome-shell-extension-appindicator`,
  Ubuntu'da varsayılan olarak açık).

**Xorg'a geçiş:** oturumu kapatın, kullanıcı adınıza tıklayın, sağ alttaki dişli simgesinden
**"Ubuntu on Xorg"** (ya da "GNOME on Xorg") seçip giriş yapın. `echo $XDG_SESSION_TYPE`
komutu `x11` yazmalı.

## Performans (işlemci / bellek)

Varsayılan ayarlarla (30 fps) 1080p ekranda, Noel ışıkları ve Noel Baba ziyaretleri dahil bir
işlemci çekirdeğinin yaklaşık %10'u ve 60–70 MB bellek; duraklatılmışken yaklaşık %0. `--fps 24` ya da daha düşük yoğunlukla daha da
azalır. Ekranın yalnız değişen kısımları yeniden çizilir.

## SSS

**Ubuntu masaüstüne nasıl kar yağdırırım?**
[Son sürüm sayfasından](https://github.com/MehmetOKUYAR/linux-desktop-season-theme/releases/latest) `.deb`
dosyasını kurup `desktop-snow` çalıştırın ya da uygulama menüsünden *Masaüstü Karı*'nı açın.
Xorg oturumu gerekir.

**xsnow alternatifi mi?**
Evet. xsnow gibi masaüstüne kar yağdırır; ayrıca kar her pencerenin görünen üst kenarında ve ekranın altında
birikir, pencereyi taşıyınca dökülür ve compositing yapan GNOME masaüstüyle çalışır.

**Wayland'de çalışır mı?**
Hayır. Wayland'de program bir mesajla kapanır. Giriş ekranında "Ubuntu on Xorg" seçin
(bkz. [Gereksinimler](#gereksinimler-x11--xorg--wayland-desteklenmez)).

**Bilgisayarımı yavaşlatır mı?**
Fark edilir biçimde değil: 1080p ekranda bir çekirdeğin yaklaşık %10'u ve 70 MB civarı bellek;
duraklatılmışken ya da tam ekran pencere varken yaklaşık %0 (bkz. *Performans* bölümü).

**Nasıl kaldırırım?**
`desktop-snow --quit`, ardından `sudo apt remove desktop-snow`. Bkz. [Kaldırma](#kaldırma).

**Kar durdu, neden?**
Tam ekran bir pencere (video, oyun) ya da kilit ekranı yağışı durdurur. Tepsi menüsündeki
*Duraklat/Devam et* ve *Kar yağışı* seçeneklerine de bakın.

**Tepsi simgesi yok.**
AppIndicator eklentisini açın ya da uygulamayı yukarıdaki komutlarla yönetin.

**Kar varken pencerelerime tıklayabilir miyim?**
Evet. Tıklamalar yalnız biriken karın, topların, kardan adamların ve aracın üstünde
yakalanır; başka her yerde alttaki pencereye geçer.

**Birden fazla monitörde çalışır mı?**
Bütün X ekranını kaplar; çoğunlukla tek monitörde denendi.

## Kaldırma

```bash
desktop-snow --quit
sudo apt remove desktop-snow
rm -r ~/.config/desktop-snow ~/.config/autostart/desktop-snow.desktop   # isteğe bağlı: ayarlarınız
```

## Lisans

MIT, bkz. [LICENSE](LICENSE). Değişiklikler [CHANGELOG.md](CHANGELOG.md) dosyasında.

Demo arka planı: Ubuntu varsayılan duvar kâğıdı (`warty-final-ubuntu.png`) © Canonical Ltd,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). `docs/` altındaki demo GIF ve
ekran görüntüsü de aynı lisansla paylaşılır.

Canonical ya da Ubuntu projesiyle bağlantılı değildir.

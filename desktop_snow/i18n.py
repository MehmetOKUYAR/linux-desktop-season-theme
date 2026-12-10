"""Menü metinleri: sistem dili Türkçe ise Türkçe, değilse İngilizce."""
import locale
import os

_TEXTS = {
    "pause": ("Pause", "Duraklat"),
    "resume": ("Resume", "Devam et"),
    "season": ("Season", "Mevsim"),
    "santa": ("Santa", "Noel Baba"),
    "santa_now": ("Send Santa now", "Noel Baba'yı şimdi gönder"),
    "happy": ("Happy New Year!", "Mutlu Yıllar!"),
    "wind": ("Wind", "Rüzgâr"),
    "wind_light": ("Light", "Hafif"),
    "wind_strong": ("Strong", "Güçlü"),
    "left": ("Left", "Sol"),
    "right": ("Right", "Sağ"),
    "lights": ("Lights", "Işıklar"),
    "lights_on": ("On", "Açık"),
    "multi": ("Multicolor", "Renkli"),
    "warm": ("Warm white", "Sıcak beyaz"),
    "winter": ("Winter", "Kış"),
    "autumn": ("Autumn", "Sonbahar"),
    "spring": ("Spring", "İlkbahar"),
    "auto": ("Auto", "Otomatik"),
    "snowfall": ("Snowfall", "Kar yağışı"),
    "snowfall_autumn": ("Falling leaves", "Yaprak dökümü"),
    "snowfall_spring": ("Falling petals", "Çiçek yağmuru"),
    "intensity": ("Intensity", "Yoğunluk"),
    "low": ("Low", "Az"),
    "medium": ("Medium", "Orta"),
    "high": ("High", "Çok"),
    "plow_interval": ("Snowplow interval", "Araç aralığı"),
    "minutes": ("{} min", "{} dk"),
    "off": ("Off", "Kapalı"),
    "plow_on_heavy": ("Come when snow piles up", "Çok kar birikince gelsin"),
    "plow_smash": ("Snowplow knocks down snowmen", "Küreyici kardan adamları yıksın"),
    "send_plow": ("Send the snowplow now", "Kar küreme aracını şimdi gönder"),
    "clear_snow": ("Clear snow", "Karı temizle"),
    "clear_snowmen": ("Clear snowmen", "Kardan adamları temizle"),
    "autostart": ("Start at login", "Açılışta başlat"),
    "quit": ("Quit", "Çıkış"),
    "title": ("Desktop Snow", "Masaüstü Karı"),
}


def _is_turkish():
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        val = os.environ.get(var)
        if val:
            return val.lower().startswith("tr")
    try:
        return (locale.getlocale()[0] or "").lower().startswith("tr")
    except ValueError:
        return False


_TR = _is_turkish()


def _(key):
    en, tr = _TEXTS[key]
    return tr if _TR else en

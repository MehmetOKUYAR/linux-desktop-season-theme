"""Mevsimler: kış (kar), sonbahar (yaprak), ilkbahar (kiraz çiçeği) ve parametreleri."""
import datetime
from dataclasses import dataclass

WINTER, AUTUMN, SPRING, AUTO = "winter", "autumn", "spring", "auto"
CHOICES = (WINTER, AUTUMN, SPRING, AUTO)


@dataclass(frozen=True)
class SeasonParams:
    spawn_mult: float       # yağış hızı çarpanı (kışa göre)
    max_mult: float         # aynı anda en çok parça çarpanı
    window_cap: float       # pencere üstünde en yüksek yığın; None = ayar değeri
    floor_cap: float
    melt_mult: float        # erime/solma hızı çarpanı
    chunk_term: float       # dökülen parçaların en yüksek düşme hızı (px/s)
    chunk_drag: float       # dökülen parçalarda hava sürtünmesi
    half: float             # çizilen parçanın yarı boyu (kirli bölge payı için)


PARAMS = {
    WINTER: SeasonParams(1.0, 1.0, None, None, 1.0, 380.0, 1.2, 0.0),
    AUTUMN: SeasonParams(0.20, 0.32, 22.0, 48.0, 1.0, 150.0, 2.2, 10.0),
    SPRING: SeasonParams(0.55, 0.6, 8.0, 8.0, 5.0, 90.0, 3.0, 5.0),
}


def resolve(choice: str, today=None) -> str:
    """Otomatik seçimi aya göre çözer: Ara–Şub kış, Eyl–Kas sonbahar, kalan aylar ilkbahar."""
    if choice in (WINTER, AUTUMN, SPRING):
        return choice
    month = (today or datetime.date.today()).month
    if month in (12, 1, 2):
        return WINTER
    if month in (9, 10, 11):
        return AUTUMN
    return SPRING           # Mar–May ve yaz ayları (Haz–Ağu) kiraz çiçeği

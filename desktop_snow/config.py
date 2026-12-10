"""Ayarlar: tüm ayarlanabilir sabitler tek yerde."""
from dataclasses import dataclass


@dataclass
class Settings:
    intensity: float = 1.0          # 0.2–2 arası yoğunluk çarpanı
    fps: int = 30                   # çizim kare hızı
    window_poll_hz: float = 6.0     # pencere listesi yoklama sıklığı
    ignore_fullscreen: bool = False # tam ekranda duraklamayı kapat (test)

    # Kar taneleri
    base_spawn_rate: float = 38.0   # saniyede doğan tane (yoğunluk 1'de)
    base_max_flakes: int = 260      # aynı anda en çok tane (yoğunluk 1'de)
    max_particles: int = 700        # dökülen/savrulan kar parçacıkları için ek tavan
    flake_min_r: float = 0.8
    flake_max_r: float = 2.9

    # Birikme
    column_width: int = 3           # yükseklik haritasında kolon genişliği (px)
    window_max_height: float = 30.0 # pencere üstünde en yüksek yığın (px)
    floor_max_height: float = 70.0  # ekran altında en yüksek yığın (px)
    slope_limit: float = 1.0        # komşu kolonlar arasındaki en büyük fark (px)
    melt_rate: float = 0.003        # taban erime hızı (px/s)
    melt_rate_extra: float = 0.06   # tavana yaklaştıkça eklenen erime (px/s)
    deposit_scale: float = 0.8      # tane kütlesini yükseklik alanına çevirme katsayısı
    edge_keep: float = 2.5          # pencere ucunda tutunabilen yükseklik (px)

    # İmleç etkileşimi
    pointer_radius: int = 12
    pointer_min_speed: float = 40.0

    @property
    def spawn_rate(self) -> float:
        return self.base_spawn_rate * self.intensity

    @property
    def max_flakes(self) -> int:
        return int(min(600, max(60, self.base_max_flakes * self.intensity)))

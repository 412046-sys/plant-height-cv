# 第 1 段：人工檢查橢圓 ROI 與影像輸出
%%writefile config.py
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


def is_colab() -> bool:
    try:
        import google.colab  # noqa: F401
        return True
    except ImportError:
        return False


def resolve_image_path(cli_path: str | None, default_path: str) -> Path:
    candidates = []
    if cli_path:
        candidates.append(Path(cli_path))
    candidates.append(Path(default_path))
    # 若在非 Colab 環境且預設為 /content/...，退回目前目錄或同層檔名
    fallback_name = Path(default_path).name
    candidates.append(Path(fallback_name))
    candidates.append(Path("data") / fallback_name)

    for p in candidates:
        if p.exists():
            return p
    return Path(cli_path or default_path)


def maybe_download_colab(paths: list[Path], enabled: bool) -> None:
    if not enabled or not is_colab():
        return
    from google.colab import files  # type: ignore

    for p in paths:
        if p.exists():
            files.download(str(p))


@dataclass(frozen=True)
class Config:
    default_image: str = "/content/2026-06-05-7.00.png"
    output_dir: Path = Path(os.getenv("OUTPUT_DIR", "outputs"))
    ellipse_check_name: str = "check_grid_ellipse.png"
    vis_name: str = "result_vis.png"
    csv_name: str = "results.csv"

    # HSV 綠色遮罩（已收斂範圍，降低暗底與高反光干擾）
    lower_green: tuple[int, int, int] = (25, 35, 35)
    upper_green: tuple[int, int, int] = (85, 255, 255)

    # 水平基準線（以下不納入株高偵測）
    horizon_y: int = 310

    # 各盆橢圓 ROI（依實測影像微調，非統一網格）
    pot_centers: tuple[tuple[int, int], ...] = (
        (100, 240),  # Pot 1
        (250, 200),  # Pot 2
        (390, 210),  # Pot 3
        (490, 210),  # Pot 4
        (610, 230),  # Pot 5
        (730, 220),  # Pot 6
    )
    pot_axes: tuple[tuple[int, int], ...] = (
        (55, 150),  # Pot 1 (rx, ry)
        (70, 150),  # Pot 2 (rx, ry)
        (55, 150),  # Pot 3 (rx, ry)
        (55, 150),  # Pot 4 (rx, ry)
        (75, 150),  # Pot 5 (rx, ry)
        (65, 150),  # Pot 6 (rx, ry)
    )

    # 比例尺換算（參考杯像素高 / 實際高 cm）
    pixel_height_of_cup: float = 140.0
    real_height_of_cup: float = 7.0

    # 最小有效綠色像素數（降低單點噪點干擾；可視需要調成 0）
    min_green_pixels: int = 5

    @property
    def pixels_per_cm(self) -> float:
        return self.pixel_height_of_cup / self.real_height_of_cup

    def validate(self) -> None:
        if len(self.pot_centers) != len(self.pot_axes):
            raise ValueError("pot_centers 與 pot_axes 長度不一致")
        if self.real_height_of_cup <= 0 or self.pixel_height_of_cup <= 0:
            raise ValueError("參考杯高度必須大於 0")

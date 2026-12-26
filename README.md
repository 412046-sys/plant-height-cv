# Plant Height CV
植物株高測量專案，拆分為 `config.py`、`check_ellipse.py` 與 `measure_height.py`。

from __future__ import annotations

import argparse
import csv
import cv2
import numpy as np
import sys
import importlib

import config
importlib.reload(config)
from config import Config, maybe_download_colab, resolve_image_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="依橢圓 ROI 與 HSV 遮罩測量各盆株高")
    parser.add_argument("--image", type=str, default=None, help="輸入影像路徑")
    parser.add_argument("--download", action="store_true", help="在 Colab 下載結果圖與 CSV")

    # 如果是在 IPython / Jupyter 環境下執行，避免解析系統參數
    if "ipykernel" in sys.modules:
        return parser.parse_args(args=[])
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = Config()
    cfg.validate()

    img_path = resolve_image_path(args.image, cfg.default_image)
    img = cv2.imread(str(img_path))
    if img is None:
        raise FileNotFoundError(f"無法讀取影像：{img_path}")

    h, w, _ = img.shape
    pixels_per_cm = cfg.pixels_per_cm

    # HSV 綠色遮罩並裁除水平基準線以下區域
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lower = np.array(cfg.lower_green, dtype=np.uint8)
    upper = np.array(cfg.upper_green, dtype=np.uint8)
    green_mask = cv2.inRange(hsv, lower, upper)
    green_mask[cfg.horizon_y : h, 0:w] = 0

    img_vis = img.copy()
    cv2.line(img_vis, (0, cfg.horizon_y), (w, cfg.horizon_y), (255, 0, 0), 2)

    rows: list[dict[str, object]] = []
    for i, (center, axes) in enumerate(zip(cfg.pot_centers, cfg.pot_axes)):
        pot_mask = np.zeros((h, w), dtype=np.uint8)
        cv2.ellipse(pot_mask, center, axes, 0, 0, 360, 255, -1)

        plant_mask = cv2.bitwise_and(green_mask, pot_mask)
        ys, _ = np.where(plant_mask > 0)

        if len(ys) >= cfg.min_green_pixels:
            top_y = int(ys.min())
            bottom_y = int(ys.max())
            pixel_height = bottom_y - top_y
            height_cm = pixel_height / pixels_per_cm

            cv2.ellipse(img_vis, center, axes, 0, 0, 360, (0, 255, 0), 2)
            cv2.line(img_vis, (center[0], top_y), (center[0], bottom_y), (0, 255, 255), 2)
            cv2.putText(
                img_vis,
                f"Pot {i + 1}: {height_cm:.2f} cm",
                (max(0, center[0] - 60), max(20, top_y - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 0),
                2,
            )
        else:
            top_y, bottom_y, pixel_height, height_cm = None, None, 0, 0.0

        rows.append(
            {
                "pot": i + 1,
                "center_x": center[0],
                "center_y": center[1],
                "axis_x": axes[0],
                "axis_y": axes[1],
                "pixel_count": int(len(ys)),
                "top_y": top_y,
                "bottom_y": bottom_y,
                "pixel_height": pixel_height,
                "height_cm": round(height_cm, 2),
            }
        )

    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    vis_path = cfg.output_dir / cfg.vis_name
    csv_path = cfg.output_dir / cfg.csv_name

    cv2.imwrite(str(vis_path), img_vis)

    fieldnames = [
        "pot",
        "center_x",
        "center_y",
        "axis_x",
        "axis_y",
        "pixel_count",
        "top_y",
        "bottom_y",
        "pixel_height",
        "height_cm",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"已輸出標記圖：{vis_path}")
    print(f"已輸出量測表：{csv_path}")

    maybe_download_colab([vis_path, csv_path], enabled=args.download)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        pass

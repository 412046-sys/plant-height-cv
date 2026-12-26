# 第 2 段：株高測量與 CSV 輸出
from __future__ import annotations

import argparse
import cv2
import sys
import os
import importlib

import config
importlib.reload(config)
from config import Config, maybe_download_colab, resolve_image_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="繪製水平線與各盆橢圓 ROI 供人工檢查")
    parser.add_argument("--image", type=str, default=None, help="輸入影像路徑")
    parser.add_argument("--download", action="store_true", help="在 Colab 下載檢查圖")

    # 如果是在 IPython / Jupyter 環境下執行，避免解析系統參數
    if "ipykernel" in sys.modules:
        return parser.parse_args(args=[])
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = Config()
    cfg.validate()

    img_path = resolve_image_path(args.image, cfg.default_image)
    if not img_path.exists():
        print(f"[錯誤提示] 找不到影像檔案：{img_path}")
        print(f"當前目錄下的檔案有：{os.listdir('.')}")
        raise FileNotFoundError(f"無法讀取影像：{img_path}")

    img = cv2.imread(str(img_path))
    if img is None:
        raise FileNotFoundError(f"無法解析或讀取影像（格式可能有損）：{img_path}")

    h, w, _ = img.shape
    img_check = img.copy()

    # 繪製水平基準線
    cv2.line(img_check, (0, cfg.horizon_y), (w, cfg.horizon_y), (255, 0, 0), 3)

    # 繪製各盆橢圓框、圓心與編號
    for i, (center, axes) in enumerate(zip(cfg.pot_centers, cfg.pot_axes)):
        cv2.ellipse(img_check, center, axes, 0, 0, 360, (0, 255, 0), 2)
        cv2.circle(img_check, center, 3, (0, 0, 255), -1)
        label_pos = (max(0, center[0] - 25), max(20, center[1] - axes[1] - 8))
        cv2.putText(
            img_check,
            f"Pot {i + 1}",
            label_pos,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2,
        )

    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    out_path = cfg.output_dir / cfg.ellipse_check_name
    cv2.imwrite(str(out_path), img_check)
    print(f"已輸出橢圓檢查圖：{out_path}")

    maybe_download_colab([out_path], enabled=args.download)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        pass

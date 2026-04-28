from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT / "assets"
DIST_DIR = ROOT / "dist"
APP_NAME = "PDFDoublePageCropper"


def build_logo() -> tuple[Path, Path]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    size = 1024
    image = Image.new("RGBA", (size, size), (247, 242, 231, 255))
    draw = ImageDraw.Draw(image)

    for y in range(size):
        ratio = y / (size - 1)
        color = (
            int(247 - 36 * ratio),
            int(242 - 24 * ratio),
            int(231 - 6 * ratio),
            255,
        )
        draw.line((0, y, size, y), fill=color)

    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.rounded_rectangle(
        (150, 165, 880, 890),
        radius=130,
        fill=(27, 38, 59, 170),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(26))
    image.alpha_composite(shadow)

    draw.rounded_rectangle(
        (165, 140, 860, 835),
        radius=120,
        fill=(31, 41, 55, 255),
    )
    draw.rounded_rectangle(
        (205, 180, 820, 795),
        radius=95,
        fill=(253, 251, 247, 255),
    )

    left_page = [(252, 238), (486, 208), (486, 754), (252, 718)]
    right_page = [(538, 208), (772, 238), (772, 718), (538, 754)]
    draw.polygon(left_page, fill=(124, 195, 255, 255))
    draw.polygon(right_page, fill=(255, 209, 102, 255))

    draw.line((512, 205, 512, 760), fill=(218, 64, 79, 255), width=30)
    draw.line((508, 205, 508, 760), fill=(255, 247, 243, 160), width=6)

    draw.line((290, 310, 440, 292), fill=(255, 255, 255, 180), width=18)
    draw.line((290, 384, 440, 366), fill=(255, 255, 255, 180), width=18)
    draw.line((582, 292, 732, 310), fill=(87, 66, 0, 120), width=18)
    draw.line((582, 366, 732, 384), fill=(87, 66, 0, 120), width=18)

    crop_color = (31, 41, 55, 255)
    crop_width = 20
    crop_len = 88
    corners = [
        ((120, 120), (120 + crop_len, 120), (120, 120 + crop_len)),
        ((904, 120), (904 - crop_len, 120), (904, 120 + crop_len)),
        ((120, 904), (120 + crop_len, 904), (120, 904 - crop_len)),
        ((904, 904), (904 - crop_len, 904), (904, 904 - crop_len)),
    ]
    for corner, horizontal, vertical in corners:
        draw.line((corner, horizontal), fill=crop_color, width=crop_width)
        draw.line((corner, vertical), fill=crop_color, width=crop_width)

    preview_path = ASSETS_DIR / "logo-preview.png"
    icon_path = ASSETS_DIR / "app.ico"
    image.save(preview_path)
    image.save(icon_path, sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    return preview_path, icon_path


def build_executable(icon_path: Path) -> Path:
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--console",
        "--name",
        APP_NAME,
        "--icon",
        str(icon_path),
        "--collect-all",
        "textual",
        "--collect-all",
        "rich",
        "--collect-all",
        "pygments",
        "--collect-all",
        "markdown_it",
        "--collect-all",
        "mdit_py_plugins",
        "--collect-all",
        "linkify_it",
        "--collect-all",
        "fitz",
        "--collect-all",
        "pymupdf",
        str(ROOT / "main.py"),
    ]
    subprocess.run(command, cwd=ROOT, check=True)
    return DIST_DIR / f"{APP_NAME}.exe"


def main() -> int:
    preview_path, icon_path = build_logo()
    executable_path = build_executable(icon_path)
    print(f"Logo preview: {preview_path}")
    print(f"Windows executable: {executable_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

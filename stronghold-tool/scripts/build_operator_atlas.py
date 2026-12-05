from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from PIL import Image, features


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OPERATORS_CSV = PROJECT_ROOT / "src" / "data" / "operators.csv"
SOURCE_DIR = PROJECT_ROOT / "src" / "assets" / "images" / "source" / "operators"
OUTPUT_DIR = PROJECT_ROOT / "src" / "assets" / "images" / "generated"
ATLAS_PATH = OUTPUT_DIR / "operator-atlas.webp"
MANIFEST_PATH = OUTPUT_DIR / "operator-atlas.json"

TILE_WIDTH = 180
TILE_HEIGHT = 180
EXTRUSION = 2
COLUMNS = 12


def read_operator_names() -> list[str]:
    with OPERATORS_CSV.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        next(reader, None)
        names = [row[0].strip() for row in reader if row and row[0].strip()]

    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise ValueError(f"CSV 中存在重复干员：{', '.join(duplicates)}")
    if not names:
        raise ValueError("CSV 中没有干员数据")
    return names


def source_digest(names: list[str]) -> str:
    digest = hashlib.sha256()
    for name in names:
        digest.update(name.encode("utf-8"))
        digest.update(b"\0")
        digest.update((SOURCE_DIR / f"{name}.png").read_bytes())
    return digest.hexdigest()


def extend_edges(image: Image.Image) -> Image.Image:
    width, height = image.size
    result = Image.new("RGBA", (width + EXTRUSION * 2, height + EXTRUSION * 2))
    result.paste(image, (EXTRUSION, EXTRUSION))

    result.paste(image.crop((0, 0, width, 1)).resize((width, EXTRUSION)), (EXTRUSION, 0))
    result.paste(
        image.crop((0, height - 1, width, height)).resize((width, EXTRUSION)),
        (EXTRUSION, EXTRUSION + height),
    )
    result.paste(image.crop((0, 0, 1, height)).resize((EXTRUSION, height)), (0, EXTRUSION))
    result.paste(
        image.crop((width - 1, 0, width, height)).resize((EXTRUSION, height)),
        (EXTRUSION + width, EXTRUSION),
    )

    corners = (
        ((0, 0, 1, 1), (0, 0)),
        ((width - 1, 0, width, 1), (EXTRUSION + width, 0)),
        ((0, height - 1, 1, height), (0, EXTRUSION + height)),
        ((width - 1, height - 1, width, height), (EXTRUSION + width, EXTRUSION + height)),
    )
    for crop_box, destination in corners:
        result.paste(image.crop(crop_box).resize((EXTRUSION, EXTRUSION)), destination)
    return result


def main() -> None:
    if not features.check("webp"):
        raise RuntimeError("当前 Pillow 未启用 WebP 支持")

    names = read_operator_names()
    missing = [name for name in names if not (SOURCE_DIR / f"{name}.png").is_file()]
    if missing:
        raise FileNotFoundError(f"缺少干员头像：{', '.join(missing)}")

    cell_width = TILE_WIDTH + EXTRUSION * 2
    cell_height = TILE_HEIGHT + EXTRUSION * 2
    rows = (len(names) + COLUMNS - 1) // COLUMNS
    atlas = Image.new("RGBA", (COLUMNS * cell_width, rows * cell_height))
    operators: dict[str, dict[str, int]] = {}

    for index, name in enumerate(names):
        row, column = divmod(index, COLUMNS)
        source_path = SOURCE_DIR / f"{name}.png"
        with Image.open(source_path) as source:
            if source.size != (TILE_WIDTH, TILE_HEIGHT):
                raise ValueError(
                    f"头像尺寸必须为 {TILE_WIDTH}×{TILE_HEIGHT}：{source_path.name} 为 "
                    f"{source.width}×{source.height}"
                )
            image = source.convert("RGBA")

        cell_x = column * cell_width
        cell_y = row * cell_height
        atlas.paste(extend_edges(image), (cell_x, cell_y))
        operators[name] = {
            "row": row,
            "column": column,
            "x": cell_x + EXTRUSION,
            "y": cell_y + EXTRUSION,
        }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    atlas.save(ATLAS_PATH, "WEBP", lossless=True, quality=100, method=6, exact=True)

    manifest = {
        "version": 1,
        "source": {
            "csv": "src/data/operators.csv",
            "directory": "src/assets/images/source/operators",
            "sha256": source_digest(names),
        },
        "atlas": {
            "file": ATLAS_PATH.name,
            "format": "webp",
            "lossless": True,
            "sha256": hashlib.sha256(ATLAS_PATH.read_bytes()).hexdigest(),
            "width": atlas.width,
            "height": atlas.height,
        },
        "tile": {
            "width": TILE_WIDTH,
            "height": TILE_HEIGHT,
            "extrusion": EXTRUSION,
            "columns": COLUMNS,
            "rows": rows,
        },
        "operators": operators,
    }
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    source_names = {path.stem for path in SOURCE_DIR.glob("*.png")}
    unused_count = len(source_names - set(names))
    print(
        f"已生成 {ATLAS_PATH.relative_to(PROJECT_ROOT)}：{len(names)} 张头像，"
        f"{atlas.width}×{atlas.height}，{ATLAS_PATH.stat().st_size / 1024 / 1024:.2f} MiB"
    )
    if unused_count:
        print(f"未收录但保留的源头像：{unused_count} 张")


if __name__ == "__main__":
    main()

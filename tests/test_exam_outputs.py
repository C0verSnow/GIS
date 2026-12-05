"""End-to-end tests for GIS exam outputs generated in CI."""

from pathlib import Path
import zipfile

import geopandas as gpd
import numpy as np
from PIL import Image

from scripts.generate_exam_outputs import CAMPUS_BUILDING_TARGETS, DEFAULT_MAP_DATE, run_all


def test_generate_all_exam_outputs(tmp_path: Path) -> None:
    assert DEFAULT_MAP_DATE == "2026年12月7日"
    results = run_all(tmp_path, student_label="2413100114冯宇浩")

    # 1. Verify all 4 PNG images exist and are non-trivial images
    for key in ("case1", "case2", "case3", "case4"):
        png_path = results[key]
        assert png_path.exists(), f"Missing {png_path}"
        assert png_path.stat().st_size > 10_000, f"Image too small: {png_path}"
        with Image.open(png_path) as img:
            w, h = img.size
            assert w >= 800 and h >= 600, f"Unexpected dimensions {(w, h)} for {png_path}"

    # 2. Verify Case 3 building shapefile has all 12 Name values including A13
    bldg = gpd.read_file(results["case3_shp"])
    assert len(bldg) == 12
    assert "Name" in bldg.columns
    expected_names = {name for name, _, _ in CAMPUS_BUILDING_TARGETS}
    assert set(bldg["Name"]) == expected_names
    assert any("A13" in n for n in bldg["Name"])

    # 3. Verify Case 4 colorbar and cartographic elements stay strictly inside the neatline frame
    with Image.open(results["case4"]) as img:
        arr = np.asarray(img.convert("RGB"))
    h, w, _ = arr.shape
    dark = arr.max(axis=2) < 100
    border_rows = np.where(dark.mean(axis=1) > 0.75)[0]
    border_cols = np.where(dark.mean(axis=0) > 0.75)[0]
    assert len(border_rows) >= 2 and len(border_cols) >= 2
    top_b, bottom_b = int(border_rows[0]), int(border_rows[-1])
    left_b, right_b = int(border_cols[0]), int(border_cols[-1])
    assert bottom_b - top_b > h * 0.75
    assert right_b - left_b > w * 0.75
    if bottom_b + 4 < h:
        assert np.all(arr[bottom_b + 4 :, :, :] >= 245), "Cartographic element overflowed below neatline"
    if top_b - 4 > 0:
        assert np.all(arr[: top_b - 4, :, :] >= 245), "Cartographic element overflowed above neatline"
    if left_b - 4 > 0:
        assert np.all(arr[:, : left_b - 4, :] >= 245), "Cartographic element overflowed left of neatline"
    if right_b + 4 < w:
        assert np.all(arr[:, right_b + 4 :, :] >= 245), "Cartographic element overflowed right of neatline"

    # 4. Verify Word docx contains 4 embedded PNGs and student header
    docx_path = results["docx"]
    assert docx_path.exists()
    assert docx_path.name == "2413100114冯宇浩-考试卷.docx"
    with zipfile.ZipFile(docx_path) as zf:
        media = [n for n in zf.namelist() if n.startswith("word/media/")]
        assert len(media) == 4, f"Expected 4 embedded images, got {media}"
        doc_xml = zf.read("word/document.xml").decode("utf-8")
        assert "2413100114冯宇浩-考试卷" in doc_xml

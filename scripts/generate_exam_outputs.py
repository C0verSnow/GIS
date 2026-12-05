"""Automated GIS exam mapping and Word report generator.

Replaces ArcMap desktop workflows using open-source Python GIS libraries:
- GeoPandas (https://github.com/geopandas/geopandas)
- PySAL mapclassify (https://github.com/pysal/mapclassify)
- Shapely (https://github.com/shapely/shapely)
- Rasterio (https://github.com/rasterio/rasterio)
- Matplotlib (https://github.com/matplotlib/matplotlib)
- python-docx (https://github.com/python-openxml/python-docx)
"""

from __future__ import annotations

import argparse
from pathlib import Path

import geopandas as gpd
import mapclassify
import matplotlib as mpl
import matplotlib.font_manager as fm
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from docx import Document
from docx.shared import Inches
from matplotlib.colors import BoundaryNorm, ListedColormap
from PIL import Image
from pyproj import Geod
from rasterio.mask import mask
from scipy.optimize import linear_sum_assignment
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union


REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = REPO_ROOT / "1" / "24水生态"
DEFAULT_MAP_DATE = "2026年12月7日"

# Expected building centroids (x, y) in 校园平面图节选.jpg pixel coordinates (637 x 550, y negative downward)
CAMPUS_BUILDING_TARGETS: list[tuple[str, float, float]] = [
    ("D5综合实训大楼", 128.0, -58.0),
    ("D4学生活动中心", 98.0, -105.0),
    ("A10土木建环楼", 268.0, -86.0),
    ("A13水利机械楼", 460.0, -58.0),
    ("A9市政楼", 268.0, -196.0),
    ("A6~A8行政楼", 268.0, -268.0),
    ("A5自动化楼", 268.0, -345.0),
    ("A4电力楼", 268.0, -430.0),
    ("B4综合楼", 72.0, -430.0),
    ("A15教学楼", 510.0, -186.0),
    ("A1教学楼", 510.0, -342.0),
    ("A11教学楼", 510.0, -470.0),
]


def configure_cjk_fonts() -> str:
    """Configure Matplotlib to use an installed CJK serif/songti-like font if available."""
    preferred = [
        "Noto Serif CJK SC",
        "Noto Serif CJK JP",
        "AR PL UMing CN",
        "SimSun",
        "Songti SC",
        "Noto Sans CJK SC",
        "WenQuanYi Zen Hei",
        "DejaVu Sans",
    ]
    available = {f.name for f in fm.fontManager.ttflist}
    chosen = next((name for name in preferred if name in available), "DejaVu Sans")
    mpl.rcParams["font.sans-serif"] = [chosen, "DejaVu Sans"]
    mpl.rcParams["font.serif"] = [chosen, "DejaVu Serif"]
    mpl.rcParams["axes.unicode_minus"] = False
    return chosen


def _largest_representative_point(geom):
    """Return a representative point inside the largest polygon part of a geometry."""
    if geom.geom_type == "MultiPolygon":
        largest = max(geom.geoms, key=lambda g: g.area)
        return largest.representative_point()
    return geom.representative_point()


def generate_case1_gdp_map(output_dir: Path) -> Path:
    """Case 1: 5-class Natural Breaks GDP choropleth with haloed NAME + gdp labels."""
    shp_path = DATA_ROOT / "案例1" / "省级行政区划范围（面）.shp"
    gdf = gpd.read_file(shp_path, encoding="gbk")
    gdf["gdp_num"] = gdf["gdp"].astype(float)

    # Dissolve multi-part province rows by NAME so labels are placed once per province
    dissolved = gdf.dissolve(by="NAME", as_index=False, aggfunc={"gdp_num": "first"})
    classifier = mapclassify.NaturalBreaks(dissolved["gdp_num"].values, k=5)
    dissolved["class_id"] = classifier.yb

    colors = ["#ffffb2", "#fecc5c", "#fd8d3c", "#f03b20", "#bd0026"]
    cmap = ListedColormap(colors)
    bins = [dissolved["gdp_num"].min()] + list(classifier.bins)
    norm = BoundaryNorm(bins, cmap.N)

    # Map class_id back to original geometries for crisp rendering
    gdf["class_id"] = gdf["NAME"].map(dissolved.set_index("NAME")["class_id"])

    fig, ax = plt.subplots(figsize=(14, 10), dpi=200)
    gdf.plot(
        column="class_id",
        cmap=cmap,
        linewidth=0.6,
        edgecolor="#444444",
        ax=ax,
        categorical=True,
    )

    halo = [pe.withStroke(linewidth=2.5, foreground="white")]
    for _, row in dissolved.iterrows():
        pt = _largest_representative_point(row.geometry)
        gdp_val = row["gdp_num"]
        gdp_str = f"{gdp_val:g}"
        label = f"{row['NAME']}\n{gdp_str}"
        ax.text(
            pt.x,
            pt.y,
            label,
            fontsize=10,
            color="#000000",
            ha="center",
            va="center",
            path_effects=halo,
        )

    legend_handles = []
    for i in range(5):
        low = bins[i]
        high = bins[i + 1]
        legend_handles.append(
            mpatches.Patch(facecolor=colors[i], edgecolor="#444444", label=f"{low:.1f} - {high:.1f}")
        )
    ax.legend(
        handles=legend_handles,
        title="GDP 分级 (自然间断点)",
        loc="lower left",
        frameon=True,
        facecolor="white",
        edgecolor="#666666",
        fontsize=9,
        title_fontsize=10,
    )
    ax.set_title("中国省级行政区 GDP 自然间断点分级图", fontsize=15, pad=12)
    ax.set_axis_off()
    fig.tight_layout()

    out_path = output_dir / "1.省份 GDP 分级.png"
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_path


def generate_case2_rivers_map(output_dir: Path) -> Path:
    """Case 2: Select Guangdong province and highlight level-5 rivers with Shape_Leng > 1."""
    prov_path = DATA_ROOT / "案例2" / "省级行政区划范围（面）.shp"
    river_path = DATA_ROOT / "案例2" / "五级河流.shp"

    provinces = gpd.read_file(prov_path, encoding="gbk")
    rivers = gpd.read_file(river_path, encoding="gbk")

    gd = provinces[provinces["NAME"] == "广东省"].copy()
    if gd.empty:
        raise ValueError("广东省 not found in 省级行政区划范围（面）.shp")

    gd_union = unary_union(gd.geometry)
    rivers_num = rivers.copy()
    rivers_num["Shape_Leng"] = rivers_num["Shape_Leng"].astype(float)

    # Select rivers intersecting Guangdong with Shape_Leng > 1
    in_gd_mask = rivers_num.geometry.intersects(gd_union)
    selected_rivers = rivers_num[in_gd_mask & (rivers_num["Shape_Leng"] > 1.0)]
    other_rivers = rivers_num[~(in_gd_mask & (rivers_num["Shape_Leng"] > 1.0))]

    fig, ax = plt.subplots(figsize=(14, 9), dpi=200)
    provinces.plot(ax=ax, color="#d7f7e6", edgecolor="#7d998a", linewidth=0.6)
    other_rivers.plot(ax=ax, color="#78004b", linewidth=0.8)
    gd.boundary.plot(ax=ax, color="#00ffff", linewidth=2.4)
    selected_rivers.plot(ax=ax, color="#00ffff", linewidth=1.8)

    # Zoom to South China around Guangdong
    minx, miny, maxx, maxy = gd.total_bounds
    pad_x = (maxx - minx) * 1.15
    pad_y = (maxy - miny) * 0.9
    ax.set_xlim(minx - pad_x, maxx + pad_x)
    ax.set_ylim(miny - pad_y * 0.65, maxy + pad_y)

    legend_handles = [
        mpatches.Patch(facecolor="#d7f7e6", edgecolor="#7d998a", label="省级行政区"),
        mpatches.Patch(facecolor="none", edgecolor="#00ffff", linewidth=2, label="广东省边界"),
        plt.Line2D([0], [0], color="#00ffff", lw=2, label=f"广东五级河流 (Shape_Leng>1, 共{len(selected_rivers)}条)"),
        plt.Line2D([0], [0], color="#78004b", lw=1, label="其他五级河流"),
    ]
    ax.legend(handles=legend_handles, loc="lower right", frameon=True, facecolor="white", fontsize=9)
    ax.set_title("广东省长度大于 1KM 的五级河流分布图", fontsize=15, pad=12)
    ax.set_axis_off()
    fig.tight_layout()

    out_path = output_dir / "2.广东五级河流.png"
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_path


def _assign_building_names(buildings: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Assign each of the 12 building polygons its Name via minimum-distance bipartite matching."""
    if len(buildings) != len(CAMPUS_BUILDING_TARGETS):
        raise ValueError(f"Expected {len(CAMPUS_BUILDING_TARGETS)} buildings, got {len(buildings)}")

    centroids = np.array([[g.centroid.x, g.centroid.y] for g in buildings.geometry])
    targets = np.array([[x, y] for _, x, y in CAMPUS_BUILDING_TARGETS])
    cost = np.linalg.norm(centroids[:, None, :] - targets[None, :, :], axis=2)
    row_ind, col_ind = linear_sum_assignment(cost)

    assigned = [""] * len(buildings)
    for r, c in zip(row_ind, col_ind):
        assigned[r] = CAMPUS_BUILDING_TARGETS[c][0]

    result = buildings.drop(columns=[c for c in ("name", "name_1", "Name") if c in buildings.columns]).copy()
    result["Name"] = assigned
    return result


def _detect_track_base_polygon(img_rgb: np.ndarray) -> Polygon:
    """Detect the red stadium track region in the campus map and return its outer contour polygon."""
    # Red track pixels: high R, low G, low B on the left side (x in [20, 200], y in [110, 410])
    r = img_rgb[:, :, 0].astype(np.int16)
    g = img_rgb[:, :, 1].astype(np.int16)
    b = img_rgb[:, :, 2].astype(np.int16)
    red_mask = (r > 170) & (g < 80) & (b < 80)
    red_mask[:, :20] = False
    red_mask[:, 200:] = False
    red_mask[:110, :] = False
    red_mask[410:, :] = False

    ys, xs = np.where(red_mask)
    if len(xs) == 0:
        raise ValueError("Could not detect red stadium track pixels in basemap")

    # Fit a clean capsule (stadium) around the detected track center and dimensions
    cx = float((xs.min() + xs.max()) / 2.0)
    top_y = float(-ys.min())
    bot_y = float(-ys.max())
    half_w = float((xs.max() - xs.min()) / 2.0)
    radius = half_w * 0.72
    straight_half_h = max(10.0, (top_y - bot_y) / 2.0 - radius)
    mid_y = (top_y + bot_y) / 2.0
    spine = LineString([(cx, mid_y - straight_half_h), (cx, mid_y + straight_half_h)])
    return spine.buffer(radius, resolution=32)


def generate_case3_campus_map(output_dir: Path) -> tuple[Path, Path]:
    """Case 3: Campus buildings (A13 red, others black) + 3 parallel tracks (2.2 m spacing)."""
    jpg_path = DATA_ROOT / "案例3" / "校园平面图节选.jpg"
    bldg_path = DATA_ROOT / "案例3" / "建筑.shp"
    road_path = DATA_ROOT / "案例3" / "道路.shp"

    img = np.array(Image.open(jpg_path).convert("RGB"))
    height, width = img.shape[:2]

    buildings = _assign_building_names(gpd.read_file(bldg_path))
    roads = gpd.read_file(road_path)

    # Save labeled building shapefile into output_dir for inspection/verification
    labeled_shp = output_dir / "案例3_建筑_labeled.shp"
    buildings.to_file(labeled_shp, encoding="utf-8")

    base_track = _detect_track_base_polygon(img)
    # 1 base contour + 3 parallel copied tracks spaced 2.2 m apart
    track_lines = [LineString(base_track.buffer(i * 2.2, resolution=32).exterior.coords) for i in range(4)]
    track_gdf = gpd.GeoDataFrame(
        {"track_id": [0, 1, 2, 3], "offset_m": [0.0, 2.2, 4.4, 6.6]},
        geometry=track_lines,
    )

    fig, ax = plt.subplots(figsize=(10, 8.6), dpi=200)
    ax.imshow(img, extent=(0, width, -height, 0), alpha=0.85)

    roads.plot(ax=ax, color="#1f78b4", linewidth=2.2, label="道路")
    buildings.plot(ax=ax, facecolor="#ffff66", edgecolor="#333333", linewidth=1.2, alpha=0.55)

    # Plot base track contour and 3 parallel copied tracks
    track_gdf.iloc[[0]].plot(ax=ax, color="#00ffff", linewidth=1.8, label="跑道基准轮廓")
    track_gdf.iloc[1:].plot(ax=ax, color="#ffea00", linewidth=1.4, linestyle="--", label="平行复制跑道 (3条, 间距2.2m)")

    halo = [pe.withStroke(linewidth=2.4, foreground="white")]
    for _, row in buildings.iterrows():
        pt = row.geometry.centroid
        name = str(row["Name"])
        is_a13 = "A13" in name
        ax.text(
            pt.x,
            pt.y,
            name,
            fontsize=8.5,
            fontweight="bold" if is_a13 else "normal",
            color="#ff0000" if is_a13 else "#000000",
            ha="center",
            va="center",
            path_effects=halo,
        )

    ax.set_xlim(0, width)
    ax.set_ylim(-height, 0)
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=8.5)
    ax.set_title("校园平面图（建筑分类标注与平行跑道）", fontsize=13, pad=10)
    ax.set_axis_off()
    fig.tight_layout()

    out_path = output_dir / "3.校园平面图.png"
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_path, labeled_shp


def _draw_scale_bar(ax, bounds: tuple[float, float, float, float], crs) -> None:
    """Draw an accurate kilometer scale bar in the lower-right area of the map."""
    minx, miny, maxx, maxy = bounds
    mid_y = (miny + maxy) / 2.0
    geod = Geod(ellps="WGS84")
    if crs is not None and crs.is_geographic:
        _, _, dist_m = geod.inv(minx, mid_y, maxx, mid_y)
        deg_per_km = (maxx - minx) / (dist_m / 1000.0)
    else:
        deg_per_km = 1000.0

    bar_km = 200
    bar_len = bar_km * deg_per_km
    x1 = maxx - (maxx - minx) * 0.05
    x0 = x1 - bar_len
    y0 = miny - (maxy - miny) * 0.16
    h = (maxy - miny) * 0.025

    ax.add_patch(mpatches.Rectangle((x0, y0), bar_len / 2, h, facecolor="black", edgecolor="black"))
    ax.add_patch(mpatches.Rectangle((x0 + bar_len / 2, y0), bar_len / 2, h, facecolor="white", edgecolor="black"))
    ax.text(x0, y0 + h * 1.6, "0", ha="center", va="bottom", fontsize=9)
    ax.text(x0 + bar_len / 2, y0 + h * 1.6, f"{bar_km // 2}", ha="center", va="bottom", fontsize=9)
    ax.text(x1, y0 + h * 1.6, f"{bar_km} 千米", ha="center", va="bottom", fontsize=9)


def generate_case4_dem_map(
    output_dir: Path,
    student_label: str = "2413100114冯宇浩",
    map_date: str = DEFAULT_MAP_DATE,
) -> Path:
    """Case 4: Clip China DEM by Guangdong.shp, recolor, and add full cartographic elements."""
    gd_path = DATA_ROOT / "案例4" / "广东省.shp"
    dem_path = DATA_ROOT / "案例4" / "中国高程影像.tif"

    gd = gpd.read_file(gd_path, encoding="utf-8")
    with rasterio.open(dem_path) as src:
        if src.crs is not None and gd.crs != src.crs:
            gd = gd.to_crs(src.crs)
        out_image, out_transform = mask(src, gd.geometry, crop=True, filled=False)
        nodata = src.nodata

    band = out_image[0]
    elev = np.where(np.ma.getmaskarray(band), np.nan, np.asarray(band.data, dtype=float))
    if nodata is not None:
        elev = np.where(elev == nodata, np.nan, elev)
    # Also mask extreme sentinel values if nodata was unset
    elev = np.where(elev < -500, np.nan, elev)

    vmin = float(np.nanmin(elev))
    vmax = float(np.nanmax(elev))

    rows, cols = elev.shape
    left, top = out_transform.c, out_transform.f
    right = left + cols * out_transform.a
    bottom = top + rows * out_transform.e

    fig, ax = plt.subplots(figsize=(10, 10), dpi=200)
    im = ax.imshow(
        elev,
        extent=(left, right, bottom, top),
        cmap="Spectral_r",
        vmin=vmin,
        vmax=vmax,
    )

    pad_x = (right - left) * 0.12
    pad_y_bottom = (top - bottom) * 0.36
    pad_y_top = (top - bottom) * 0.24
    ax.set_xlim(left - pad_x, right + pad_x)
    ax.set_ylim(bottom - pad_y_bottom, top + pad_y_top)

    # Title
    ax.text(
        (left + right) / 2,
        top + pad_y_top * 0.62,
        "广东高程影像",
        ha="center",
        va="center",
        fontsize=20,
        fontweight="bold",
    )

    # North arrow
    nx = right - (right - left) * 0.05
    ny = top + pad_y_top * 0.28
    ax.annotate(
        "N",
        xy=(nx, ny + (top - bottom) * 0.12),
        xytext=(nx, ny),
        arrowprops=dict(facecolor="black", width=4, headwidth=12),
        ha="center",
        va="center",
        fontsize=14,
        fontweight="bold",
    )

    # Use axes-relative inset_axes (matplotlib/matplotlib) instead of fig.add_axes:
    # imshow enforces aspect='equal' which shrinks ax inside the figure, causing
    # figure-coordinate colorbars to spill outside the neatline frame.
    cax = ax.inset_axes([0.055, 0.045, 0.032, 0.155])
    cbar = fig.colorbar(im, cax=cax)
    cbar.ax.tick_params(labelsize=9)
    cbar.set_label("高程 (m)", fontsize=9.5, labelpad=6)
    cax.set_title("图例", fontsize=10.5, loc="left", pad=6)

    # Scale bar, date, student ID & name
    _draw_scale_bar(ax, (left, bottom, right, top), gd.crs)
    ax.text(
        right - (right - left) * 0.05,
        bottom - pad_y_bottom * 0.78,
        f"制图日期：{map_date}    {student_label}",
        ha="right",
        va="center",
        fontsize=10,
    )

    # Neatline border
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1.4)
        spine.set_edgecolor("#222222")

    out_path = output_dir / "4.广东高程影像.png"
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_path


def build_exam_docx(image_paths: list[Path], output_dir: Path, student_label: str = "2413100114冯宇浩") -> Path:
    """Create the final Word document containing all 4 exported map PNGs."""
    doc = Document()
    doc.add_heading(f"{student_label}-考试卷", level=1)
    titles = [
        "1. 省份 GDP 分级",
        "2. 广东五级河流",
        "3. 校园平面图",
        "4. 广东高程影像",
    ]
    for title, img_path in zip(titles, image_paths):
        doc.add_heading(title, level=2)
        doc.add_picture(str(img_path), width=Inches(6.0))

    docx_path = output_dir / f"{student_label}-考试卷.docx"
    doc.save(docx_path)
    return docx_path


def run_all(
    output_dir: Path,
    student_label: str = "2413100114冯宇浩",
    map_date: str = DEFAULT_MAP_DATE,
) -> dict[str, Path]:
    """Generate all 4 exam maps and the Word document into output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    configure_cjk_fonts()
    p1 = generate_case1_gdp_map(output_dir)
    p2 = generate_case2_rivers_map(output_dir)
    p3, labeled_shp = generate_case3_campus_map(output_dir)
    p4 = generate_case4_dem_map(output_dir, student_label=student_label, map_date=map_date)
    docx_path = build_exam_docx([p1, p2, p3, p4], output_dir, student_label=student_label)
    return {
        "case1": p1,
        "case2": p2,
        "case3": p3,
        "case3_shp": labeled_shp,
        "case4": p4,
        "docx": docx_path,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate GIS exam maps and Word document.")
    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "output")
    parser.add_argument("--student", type=str, default="2413100114冯宇浩")
    parser.add_argument("--date", type=str, default=DEFAULT_MAP_DATE)
    args = parser.parse_args()
    results = run_all(args.output_dir, student_label=args.student, map_date=args.date)
    for k, v in results.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    main()

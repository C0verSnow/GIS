# GIS

基于开源 Python GIS 工具链替代 ArcMap，自动完成《GIS 导论》期末试卷 4 个实操案例制图与 Word 考试卷生成，并通过 GitHub Actions 远端 CI 运行测试与产出制品。

## 替代 ArcMap 的开源方案

经 GitHub 开源检索，本项目采用以下维护活跃、许可证清晰的开源项目替代 ArcMap 桌面端流程：

- 桌面端 GUI 替代参考：[qgis/QGIS](https://github.com/qgis/QGIS)（GPL-2.0）
- 矢量读写与空间/属性筛选：[geopandas/geopandas](https://github.com/geopandas/geopandas)（BSD-3-Clause）
- 自然间断点（Natural Breaks）分级：[pysal/mapclassify](https://github.com/pysal/mapclassify)（BSD-3-Clause）
- 几何偏移（平行复制跑道）：[shapely/shapely](https://github.com/shapely/shapely)（BSD-3-Clause）
- 栅格按掩膜裁剪：[rasterio/rasterio](https://github.com/rasterio/rasterio)（BSD-3-Clause）与 [OSGeo/gdal](https://github.com/OSGeo/gdal)（MIT）
- 地图渲染与晕圈标注：[matplotlib/matplotlib](https://github.com/matplotlib/matplotlib)（PSF）
- Word 文档生成：[python-openxml/python-docx](https://github.com/python-openxml/python-docx)（MIT）

## 产出内容

1. `1.省份 GDP 分级.png`：按 `gdp` 字段自然间断点分 5 级（浅黄到深红），每省去重标注 `NAME` 与 `gdp`，10 号黑字加白色晕圈掩膜。
2. `2.广东五级河流.png`：筛选 `NAME == "广东省"` 及省内 `Shape_Leng > 1` 的五级河流醒目显示。
3. `3.校园平面图.png`：叠加 `校园平面图节选.jpg`、`道路.shp`、`建筑.shp`，补全 12 栋建筑 `Name` 字段并分类标注（`A13` 红色、其余黑色），描绘操场跑道并平行复制 3 条（间距 2.2 m）。
4. `4.广东高程影像.png`：以 `广东省.shp` 裁剪 `中国高程影像.tif`，高程重配色并包含图名、框内图例（基于 `ax.inset_axes` 定位）、比例尺、指北针、指定制图日期（默认 `2026年12月7日`，支持 `--date` 覆盖）与学号姓名。
5. `2413100114冯宇浩-考试卷.docx`：汇总上述 4 张成图的 Word 文档。

## 远端 CI 运行与测试

推送至 `main` 或 `feature/**` 分支会自动触发 [.github/workflows/gis-ci.yml](.github/workflows/gis-ci.yml)：

1. 在 `ubuntu-latest` 安装 `fonts-noto-cjk`、`libgdal-dev` 与 Python 依赖（`requirements.txt`）。
2. 执行 `PYTHONPATH=. pytest -v` 校验全部 4 张图、案例 4 框内排版与默认日期、建筑 `Name` 属性及 `.docx` 嵌入图片。
3. 运行 `PYTHONPATH=. python scripts/generate_exam_outputs.py --output-dir output --student 2413100114冯宇浩 --date 2026年12月7日` 并上传构建制品 `gis-exam-2413100114`。

# 本文档为4象限的任务清单，全文书写大白话

## 问题1及解决模板：GitHub CLI (gh) 连接 api.github.com 偶发超时或 EOF

- [1796015635] 遇到的问题：本地 `gh auth status` 和 `gh issue view` 请求 `api.github.com` 时出现 TLS 握手超时或 `EOF`；通用解决步骤：先用 `curl -sL https://github.com/<owner>/<repo>/issues/<id>` 解析网页内嵌 JSON 读取 Issue 内容和评论，待网络恢复后再用 `gh` 创建/合并 PR。

## 问题2及解决模板：本地不允许安装依赖或跑构建验证

- [1796015834] 遇到的问题：按仓库约定与用户要求，不能在本地 Mac 安装环境或跑编译/测试；通用解决步骤：立即清理本地 `.venv`，编写 `.github/workflows/gis-ci.yml`，把依赖安装、pytest 测试和成图出卷全部放到 GitHub Actions 远端 CI 执行。

## 问题3及解决模板：Shapefile DBF 字段大小写冲突

- [1796016368] 遇到的问题：`建筑.shp` 原有小写 `name` 字段，直接新增 `Name` 并保存会被驱动重命名为 `Name_2`；通用解决步骤：写入 `Name` 前先丢弃原有 `name`/`name_1` 等大小写冲突列。

## 问题4及解决模板：Matplotlib `imshow` 等比例缩放导致 `fig.add_axes` 图例跑出图框外

- [1796473150] 遇到的问题：`4.广东高程影像.png` 里 `ax.imshow` 默认锁定等纵横比（`aspect='equal'`），导致地图坐标框在画布内自动收缩，而原先用整张画布坐标写死的 `fig.add_axes([0.16, 0.16, 0.03, 0.14])` 没跟着收缩，结果色带图例直接穿出底部黑框；通用解决步骤：改用绑定在主地图坐标框内部的 `ax.inset_axes([x0, y0, w, h])` 定位图例，并适当留出底部留白，再用单测校验四条黑框外侧全部是纯白背景。

## 想做：

- [1796473385] 合并 PR #4（`https://github.com/C0verSnow/GIS/pull/4`）到 `main` 并关闭 Issue #3。

## 做完：

- [1796015635] 读取 Issue #1 要求、试卷 PDF（`GIS/1/24水生态/GIS导论_2026-2027学年第1学期期末试卷.pdf`）及参考文档（`2403280241曾锐洋-考试卷.docx`）。
- [1796015635] 在 GitHub 检索可替代 ArcMap 的开源项目，确定采用 `qgis/QGIS` 同源的 `geopandas/geopandas`、`pysal/mapclassify`、`shapely/shapely`、`rasterio/rasterio`、`matplotlib/matplotlib`、`python-openxml/python-docx`。
- [1796015834] 清理本地 `.venv`，编写 `scripts/generate_exam_outputs.py`、`tests/test_exam_outputs.py`、`requirements.txt`、`.github/workflows/gis-ci.yml` 与 `README.md`。
- [1796016368] 修复 DBF `Name` 字段大小写冲突，远端 CI 运行 #3（`https://github.com/C0verSnow/GIS/actions/runs/46359266947`）全部通过并上传制品 `gis-exam-2413100114`。
- [1796016368] 创建并合并 PR #2（`https://github.com/C0verSnow/GIS/pull/2`），关闭 Issue #1。
- [1796473150] 读取 Issue #3 评论并查看问题图 `4.广东高程影像.png` 及参考卷，确认问题为案例 4 色带图例跑出底框且日期需指定为 `2026年12月7日`。
- [1796473150] 在 GitHub 检索 GIS 制图布局项目（`SciTools/cartopy`、`raphaelquast/EOmaps`、`cnmetlab/cnmaps`、`ppinard/matplotlib-scalebar`），结合现有 `matplotlib/matplotlib` 依赖确定用 `ax.inset_axes` 原生方案修复，不新增多余依赖。
- [1796473150] 在 `feature/issue-3` 分支修改 `scripts/generate_exam_outputs.py`、`tests/test_exam_outputs.py`、`.github/workflows/gis-ci.yml` 和 `README.md`。
- [1796473385] 创建 PR #4（`https://github.com/C0verSnow/GIS/pull/4`），远端 CI（`https://github.com/C0verSnow/GIS/actions/runs/47519160665`）全部通过；下载并肉眼核对新生成的 `4.广东高程影像.png`，确认图例完全位于左下黑框内、排版美观不遮挡地理要素，且制图日期已显示为 `2026年12月7日`。

## 没做：

- [1796473385] 无（待合并 PR #4 与关闭 Issue #3）。

## 在做：

- [1796473385] 整理四象限 `tasklist.md`，等待最终 CI 全绿后合并 PR #4 并关闭 Issue #3。

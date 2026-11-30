# 本文档为4象限的任务清单，全文书写大白话

## 问题1及解决模板：GitHub CLI (gh) 连接 api.github.com 超时或 EOF

- [1796015635] 遇到的问题：本地 `gh auth status` 和 `gh issue view` 请求 `api.github.com` 时出现 TLS 握手超时或 `EOF`；通用解决步骤：先用 `curl -sL https://github.com/<owner>/<repo>/issues/<id>` 验证网页端是否可达，通过解析页面内嵌 JSON 读取 Issue 内容和评论。

## 问题2及解决模板：本地不允许安装依赖或跑构建验证

- [1796015834] 遇到的问题：按仓库约定与用户要求，不能在本地 Mac 安装环境或跑编译/测试；通用解决步骤：立即清理本地 `.venv`，编写 `.github/workflows/gis-ci.yml`，把依赖安装、pytest 测试和成图出卷全部放到 GitHub Actions 远端 CI 执行。

## 想做：

- [1796015834] 等待远端 CI 跑通 `pytest` 并产出 `2413100114冯宇浩-考试卷.docx` 与 4 张地图制品。
- [1796015834] 完成后尝试创建并合并 PR、关闭 Issue（若 `api.github.com` 仍不可达则如实汇报）。

## 做完：

- [1796015635] 读取 Issue #1 要求、试卷 PDF（`GIS/1/24水生态/GIS导论_2026-2027学年第1学期期末试卷.pdf`）及参考文档（`2403280241曾锐洋-考试卷.docx`）。
- [1796015635] 在 GitHub 检索可替代 ArcMap 的开源项目，确定采用 `qgis/QGIS` 同源的 `geopandas/geopandas`、`pysal/mapclassify`、`shapely/shapely`、`rasterio/rasterio`、`matplotlib/matplotlib`、`python-openxml/python-docx`。
- [1796015635] 创建并切换到 `feature/issue-1` 分支。
- [1796015834] 清理本地 `.venv`，只用系统自带 Python 只读检查 4 个案例的 `.dbf`/`.prj`/`.jpg` 坐标与字段结构。
- [1796015834] 编写 `scripts/generate_exam_outputs.py`、`tests/test_exam_outputs.py`、`requirements.txt`、`.github/workflows/gis-ci.yml` 与 `README.md`。

## 没做：

- [1796015834] 尚未确认远端 CI 运行结果（待推送触发）。
- [1796015834] 尚未合并 PR 与关闭 Issue #1。

## 在做：

- [1796015834] 提交代码并推送 `feature/issue-1` 触发 GitHub Actions 远端 CI。

# data 目录说明

本目录存放程序输入，全部为小文件（合计约 100 KB），便于随仓库分发、开箱即可运行。

| 文件 | 内容 | 来源 |
|---|---|---|
| `01_spatial_base_points.csv` | 32 个采样点：`point_id`、`point_type`（grid/gradient）、`functional_zone`、`utm_e` / `utm_n`（EPSG:32651） | 团队仓库 `project_zhan/02_work/Input data/` |
| `02_spatiotemporal_interp.csv` | 96 条声级记录（32 点 × 早/中/晚）：`leq_energy`、`L10/L50/L90`、频段能量等 | 同上 |
| `shihu_road.shp` | 道路中心线，54 条 | 石湖校区矢量成果（已校正至 EPSG:32651） |
| `shihu_building.shp` | 建筑面，33 个，`name` 字段取值：classroom / canteen / gym / library / clinic / guard / meeting / building | 同上 |
| `shihu_Dorm.shp` | 宿舍区面，21 个（含 `Shape_Area`） | 同上 |

## 可选：绿地率栅格

如需 `green_ratio_50m` 字段，在 ArcGIS 中生成 0/1 绿地掩膜后导出 ASCII：

1. `栅格计算器` 计算 ExG：`(2G−R−B)/(2G+R+B)`
2. `Con(ExG > 阈值, 1, 0)` 得二值掩膜
3. `转换工具 → 转为栅格 → 栅格转 ASCII`，输出 `green_mask.asc`
4. 运行时加参数：`--green data/green_mask.asc`

## 注意

- 三个矢量的 `.prj` 均为 `WGS_1984_UTM_Zone_51N`（EPSG:32651），与 0.24 m 正射影像一致；
- 若在 ArcGIS 中重新编辑了矢量，请把 `.shp/.shx/.dbf/.prj/.cpg` 五个文件一起覆盖回来；
- 声级表用的是清洗后的规范表，**不要**换成原始 `track.geojson`。

---
okf: v0.1
type: Reference
title: Colab（截至 4.8）→ 本地引擎 parity 审计与 build-order-tabs 评估
description: 逐步骤对照 20250409 合并EN成本 Colab（live 2026-11-04）与本地 tongtu_cost_engine 的覆盖情况、决策与缺口
date: 2026-11-09
module: tongtool_order_cost
tags: [colab, parity, build-order-tabs, cost-engine]
---

# Colab（截至 4.8）→ 本地引擎 parity 审计

**对象**：`out/colab_live_20261104.ipynb`（含 4.1.0.1/4.5.4 更新；即 20250409 合并EN成本 notebook 的当前版）
**结论**：成本与拆单合并核心已移植；2026-11-10 已补 `build-order-tabs`，
可在本地重建 166/95/78 三表（两月对拍成本/数量 0 差异）。**尚未正式停用 Colab**：
需先确认 202609 尾程补齐口径，再把 `fill-tables`/GS 写回切到新构建器。

## 1. 逐步对照

| 步骤 | 内容 | 本地状态 / 决策 |
|---|---|---|
| 1–2 | 品类使用面料、材料价格/损耗、工时、皮壳入库等 gsheet 中间表 | **可不用**。本地用 EN BOM Cost List + `item_group_branch.tsv` + `wh_map.tsv`，不再做「品类-尺寸-面料编码」解析；1–2 的历史表不再依赖 |
| 3 | 头程（GS + EN 头程合并） | **已替代**：本地用 BOM 头程列 + 仓库分类（USNJ/USTX/PL/FBA）；无需 Colab 3.x |
| 4.1.0 | 读非 FBA 订单、汇率（和财务部共享/汇率）、仓库成本来源 | **部分**：订单/仓库已用 raw + wh_map；**汇率新增本地导出脚本** `scripts/fetch_fx_rates.py`（GS 汇率表按月列）；raw 的 `售价(人民币)/售价` 在 GBP 上与汇率表不一致，不能替代汇率表 |
| 4.1.0.1 | 删除特殊订单（`处理特殊订单` ws，`处理方式=删除`） | **已自动化（2026-11-11）**：`fetch_special_orders.py` 导出 `out/special_orders_<月>.csv`；`build-order-tabs` 默认自动应用该清单并写回 filtered raw，manifest 记录删除行/单数与命中订单号；`--require-special-orders` 缺失即失败。202608 删除 55 单（raw 10912→10910）；202609 截至 2026-11-11 共 58 条清单、本月命中 3 单（raw 6268→6265 → self 6,219） |
| 4.1.1 | 美国邮编分区、007/008 区 153+ 纸箱 $2.5 | **已移植（2026-11-29）**：`fetch_us_zip_zone.py` 读 GS `美国UPS邮编分区` 展开为 `out/us_zip_zone.csv`，build 对 US 行按邮编前3位填 `美国分区`（warn 门禁统计未命中；202610 3 行/2 个新前缀）。纸箱 $2.5 规则仍不移植（不影响四列成本） |
| 4.1.2 | 美国州名规范化/缩写 | **不移植**（同上；不影响四列成本） |
| 4.2 / 4.7.2 | 从产品名称解析品类/面料/尺寸/有无扣 | **替代实现**：本地用 EN 行级 `erp_item_code` + `customer_items.ref_code` + 基号/产品族兜底，不解析产品名；EN 解析不出则阻断，不按名称猜。暂不做名称解析兜底 |
| 4.2.2 / 4.2.3 | 多包裹合并（松饼/多片/多功能）、TikTok 按备注合并 | **通用已覆盖**：`split_merge` 结构判据 + `_pair_tiktok_cross_prefix`（数字主体）；产品特例（松饼/多片/多功能）未单列，需在 build 时用 8/9 月对拍确认 |
| 4.3.0.2.9 | 麻将沙发衍生款 3 个 → 发货数量 ×3 | **不移植**（用户确认不用；且 Colab 代码已注释） |
| 4.3.0.3 / 4.3.1 | 皮壳成本 / EN 绍兴成本 | **已移植**：BOM `cost_fg` / `cost_sxbzbcp` / `cost_sxbzcp` / `sx_cost_all` |
| 4.4 | 头程 | **已移植**：BOM 头程列 + 仓库分类 |
| 4.5.1 | 二次加工成本 | **已移植**：`wh_map.tsv` 的 valuation_rate（USNJ/USTX/PL；FBA=0） |
| 4.5.2 | 海外仓成本_USHWC | **暂不移植**（目前无海外仓；本地只透传模板值，不计算） |
| 4.5.3 / 4.5.4 / 4.9 | 渠道账号/运营人员（深圳按平台SKU细分、账号拆分） | **未移植、也不属于成本口径**。202607 后深圳改回一人一账号，固定 ws `202607深圳账号平台SKU人员对照表` 不再更新；建议从成本链路剥离。若报表仍要运营人员列，另建「账号→运营人员」单表（一人一账号时只按账号映射） |
| 4.6 | 订单与成本合并、按仓库/品类取成本 | **已移植**：`split_merge` + `bom_cost` |
| 4.6.1 | 非 FBA 列裁剪成 166 列 | **模板来自 Colab**；本地只填成本列，未从 raw 重建 166 列 |
| 4.7 / 4.7.1.1 | FBA 订单、订单数量按 UUID 展开 | **部分**：`fba_shadow` 用 EN 明细 + 销量表出 78 列；95 列 FBA 模板仍来自 Colab，UUID 展开未在本地实现 |
| 4.8 | 非 FBA + FBA 合并成 78 列 | **模板来自 Colab**；本地 `fba_shadow`/`phase36` 出 78 列合并 shadow/成本，但依赖 self/FBA 模板 |

### 1.1 GS 写回侧（2026-11-11 补审）

之前的对照表只列了计算步骤，漏掉了「Colab 往哪张 ws 写」这一侧。补审结果：

| Colab | 写回 ws | 本地状态 |
|---|---|---|
| 4.6 | `写回<YYYY年M月订单>`（self 166） | ✅ `gs_full_replace.py --label self` |
| 4.7.2 / 4.7.3 | `写回<YYYY年M月FBA订单>`（95） | ✅ `--label fba` |
| 4.8 | `写回<YYYY年M月FBA订单和非FBA订单>`（78） | ✅ `--label merged` |
| 4.9.4 | `检查运营人员-写回…`（78 + 渠道账号/运营人员） | ❌ **未移植**：依赖 4.9 渠道账号映射；透视表仍读该 ws，若报表需要运营人员列需单独恢复 |
| 1.8 / 2.2 / 3.2 / 4.5.1 / 18.x | 中间成本表（写回成本工时、皮壳入库、头程合并、二次加工合并等） | 不需要（中间产物） |
| 4.8.2 / 5.x | `写回Amazon…` / 多月原始订单 | 账期分析流程，不属月度成本 |

读取侧也补齐了源表导出：`scripts/fetch_month_orders.py` 把
`<YYYY年M月订单>` / `<YYYY年M月FBA订单>` 落成 `raw_<月>.csv` / `raw_fba_<月>.csv`，
并写 `fetch_month_orders_manifest.json`（行数/表头/sha256）。完整触点矩阵见
`docs/reference/tongtool-order-pipeline.md` §0.1。

## 2. build-order-tabs 评估

**需要做**，否则不能停 Colab。现有本地引擎的输入是：

- `out/wb_fresh_<月>.csv`（166 列，Colab 产出）
- `out/wb_fba_<月>.csv`（95 列，Colab 产出）
- `out/merged_<月>.csv`（78 列，Colab 产出）

`fill-tables` 只填这 29 个成本/系数列，不生成行集合/列结构。

### 2.1 行集合差异（必须先解决）

- 202608 raw 10,912 → 特殊订单删除后 10,910 → 合并吸收 91 → Phase1 detail 10,821。
- 但 Colab self 表 10,870 行；差 49 行（invalid 原单/非商品/未解析等），不是 writeback_new 的 10,821 能直接替代。
- FBA：Colab 95 列 1,966 行；本地 fba_shadow 是 78 列，95 列模板仍来自 Colab。
- 结论：build-order-tabs 不能只做 `concat`，要把 Colab 的**行全集**（含 invalid/非商品/未解析）与**列合同**都实现，或明确改为本地新口径并让财务接受行数变化。

### 2.1.1 旧 self 表行全集可复现，但语义审计不通过（不采用）

旧 Colab self 表的行集合（键 = 订单号+通途SKU）可以复现到 202608 **10,870/10,870，0 差异**，但**逐键一致不等于语义正确**。按用户要求重审后确认这是 2 年前不成熟代码，存在真实错误：

1. raw 先删特殊订单（10,910）。
2. `订单号_公共部分`：非 TikTok 用 `order_common_part`；TikTok 用数字主体 + `-1`。
3. 产品名补充：`松饼大沙发-放大版` 按皮壳/海绵块/纸箱补 `包裹1/2/3`。
4. `包含包裹` = 同（公共单号, 平台SKU）组内任一产品名含“包裹”。
5. **合并行**：`包含包裹=TRUE` 且公共单号行数 ≥2 → 按公共单号合并；202608 命中 23 组/46 行。**合并本身按公共单号（未限平台SKU/产品），且对 `运费` 直接求和**，多包裹同运费数据有重复风险。
6. **通用填充物**：`Curve-Pillow-50-PPCotton/Foam` 在单皮壳组被删除（17 行）。**其中多行有非零售价/售价(人民币)**，旧表只留 Cover 行，导致销售额丢失：
   - 202608：9 个组，Lost 售价 **254.79**，Lost `售价*汇率` **1,729.98**
   - 202609：7 个组，Lost 售价 **188.27**，Lost `售价*汇率` **1,278.13**
7. 其余 raw 行原样保留。

**结论：不采用旧 Colab 的 self 展示规则**。它只是旧的展示口径，不是成本/合并规则；会低记销售额。`build-order-tabs` 的 self 166 应使用本地成熟算法的行视图（合并组一行、销售额/运费守恒），并把旧表的行数/销售额差异作为“旧表 bug 修正”记录；不再做 legacy display adapter。

### 2.2 已实现：`build-order-tabs`（2026-11-10）

新增 CLI `build-order-tabs --month`，分三个 builder（详见
`docs/reference/build-order-tabs.md`）：

1. **self 166**：raw（先过滤特殊订单）→ 成熟合并组视图（`split_merge`）
   → 成本/系数 + 关键列 → 写 `self_build_<月>.csv`。**不复刻旧 Colab 的
   23 组合并/17 行删除**；行数与旧表差异按上面的销售额修正解释。
2. **fba 95**：GS FBA 销量表 → 按 `订单数量` 展开 UUID 行；EN 明细/BOM
   成本 → 95 列 → 写 `fba_build_<月>.csv`。
3. **merged 78**：self + FBA 按 78 列合同拼接 → `merged_build_<月>.csv`；
   附 `recon_95_78*.csv` 粒度对账。

两月实测（vs `out/phase36/<月>/gs_ready/`，即已写回 GS 的表）：

- self 行数 10,870→10,819 / 6,246→6,221；合并组 83 / 42。
- FBA 95 逐指标 0 差异；merged 78 成本/数量 0 差异。
- 202608：`订单总成本` 0 差异，`订单利润` +1,729.97（追回旧表删除填充物行丢失的销售额）。
- 202609：成本 0 差异；`运费` +304,541.93（旧表生成时 1,344 行有真实尾程，
  当前快照 3,969 行）；`订单利润` −303,265.29。**重写 202609 GS 前需财务确认尾程口径。**


## 3. 已落地的前置脚本

- `scripts/fetch_month_orders.py`：导出源表 `YYYY年M月订单` / `YYYY年M月FBA订单` → `raw_<月>.csv` / `raw_fba_<月>.csv` + manifest
- `scripts/fetch_fx_rates.py`：从 `和财务部共享/汇率` 取指定月列 → `fx_<月>.csv`
- `scripts/fetch_special_orders.py`：导出 `处理特殊订单` 删除清单；`build-order-tabs` 默认自动应用（`--require-special-orders` 缺失即失败）
- `scripts/check_warehouse_map.py`：raw 发货仓库 vs `wh_map.tsv`；202608/202609 均 0 未映射

## 4. 待办

1. ~~补 `build-order-tabs` 的 self/FBA/merged 三个 builder~~ **已完成**（2026-11-10，
   见 §2.2 与 `docs/reference/build-order-tabs.md`）。
2. 对拍 202608/202609 **已完成**（vs 已写回 GS 的 `phase36/gs_ready`）：成本/数量 0 差异；
   差额已归因为旧表销售额丢失（+1,729.97 / +1,276.64）与 202609 尾程补齐（+304,541.93）。
   202607 尚未跑。
3. **待财务确认**：202609 是否采用补齐后的真实尾程重写 GS（会令 9 月利润 −303,265.29）。
4. 决定是否保留 4.5.3/4.5.4/4.9 的运营人员列；若保留，另建账号→人员单表，
   并恢复写回 `检查运营人员-写回…`（当前唯一未移植的 GS 写回）。
5. 停用 Colab 前保留回归证据与回滚路径；三张写回表已切到 `gs_full_replace.py`（2026-11-10/11）。

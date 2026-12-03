---
okf: v0.1
type: Reference
title: 棉包 KS0050 计价改为配套物料 BOM（44 元/件）与两套报表同口径
date: 2026-12-03
category: workflow-issues
module: tongtool_order_cost
problem_type: workflow_issue
component: tooling
severity: medium
applies_when:
  - "要把美国本地棉包（KS0050）的成本从成品 valuation_rate 改为‘美中USTX包装成品#’配套物料 BOM"
  - "需要确认 BOM Cost List（v1）与 BOM Cost List V2 都从同一处取‘美中加工成本’"
  - "改已提交 BOM 的工序/成本字段，REST PUT 报 UpdateAfterSubmitError"
tags: [ks0050, 棉包, ustx, bom, cost-engine, writeback, report-parity]
---

# 棉包 KS0050 计价改为配套物料 BOM（44 元/件）

## 背景

KS0050 是棉包模板（6 个成品变体 `KS0050-PPM-{2.2,5,10,15,20,30}LB-WHITE`，item_group=棉包）。
之前为了让订单成本能跑，直接给成品填了 `valuation_rate`(=配套物料 BOM total)。正规口径应是：
**成本来自「美中USTX包装成品#」配套物料 `USTXBZCP#KS0050-<尺寸>` 的 BOM**，成品 valuation 只做兜底。

老板 2026-12-03 定口径：PP 单价继续 **15.0 元/kg**；物料之外的加工费按 **44 元/件** 固定；
用净工价 **202.04**（167.8 工资 + 34.24 管理，`Workstation 美中USTX包装`）反算工时
**13.06672 min**（=44×60/202.04）。

## 结论（已落地）

- **两套报表同口径**：`BOM Cost List`（app `key_test`，v1）与 `BOM Cost List V2`（`work_order_task`）
  的 `get_item_valuation_rate` 代码一致——取该 USTXBZCP 物料 `is_active=1,is_default=1` BOM 的
  `total_cost`，无则回退 `Item.valuation_rate`。**改 BOM 即同时改两套报表**，无需改报表。
- 6 个 `BOM-USTXBZCP#KS0050-<尺寸>-001` 的包装工序改为 `time_in_mins=13.06672, hour_rate=202.04`
  → `operating_cost=44`；PP 行 qty（1.0/2.3/4.5/6.8/9.1/13.6）× 15.0 不变。
  total = raw + 44 = **59 / 78.5 / 111.5 / 146 / 180.5 / 248**（2.2/5/10/15/20/30LB）。
- **引擎只计一次**：`bom_cost.py` 的例外「成品 + cost_fg=0 + 绍兴=0 + 目的地 valuation>0 → 二次加工=valuation；
  皮壳/绍兴/头程=0」。所以 `1件产品成本 = 二次加工成本`（不叠加），门禁 `成本恒等` pass，
  审计统计 `phase2_us_local_rows` 计数。测试 `test_us_local_finished_uses_destination_valuation` 已加强断言单位成本不翻倍。
- **10 月三表已写回** `通途订单202610`：二次加工 / 1件成本 / 订单总成本 各 **+3,324.05**、
  订单利润 **−3,324.05**（78 行）；USD 系数列（美中 1.2）同步 +3,988.87。readback 0。
  **7/8/9 月已交财务，不动；USNJ 版未动，待定。**

## 踩过的坑 / 复现要点

1. **改已提交 BOM 不能用 REST PUT**：子表/成本字段会报 `UpdateAfterSubmitError`。用服务器侧 `frappe`：
   改 `doc.operations` 后设 `flags.ignore_validate_update_after_submit=True` → `doc.save()`
   （`BOM.validate→calculate_cost(update_hour_rate=False)` 会保留显式 `hour_rate`）→
   `doc.update_cost(update_parent=False, from_child_bom=True, update_hour_rate=False)` → `reload()` 断言。
   `calculate_op_cost` 只在 `not row.hour_rate or update_hour_rate` 时去工站取价，故显式设了 hour_rate 就稳。
2. **工站是占位**：工序名/工站仍是 `棉包包装`（16.607 旧占位），我们只把 **operation 的 hour_rate 覆盖成 202.04**
   （`update_hour_rate=False` 保住）。若日后跑“更新工时单价(update_hour_rate=True)”会回退到 16.607——
   届时连同 USNJ 一起把 `棉包包装` 工站或工序指向 `美中USTX包装`。
3. **本地 BOM 快照要刷新**：`build-order-tabs` 读 `out/bom_cost_product_with_disabled.csv`（report V2 的
   `item_group=产品` 结果 + 216 停用行 + 手工补 6 棉包行）。**不要全量重冻结**（会引入 11-12 之后无关漂移，
   破坏皮壳 borrow 基线）；只把这 6 行 `ustx_valuation_rate` 改为新 total 即可（已做，备份在 `out/_backup_bom_with_disabled_*`）。
4. **167 列表**：`self_build_202610_167.csv` = 166 build + `补发费用`(idx 107)。重建 166 后要按**行序**把旧
   `补发费用`（202610 有 24 行非零、合计 5832.7）补回（重建确定、行序不变，稳定列 6236/6236 命中）。
5. **GS 写回 `--local` 作用于所有 label**：`gs_full_replace.py --label all --local …` 会让 fba/merged 也用 self 的 167 文件
   而 header 不匹配。要**逐表**跑：self 带 `--local`，fba/merged 不带。

## 证据路径

- EN 报表源码：`apps/work_order_task/.../report/bom_cost_list_v2/bom_cost_list_v2.py`（`get_item_valuation_rate`约 541）、
  `apps/key_test/.../report/bom_cost_list/bom_cost_list.py`（约 458）
- 引擎：`tongtool_order_cost/tongtu_cost_engine/domain/bom_cost.py`（`_unit_costs` 二次加工例外约 426）
- 测试：`tongtool_order_cost/tests/test_tongtu_cost_engine_phase2.py::test_us_local_finished_uses_destination_valuation`
- 口径文档：`tongtool_order_cost/docs/reference/cost-engine-spec/32`、`docs/reference/en-ustx-bom-wage-rate-spec.md`

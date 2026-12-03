---
okf: v0.1
type: Reference
title: 通途订单成本状态 unknown：因子 0 被误判非法 + 成本来源与 BOM 链脱节
date: 2026-12-03
category: integration-issues
module: tongtool_integration
problem_type: integration_issue
component: app_code
severity: high
symptoms:
  - "EN 通途订单 OS-483424629 的 cost_rollup_status=unknown，行 item_cost_status/shipping_cost_status=unknown，reason=recompute_required"
  - "全库 cost_rollup_status：unknown 9290、blocked 2102、known 0（2026-12-03 修复前）"
  - "订单行 sx_shipping_cost/first_freight/valuation_rate 全 0，但 BOM 快照里数据齐全"
root_cause: factor_zero_treated_invalid_and_status_sources_mismatch
resolution_type: code_fix
tags: [tongtool, order-cost, split-package-factor, bom, cost-status, erpnext]
---

# 通途订单成本状态 unknown：因子 0 被误判非法 + 成本来源与 BOM 链脱节

## Problem

EN 生产通途订单 `OS-483424629`（行 `KS0001-QRJL-183-BLUE` / 仓库 美东-CENTRADE）的「成本汇总状态」为 `unknown`。排查后发现不是单张单，而是三层缺口叠加：

1. **因子 0 被当作非法**：`Item Customer Detail.custom_split_package_cost_factor` 大量为 `0`（业务确认是未填写默认值）。`07a6878`（2026-11-06，refs #20）把 `<=0` 从“按 1 处理”改成 `invalid_factor`，`_select_mapping` 返回 `INVALID_FACTOR`，`is_factor_currently_eligible` 为假，BOM 成本链整行跳过。
2. **成本状态来源与现网数据不匹配**：`tongtool_order_item.py::update_item_costs` 取 `Item Price (Standard Buying)` + `Logistic Price × Item.weight_per_unit`；现网价目表是中文（`标准采购` 2,869 条，`Standard Buying` 0 条），15,373 个 Item 仅 51 个有 `weight_per_unit`。同步链路也从不调用 `update_item_costs`。
3. **BOM 链不置状态**：`order_sync.py::_update_order_item_cost_from_bom` 只在 `use_sx_total` 分支调用 `_mark_sx_known/_mark_sx_unknown`，皮壳/成品/半成品等非 FBA 分支只写数值，不写 known/unknown。

结果：全库 9,290 张 unknown、0 张 known；修复工具 `repair_split_package_factors.execute` 对目标单 dry-run 判 `ambiguous`（invalid_factor）。

## 判定过程

- Orca Codex 独立评审确认：严格判 0 **是有意改动**，但按业务口径属于回归；`07a6878` 之前的 `order_sync.py` 对 `valf <= 0` 回退为 1。
- 用户（业务方）最终口径：`custom_split_package_cost_factor <= 0`（含空/负值）一律按 1；0 永不判无效；仅 `>1` 保留非法。
- 成本口径：订单成本与汇总按 **BOM 三成本**（绍兴发货成本 + 国外加工成本 + 头程运费），与 `sales_gross_profit` 报表一致；不批量修改主数据。

## Solution

App 仓库 `keyapi/tongtool_integration`，提交 `b2c6ff1` + `9af36a6`：

1. **映射层归一化**（`sync/split_package_factor.py`）：新增 `normalize_mapping_factor`，空/不可解析/`<=0` → 1.0（`default_one_non_split`，reason `factor not configured; default 1.0`）；`0<f<=1` → 原值；仅 `>1` → `invalid_factor`。`parse_factor` 保持严格供其他消费者使用。
2. **BOM 状态与数值**（`sync/order_sync.py`）：各发货方式分支按 BOM 列是否齐全判定 `item_cost_status`/`shipping_cost_status`；0 是已知零，缺列/缺行/`sx_cost_unknown` 为 unknown 并写结构化 reason。
   - `item_cost = (sx_shipping_cost + valuation_rate) / quantity`
   - `shipping_cost = first_freight / quantity`
3. **订单汇总**（`doctype/tongtool_order/tongtool_order.py`）：`total_item_cost`/`first_leg_cost` 优先按组件行合计汇总；旧行无组件时回退 `item_cost*qty` / `shipping_cost*qty`。
4. **防覆盖**（`doctype/tongtool_order_item/tongtool_order_item.py`）：BOM 三成本已 known 的行，手工 `update_item_costs`/`refresh_costs` 不再用 Item Price/物流价覆盖。
5. **毛利汇兑**（`calculate_profit`）：订单金额/平台费按 `exchange_rate` 折成 CNY 后再减 BOM 成本；避免 USD 收入直减 CNY 成本。

## Verification

生产 `OS-483424629` 重算后（`order_sync.update_item_cost`）：

| 字段 | 值 |
|------|----|
| cost_rollup_status | known |
| total_item_cost | 264.2882（31.316 + 232.972212） |
| first_leg_cost | 10.004 |
| item_cost / shipping_cost | 264.2882 / 10.004 |
| sx_shipping_cost / first_freight / valuation_rate | 31.316 / 10.004 / 232.9722 |
| item_cost_status / shipping_cost_status / cost_status | known / known / known |
| split_package_factor_status / refresh_status | default_one_non_split / ok |
| gross_profit | 468.8513（收入 USD×6.8562 折算后） |

全库计数：unknown 9,290 → 9,289；known 0 → 1；blocked 2,102 不变，确认未全量回填。

## Boundaries

- 历史 4,276 个 `custom_split_package_cost_factor=0` 不批量改写；代码按 1 处理。字段默认值应为空（未填写），不是 0。
- 全量 9,289 张 unknown 未处理，需另立范围做只读影响统计与分批回填。
- 显式拆包系数（0.5/0.25/…）仍按原值仅在成本金额上乘一次；`>1` 仍拦截。
- 真实拆包行若存在 0 配置会按整件计——按业务确认口径，出现时通过补主数据解决。

## References

- 应用内文档：`tongtool_integration/docs/split_package_cost_factor.md`、`README.md`（成本计算逻辑）。
- 修复提交：`b2c6ff1`（因子 + BOM 状态 + 汇总）、`9af36a6`（毛利汇兑）。
- 历史提交：`07a6878`（2026-11-06 把 `<=0` 改为严格，refs #20）。
- 相关：`docs/reference/tongtool-order-canon/`（三成本口径）、`docs/solutions/workflow-issues/` 下的通途成本记录。

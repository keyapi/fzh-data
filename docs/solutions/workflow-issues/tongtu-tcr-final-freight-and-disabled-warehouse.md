---
okf: v0.1
type: Reference
title: 通途订单尾程改以 EN TCR「最终尾程费用」为准 + 停用仓整类丢失要保留 + 重复/缺失门禁
date: 2026-12-04
category: workflow-issues
module: tongtool_order_cost
problem_type: workflow_issue
component: tooling
severity: high
symptoms:
  - "9 月尾程/利润与财务口径对不上：旧版本尾程偏高（9 月 self 运费多算约 7 万）"
  - "新导出的通途订单丢了 FZH-DANEEY-成品仓/半成品仓 整类（9 月才停用，7/8 月是真实发货仓）"
  - "拆分后同一件被重复计价 / 整套成本缺失 / 普通品成本=0 无门禁拦截"
root_cause: "尾程用的是通途物流商运费旧快照而非 EN 最终尾程；12-04 通途导出把 9 月才停用的真实发货仓整类排除；缺重复/缺失门禁"
resolution_type: fix
tags: [tongtu, freight, en-tcr, disabled-warehouse, gates, gsheet, invoice-caliber]
---

# 通途订单尾程改以 EN TCR「最终尾程费用」为准 + 停用仓保留 + 重复/缺失门禁

## Problem
7-9 月基础表（self/FBA/merged）与财务/老板提成口径对不上，三类根因：
1. **尾程口径**：需要以 EN TCR（Tongtool Cost Review）的 `最终尾程费用` 为准（≈通途物流商运费，含少量历史预估回填）。
2. **停用仓丢失**：`FZH-DANEEY-成品仓/半成品仓` 是 **9 月才停用**的真实对外发货仓；12-04 的通途订单导出把它们**整类排除**，若直接用，7/8 月会少掉整批行（7 月 454 行、8 月 292 行）。
3. **重复/缺失无门禁**：拆分后同一件被重复计价、整套成本缺失、普通品成本=0 这类错误没有失败拦截。

## Symptoms
- 9 月 self 运费旧版偏高（约 423,669，含陈旧尾巴），修正后 350,354.47。
- 7/8 月新导出比旧宇宙少行（仅是新导出为旧全量的严格子集，old_only=0）。
- 门禁只报不拦时，整套+组件都计价、整件成本缺一截可以静默写进 GS。

## What Didn't Work
- 直接拿「12-04 通途导出」当宇宙：把 9 月才停用的两仓整类丢了。
- 拿旧「只有一次导出」的两仓尾程：7 月两仓运费出现过 0 vs 26,077 的口径漂移（不同导出日期 09-03 vs 10-10）。
- 只看「物流商运费」列：它不是最终尾程（缺历史预估回填）。

## Solution
1. **尾程源替换**：`scripts/build_raw_from_tcr.py` 把 EN TCR 预估尾程 xlsx（表头第 0 行，含 `最终尾程费用`）转成 build 用的 raw，令 `物流商运费 := 最终尾程费用`（空则回退原值）。build 里「运费=组内物流商运费之和」「尾程运费守恒（物流商运费）」门禁自然对最终尾程成立。
2. **保留停用仓（7/8 月）**：用「旧全量 EN 结果（含两仓）+ 非停用行用 12-04 最新 EN 覆盖」做**结果级合并**（`..._含两仓_*.xlsx`）当宇宙，再 `build_raw_from_tcr` 生成 `raw_<月>_tcrfull.csv`；9 月行集一致直接用。
3. **新增门禁（build_tabs）**：R1 整套+组件都计价→**fail**；整套成本缺失→**fail**；普通品成本=0→**fail**；R2 同单+同 SKU 多行→**仅统计不拦**（多包裹/多件正常，不宜误杀）。
4. **整套/组件归零**只按 `config/whole_component_relations.csv`（当前仅 KS0405 躺椅+脚凳），逐单核验整套计一次、脚凳=0。

## Why This Works
- 运费守恒门禁把 self 运费 Σ 与 raw `物流商运费` Σ 对齐；把 raw 的该列换成最终尾程后，「守恒」自动等价于「对最终尾程守恒」。
- 停用仓是真实发货，不能用新导出的「当前启用仓」替代历史月；结果级合并保证旧行不丢、新行用最新值。
- 9 月 self 比完整 TCR 少 248.41，正好是 `special_orders_202609.csv` 里齐确认的两笔全额退款/丢件单（DY-LAPW-25883 163.32 + DY-LAPW-25909 85.09）；门禁按 filtered（剔特殊订单后）对比 diff=0 自洽。

## Prevention
- 写回用 `gs_full_replace.py`：manifest 哈希门禁 + 键漂移门禁 + 写后逐格回读（readback 0 才成功）；主表 7/8/9 三表 readback 0。
- 任何「新导出 vs 旧宇宙」先做 old_only/new_only 对账，确认不是整类丢失。
- 争议月（如 7-9）重算后请 Codex 独立复核：EN 映射、利润恒等式、运费守恒、整套/组件无重复、SET4 无残留。

## Related
- `docs/solutions/workflow-issues/tongtu-split-merge-writeback-cost-rules.md`（拆分/整套/件数/写回五类错误）
- `docs/solutions/workflow-issues/tongtu-missing-finished-bom-zero-shell-cost.md`（皮壳=0 成品 BOM 缺失）
- `docs/solutions/workflow-issues/tongtu-order-universe-invalid-split-fba.md`（作废原单/拆分子单/原始表 vs FBA 销量表口径）
- `tongtool_order_cost/AGENT_HANDOFF.md` 2026-12-04 段
- `tongtool_order_cost/scripts/build_raw_from_tcr.py`

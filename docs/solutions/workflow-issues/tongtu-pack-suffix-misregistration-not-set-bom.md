---
okf: v0.1
type: Reference
title: 平台名「X件套」≠ 组合装：通途产品名误导 + 平台 SKU 后缀错登记导致少计（SET4 误建回滚）
date: 2026-12-04
category: workflow-issues
module: tongtool_order_cost
problem_type: workflow_issue
component: tooling
severity: high
symptoms:
  - "把一个平台名带「4件套」的一体化产品误判成 4 件组合装，为它新建 SET4 物料/BOM 并挪通途 SKU"
  - "改动后主表 7-9 月皮壳成本被抬高（约 +22,470），已写进 Google Sheet"
  - "用「通途发货数量=1」反推只发了 1 件，结论与真实不符"
root_cause: "信了通途产品名称里的「4件套」字样；把「多件套件」的结构判据放在产品名而非通途 SKU 后缀/登记上；误以为通途发货数量一定等于件数"
resolution_type: fix
tags: [tongtu, set-bundle, 4pcs, customer-items, ref-code, gsheet, misregistration]
---

# 平台名「X件套」≠ 组合装：通途产品名误导 + 平台 SKU 后缀错登记

## Problem
给老板复核 7-9 月「特殊规则提成数据」时，发现「欧式床头靠枕-花边款」的平台名带「4件套」。当时据产品名把它当成「4 件一套的组合装」，据此：
1. 在 EN 新建了 10 个 `KS0321-HLR-<尺寸>-SET4-<颜色>` 物料 + BOM；
2. 把这些通途 SKU 从「原单品物料」挪到 SET4 物料；
3. 改本地 en_items / bom / ref_map，重算并把皮壳 +22,470 写进主表 GS。

用户纠正：**这是一体化单品，一个通途 SKU 就是 1 个整体销售单位；`TT0031143K0063837 → KS0321-HLR-194-GINGER` 就是对的**。「4件套」只是产品名/平台标题，不是结构。

## Symptoms
- 主表 7-9 月皮壳被污染（约 +22,470），且已写回 GS；EN 出现本不该存在的 SET4 物料。
- 试图用「通途发货数量=1」证明「只发 1 件」——在 SKU 登记本身错误的前提下，数量不可信，结论不成立。

## What Didn't Work
- **按通途产品名称判套件**：产品名是营销描述，会写「4件套 / 3PCS / 12PCS」，与实际结构无关。用户原话：「通途产品名称也可能误导」。
- **按单行通途发货数量反推件数**：当平台 SKU 被错登记到「无后缀单件 SKU」时，数量=1 是因为登记错，不代表物理只发 1 件。
- **把「多件」等同于「要拆成 N 行 × 单价」**：一体化产品本来就是一整件，拆了对账反而错。

## Solution
1. **回滚**：EN 把 12 个通途 SKU（GINGER/OFFWHITE/GREY × 140/200/153/194）挪回各自单品变体、删掉新建的 SET4 物料/BOM/属性值（`-SET4` 仅保留既有的 KS0141 科技布系列）；GS 主表用「未打补丁」的 en_items/BOM/ref_map + 修正 raw 重算重写，readback 0。
2. **件套判据改为看平台 SKU 后缀与登记，不看产品名**：
   - 平台 SKU 带 `-4PCS / -2pC / -3pC / -12PCS / -2pcs …` 后缀的，才是「可能是多件套件」的候选；
   - 无后缀的一体化产品（如欧式床头靠枕-花边款）按**单品**计价；
   - 真多件的判定看**通途/EN 是否把平台 SKU 登记到一个 `-4pcs` 套件 SKU**，而不是看标题。
3. **登记错误 → 记下来、下月再修**：本次发现两例登记错误（金额小但口径错），不强行在本月改：
   - 7 月 `SUS-RBQW-Beige60-4pcs` 现挂在单件 `TT0031085K0063341`，应为 `TT0031085K0063341-4pcs`；
   - 9 月 `SUS-RBQW-DM-Grey90-4pcs` 通途记 `TT0031086K0063344-4pcs`，应对应一个「套件」物料。
4. **整套/组件归零**只按登记的 `config/whole_component_relations.csv`（当前仅 KS0405 躺椅+脚凳），逐单确认整套计价一次、脚凳=0、无重复/无丢失（7/8/9 异常组 0）。

## Why This Works
结构在 SKU/登记，不在标题。`customer_items.ref_code`（子表）才是通途 SKU ↔ EN 物料的单一事实源；平台标题只是展示。先回归「这个通途 SKU 实际登记到哪个物料」，再谈件数。

## Prevention
- 遇到「N件套/N PCS」先查：平台 SKU 是否有 pack 后缀？通途/EN 是否登记到 `-Npcs` 套件 SKU？两者都没有 → 按单品。
- 月度重算前复核所有「平台名带 `-4PCS/-2pC/-3pC/-12PCS` 且 通途数量 ≠ pack 数」的行，逐个核登记（10 月重算待办，已记 AGENT_HANDOFF）。
- 一旦怀疑产品名误导，**先回滚到未改主数据、用未打补丁输入重算**，再用 Codex 独立复核，别在主数据上边改边猜。

## Related
- `tongtool_order_cost/AGENT_HANDOFF.md`（2026-12-04「已知问题（待办，下次算 10 月处理）」段）
- `docs/solutions/workflow-issues/tongtu-split-merge-writeback-cost-rules.md`（整套/组件、件数、写回）
- `docs/solutions/workflow-issues/tongtu-order-universe-invalid-split-fba.md`（作废原单/拆分子单口径）
- `docs/solutions/conventions/tongtu-split-types-and-presplit-sku.md`
- 项目记忆「EN 客户物料号只登记在子表 ref_code」`customer_items.ref_code` 为单一事实源

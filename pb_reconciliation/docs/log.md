---
okf: v0.1
type: Log
title: pb_reconciliation 变更日志
tags: [pb, reconciliation, log]
timestamp: 2026-08-14
---

# 变更日志

## 2026-12-03（202611 月包）

- **执行**: 9 个日文件夹先归入 `202611/`，`merge_invoices.py --month 202611 --dry-run` 逐日对 txt 全 ✔，再 `--write` 生成 `PB invoice 合并 202611.csv`（299 张 / $20,766.81）。
- **钉钉**: 9 个结日行 + 10 个附件（9 个日 CSV 升序，月合并垫底）；提交后回读，表单金额、附件顺序与本地文件一致。

## 2026-11-02
- **惯例**: 钉钉销售收款确认单的 PB 月包——表单只按结日一行（新平台 / PotteryBarnUS / USD），**不要**填月度总金额行。日 CSV 按升序附上后，最后再附 `merge_invoices.py` 产出的 `PB invoice 合并 YYYYMM.csv`（新财务要整月一份）。日文件夹须先归进 `YYYYMM/`。详见 `docs/solutions/conventions/pb-dingtalk-receipt-monthly-package.md`。
- **交叉**: 摘单后 CSV 丢表头会让下游少读一张票（金额碰巧相同时更像「多删了一张」）——正文在 PR #297 `pb-invoice-csv-header-loss.md`，合并前不要在 main 当已存在。

## 2026-09-23
- **改造**: `reconcile_pb.py` 纳入范围改为**整月口径** —— 锚点(`Notes!B2`)之前的日文件夹跳过，
  其余全部纳入（不再「首个 0 付款即停」）。跳过的文件夹逐日校验其发票都已在表内，防止「跳过」变「漏数」。
  财务自本月起要整月；代价是未付张数变多（0831 等还没到账期的也计入）。
- **新增**: 扫描硬校验——`<日文件夹>/invoice/` 里有 csv 但无一匹配 `invoice*.csv` → 报错退出并列出目录下所有 csv。
  只看日文件夹的 `invoice/` 一层（`<日文件夹>/878/invoice/` 补充子目录不查，其内容与主导出重复）。
- **修正**: Notes 区块行号不再写死（旧代码把差额行钉在 R86）。未付 87 张时「异常」区块会被推到 R145，
  差额行改为 `he + 2 + len(abn_rows)` 动态定位，清空循环上界同步。
- **变更**: `UNPAID_NOTES` 内联字典 → `UNPAID_NOTES_FILE`（JSON 侧载，缺失视为无备注）。未付张数整月口径下常态几十张，内联太长。
- **成果**: 生成 `…20240430-20260922_20260923_164417.xlsx` —— 付款追加 377 行（08/17–09/22）、
  发票追加 930 行 / 459 张（202607 剩余 + 全部 202608 至 0831）；绿 5 张 / $179.94、黄 87 张 / $5,042.50；
  差额 `-227.50 + 5042.50 = 4815.00`（LibreOffice 重算核对 `=G2-H2` 一致）。
- **核查**: 87 张未付全部用 `ups_track` + UPS 官方 Track API 批量查（86 已交付 / 1 未交运）。
  `INV0580626000011890` 是**无货未发**（UPS 停在"建了标签但未收件"；11 月中到货，钉钉 8 月底已提交，暂不处理）。
- **修复数据**: `20260730\invoice\invocie x37 ….csv` → `invoice x37 ….csv`（拼写错误被 glob 静默漏掉 37 张 / $2,232.28）。
- **修复历史文件**: 重跑 `merge_invoices.py --month 202607 --write --force` → 230 张 / $13,182.52 变
  **267 张 / $15,414.80**（9 天小计与 `invoice/*.txt` 全对上）；旧文件留证 `PB invoice 合并 202607 缺37张作废.csv`，需重发财务。
- **文档**: 新增 workflow §3（整月口径）/§3b（扫码硬校验）/§10（UPS 批量核查）/§11（LibreOffice 重算核对）；
  补「核对 H2 别用 Python 裸加」陷阱——`I` 列有 2 个手写公式单元格（合计 386.86），无缓存值时裸加会正好少这个数。

## 2026-09-22
- **新增**: `merge_invoices.py` — 月度 invoice CSV 合并（各日 `invoice/invoice*.csv` → 一个月一个文件，交给财务）。
  规格逆向自 2026-08-24 手工产出的 `202607/PB invoice 合并 202607.csv`，**逐字节复现**（122,218 bytes 完全一致）。
- **校验**: 未匹配防护——日文件夹有 `invoice/` 但一层内没有 `invoice*.csv` 时硬报错，并列出该目录下的 `.csv`。
  这正是上个月 `20260730` 被静默漏掉的原因：文件名把 `invoice` 拼成了 `invocie`，glob 没匹配上，
  合并文件少了 37 张 / $2,232.28。新增 `--base` 便于指向副本做回归验证。
- **成果**: 生成 `202608\PB invoice 合并 202608.csv` — 10 个日文件夹 / 563 数据行 / 278 张发票 /
  `Invoice Total`(H 行) 合计 **$15,560.90**；每天与各自 `invoice/*.txt` 手工小计全部对得上。
- **新增**: AGENT_HANDOFF「4d. 月度 invoice 合并」、reference/workflow.md 月度步骤加一步。
- **新增**: `merge_invoices.py` — 月度 invoice CSV 合并（各日 `invoice/invoice*.csv` → 一个月一个文件，交给财务）。
  规格逆向自 2026-08-24 手工产出的 `202607/PB invoice 合并 202607.csv`，**逐字节复现**（122,218 bytes 完全一致）。
- **校验**: 未匹配防护——日文件夹有 `invoice/` 但一层内没有 `invoice*.csv` 时硬报错，并列出该目录下的 `.csv`。
  这正是上个月 `20260730` 被静默漏掉的原因：文件名把 `invoice` 拼成了 `invocie`，glob 没匹配上，
  合并文件少了 37 张 / $2,232.28。新增 `--base` 便于指向副本做回归验证。
- **成果**: 生成 `202608\PB invoice 合并 202608.csv` — 10 个日文件夹 / 563 数据行 / 278 张发票 /
  `Invoice Total`(H 行) 合计 **$15,560.90**；每天与各自 `invoice/*.txt` 手工小计全部对得上。
- **新增**: AGENT_HANDOFF「4d. 月度 invoice 合并」、reference/workflow.md 月度步骤加一步。

## 2026-08-14
- **修正**: `tm_commission.py` Notes G2-J2 水平居中、I2 佣金率显示 5%（0% 格式）；Invoice to PB 首行加筛选（Record Type X列 过滤为 H，隐藏 D 重复行）、未付发票 H 头行黄底标记。
- **新增**: `visual_check.py` — Excel 渲染视觉自查工具（xlsx sheet → PNG → qwen-vl-plus/OpenRouter VL 描述），供非多模态模型（如 deepseek-v4-flash）自查格式。需 `DASHSCOPE_API_KEY` 或 `AI_API_KEY` 环境变量。
- **修正**: `tm_commission.py` Notes 样式——表头 A1-F1 浅紫底+自动换行、A2-F2 无背景右对齐、**G2 黄底/H2 红底**（金额 $ 格式）、已付区块绿底、未付区块黄底、全 Arial、参考列宽行高。
- **修正**: `tm_commission.py` Invoice to PB 改为**结转模型**——排除上轮已付（已结算）发票，上轮未付结转全保留；发票范围 [min(结转日, 首付款日), 末付款日]。P1 本轮未付=0（04/09/04/17 上轮已付不再列）。生成合并账期 `20260519-20260718`（佣金 $1,151.42）。
- **新增**: `tm_commission.py` — TM 佣金结算表生成（从给财务表过滤账期付款 + 按天截止发票，英文 Notes、5% 佣金、付款总额硬校验）。生成 `20260519-20260618`（佣金 $709.29）、`20260619-20260718`（佣金 $442.14）。
- **修正**: 文档里发票日期表述改为"PB 侧发票日期只可能等于或晚于我方（按 UPS 实际发货确认），不可能早"。
- **初始化**: 创建 OKF bundle（index.md / log.md / reference/）。
- **新增**: `reconcile_pb.py` — PB 对账表月度更新脚本。追加付款到 PB Remittance Advice、追加发票到 Invoice to PB（截止首个 0 付款文件夹）、更新 Notes 汇总日期、双开票映射（1541→1530）、不重不漏硬校验、时间戳新文件输出。支持 `--dry-run` / `--write`。
- **新增**: 颜色标记（本轮未付黄底 / 之前未付本轮已付绿底 FF92D050）+ Notes 两个区块显式填色（修复样式继承被清空的问题）。
- **新增**: `UNPAID_NOTES` 配置 — 本轮未付发票写 UPS 实际发货日/交付日/跟踪号备注。
- **新增**: AGENT_HANDOFF.md / README.md / reference/workflow.md / reference/ups-delivery-check.md。
- **成果**: 生成 `...20260813_20260814_171350.xlsx`（507 付款 + 999 发票行）；5 张未付经 UPS 核查为迟发（交付 07/23–08/04 晚于 8/13 账期截止），顺延下账期。

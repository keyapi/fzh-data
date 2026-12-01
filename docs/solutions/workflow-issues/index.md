---
okf: v0.1
type: Index
title: workflow-issues 索引
description: 工作流类已解决问题
tags: [workflow-issues, index]
---
# workflow-issues

| 文档 | 说明 |
|------|------|
| [key-test-login-hook-and-prod-test-divergence.md](key-test-login-hook-and-prod-test-divergence.md) | key_test 每次登录写元数据（~0.75–1.05s）+ 猴补丁核心报表；生产 `production-backup` 与测试 `main` 割裂 |
| [mcp-to-chatgpt-bringup-lessons.md](mcp-to-chatgpt-bringup-lessons.md) | 把 FAC / 赛狐 / NAS 三个 MCP 接上 ChatGPT 的方法与四个教训 |
| [fedex-track-batch-query.md](fedex-track-batch-query.md) | FedEx 官方批量 Track + 账号/组织恢复 + 三条教训 |
| [sellfox-inventory-sync-cost-drift.md](sellfox-inventory-sync-cost-drift.md) | 用库存调整单同步数量会让成本越来越改不动 —— 成因与三个选项 |
| [sellfox-incentive-cost-adjust-2026-09.md](sellfox-incentive-cost-adjust-2026-09.md) | 特殊规则改赛狐入库成本执行记录 —— 下调受批次剩余货值封顶，越消耗越改不动 |
| [sellfox-cover-combo-create-ops.md](sellfox-cover-combo-create-ops.md) | 三角皮壳 PK# 组合代理批量创建（不是 EN 套件） |
| [soft-wall-combo-batch-staging.md](soft-wall-combo-batch-staging.md) | 软包墙围 EN 套件/赛狐组合商品批量分阶段创建 |
| [zipper-combo-batch-staging.md](zipper-combo-batch-staging.md) | 拉链款无捆绑SKU 合成客户物料号并批量创建组合 |
| [flex-headboard-combo-batch-staging.md](flex-headboard-combo-batch-staging.md) | 灵活拼接床头板单变体多数量档批量创建组合 |
| [support-pad-combo-reconcile.md](support-pad-combo-reconcile.md) | 沙发支撑垫存量 EN 套件补齐客户物料号与赛狐组合 |
| [combinable-sofa-combo-batch-staging.md](combinable-sofa-combo-batch-staging.md) | 可组合扶手沙发双子件套件批量创建 |
| [deep-sofa-combo-batch-staging.md](deep-sofa-combo-batch-staging.md) | 深卧单人沙发椅双色组合套件批量创建 |
| [retro-sofa-combo-batch-staging.md](retro-sofa-combo-batch-staging.md) | 复古造型大体量沙发四模块组合套件创建 |
| [outdoor-pad-combo-batch-staging.md](outdoor-pad-combo-batch-staging.md) | 户外托盘垫套装组合批量创建 |
| [fringe-sofa-combo-batch-staging.md](fringe-sofa-combo-batch-staging.md) | 弧形流苏沙发单件整沙发组合创建 |
| [comma-sofa-combo-batch-staging.md](comma-sofa-combo-batch-staging.md) | 逗号组合沙发三模块组合套件批量创建 |
| [triangle-set-combo-batch-staging.md](triangle-set-combo-batch-staging.md) | 三角有扣套装（三角靠枕 + 50cm 圆枕）组合批量创建 |
| [en-channel-account-gsheet-sync.md](en-channel-account-gsheet-sync.md) | Google 表渠道账号同步到 EN Channel Account（人变才加行，Amazon 九国） |
| [tongtu-warehouse-rename-reconciliation.md](tongtu-warehouse-rename-reconciliation.md) | 通途发货仓库改名后三处对账登记（通途→ERPNext→财务共享表） |
| [ostkus-account-reconciliation.md](ostkus-account-reconciliation.md) | OSTKUS 账期与 EN Tongtool Order 对账 |
| [walmart-account-period-sellfox-api.md](walmart-account-period-sellfox-api.md) | Walmart 账期走赛狐 API 直拉；平台费口径结案（差额=沃尔玛补贴×15%） |
| [pb-reconciliation-monthly-update.md](pb-reconciliation-monthly-update.md) | PB 对账表月度更新脚本化（整月纳入口径 + 扫码硬校验 + 对账单/台账双向核对 + UPS 批量核查） |
| [tongtool-sku-rename-gsheet-remap.md](tongtool-sku-rename-gsheet-remap.md) | 通途主档改名后对齐订单 Google Sheet |
| [search-first-before-implementing.md](search-first-before-implementing.md) | 先搜再造：官方/项目文档 → 内部约定要搜代码 → 第三方方案要抄功能清单 |
| [erpnext-version-api-compatibility.md](erpnext-version-api-compatibility.md) | ERPNext 跨版本 API 兼容 |
| [erpnext-so-closed-unshipped-and-unstarted-work-orders.md](erpnext-so-closed-unshipped-and-unstarted-work-orders.md) | 已关闭却未发货的死单 + 工单进度不可信（子表反查父单的 API 铁律） |
| [pb-out-of-stock-notification-and-zero-stock-orders.md](pb-out-of-stock-notification-and-zero-stock-orders.md) | PB 断货通知与 0 库存订单处理（PO→Tongtool Order 映射、UPS 才算真发、补发加后缀 `-N`、三个反直觉陷阱） |
| [pb-partial-package-unshipped-invoice-paid.md](pb-partial-package-unshipped-invoice-paid.md) | PB 部分包裹未发：shipment 看 `Pack Level Carrier Tracking ID`、已付发票不重开、旧 UPS 标签 90 天与从 Packslip 提取 |
| [pb-orders-tongtool-import-and-wxp-handoff.md](pb-orders-tongtool-import-and-wxp-handoff.md) | PB 订单导入通途（模板/渠道/账号）、先选销售渠道再本页全选重新核查、钉钉交接 WXP |
| [cargo-location-tracking-source-reliability.md](cargo-location-tracking-source-reliability.md) | 「货物到哪了」查询方法：四个数据源可靠性分级 |
| [amazon-account-period-late-submission-audit.md](amazon-account-period-late-submission-audit.md) | Amazon&新平台账期「提交异常/迟交」审计方法与规则 |
| [workflow-copy-prod-to-test.md](workflow-copy-prod-to-test.md) | 从生产系统复制 Purchase Receipt 工作流 V3 到测试系统 |
| [pb-stockout-post-shipment-closed-loop.md](pb-stockout-post-shipment-closed-loop.md) | PB 打单后才发现无货的闭环：invoice 总额写文件名 / NotUsed 备份 / H+D 整块删、邮件回复成链、EN Bin 与 SO 未交量都不能当库存、**restock date 必须先查 EN SO/生产/DN + 钉钉头程 + 通途采购在途**；**对外邮件先审后发、不写内部生产/采购/资金信息；SO delivery date 不能单独推 ETA（至少 3 个月安全预估）** |
| [pb-replenishment-sizing-from-sales.md](pb-replenishment-sizing-from-sales.md) | PB 补货量估算：美中 Daneey 口径与仓名族、通途订单表读法、剔除断货月、在途看通途采购单、交付用 Excel 结论打头 |
| [sps-portal-ia-akn-operations.md](sps-portal-ia-akn-operations.md) | SPS 门户 IA/AKN 操作：**先判断要不要重发 AKN**（读 Order 的 Ship No Later 比计划到货日；原 ACK 表头日期常为空）、AKN 重发与交易列表核验、**部分缺货 PO 只对缺货行做 Date Rescheduled**、**新 SKU 进 IA 的 Item Sourcing→Auto Sourcing→模板链路**、**IA 模板入口（列表 Create New，不是模板文档页）与 Handsontable 只认真实键盘事件**、IA 是「发送日+7」单日报告所以要逐天批量补发 |
| [pb-invoice-csv-header-loss.md](pb-invoice-csv-header-loss.md) | PB invoice CSV 摘单丢表头：行筛选必须保留第 1 行；金额校验对「同额两票」有盲区，交付前要断言表头/张数/逐行差异 |

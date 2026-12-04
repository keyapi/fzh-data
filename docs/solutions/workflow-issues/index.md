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
| [en-sales-order-companion-button-to-app.md](en-sales-order-companion-button-to-app.md) | SO 配套内胆按钮：异步未完成就 save + clear_cache 丢行(300 皮壳仅 250 内胆)；逐行贴 PK、幂等、BOM 成本价(valuation_rate)、明确保存回执；DB 脚本迁 app |
| [amazon-period-source-corrections-and-e2e-gate.md](amazon-period-source-corrections-and-e2e-gate.md) | E2E 复核发现源定稿错数/错账号；修正凭据 + corrected 副本、写前硬门禁、run manifest、人民币补列 |
| [amazon-period-cross-bucket-attachment-misfile.md](amazon-period-cross-bucket-attachment-misfile.md) | 同一结算 txt 被放进另一账期桶（JohnaUS 7 月副本混入 8 月）；按结算号 + 内部区间拦截、跨桶台账 |
| [amazon-period-pipeline-audit-fixes.md](amazon-period-pipeline-audit-fixes.md) | 账期管道审计修复：txt md5 去重（少算 1,933.63）、FBA 过滤键（多扣 68,340.24）、Tax 别名、审批过滤、RAW 写表、verify 硬关卡 |
| [amazon-period-tax-rerun-without-agent.md](amazon-period-tax-rerun-without-agent.md) | 自己重跑 Tax：只改桶名和汇率列；脚本不补 txt；别名读本地 JSON 快照 |
| [amazon-period-colab-export-keep-approval.md](amazon-period-colab-export-keep-approval.md) | 核算定稿须 `keep_approval` + 可选迟交 `--exclude-keys`；旧定稿易多行 |
| [dingtalk-attendance-export-runbook.md](dingtalk-attendance-export-runbook.md) | 钉钉管理后台考勤导出：入口、权限、考勤组范围、单月限制、下载与核对 |
| [tongtu-split-merge-writeback-cost-rules.md](tongtu-split-merge-writeback-cost-rules.md) | 拆单合并成本写回五类错误：组行匹配、件数翻倍、产品族（PP棉/海绵）、订单号截断、审计口径；8/9 月 0/0 失败 |
| [tongtool-special-rule-ref-priority-and-bom-caliber.md](tongtool-special-rule-ref-priority-and-bom-caliber.md) | 换表后参考值优先；FBA 二次/绍兴换列；旧 9/3 BOM 参考值遇到新 BOM 会把扣减翻成增加 |
| [supply-sku-segmentation-and-stockout-evidence.md](supply-sku-segmentation-and-stockout-evidence.md) | 供应分型先排费用/组件，再按成品/半成品/皮壳分型；PJ 检查点不是每周；Jeck 表是成本表不是促销 |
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
| [cargo-location-tracking-source-reliability.md](cargo-location-tracking-source-reliability.md) | 「货物到哪了」查询方法：四个数据源可靠性分级 |
| [amazon-account-period-late-submission-audit.md](amazon-account-period-late-submission-audit.md) | Amazon&新平台账期「提交异常/迟交」审计方法与规则 |
| [workflow-copy-prod-to-test.md](workflow-copy-prod-to-test.md) | 从生产系统复制 Purchase Receipt 工作流 V3 到测试系统 |
| [tongtu-order-universe-invalid-split-fba.md](tongtu-order-universe-invalid-split-fba.md) | 通途订单全集：作废原单、拆分子单、原始表与 FBA 销量表的口径陷阱 |

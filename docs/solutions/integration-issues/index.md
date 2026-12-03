---
okf: v0.1
type: Index
title: 集成问题
description: 系统集成相关问题的解决方案索引
tags: [integration, solutions, index]
---

# 集成问题

| 日期 | 标题 | 文件 |
|------|------|------|
| 2026-12-03 | FAC Chat 横幅点开关后 /copilot 404 —— Node 18 < 22.12 导致 UI 未构建，且 FAC Chat 是 FAC Cloud 付费 SaaS（no BYO-LLM） | [fac-chat-copilot-404-node-build.md](fac-chat-copilot-404-node-build.md) |
| 2026-11-24 | 赛狐官方 MCP 换协议——子账号 X-MCP-Key 开通 + 元工具发现目录（零副作用验证写能力） | [sellfox-mcp-subaccount-key-metatool-protocol.md](sellfox-mcp-subaccount-key-metatool-protocol.md) |
| 2026-11-23 | Google 按具体 IP 判地区——日本节点仍跳 google.com.hk，换节点才有用（同 ASN 不同 IP 结论相反） | [google-geoip-per-ip-hk-redirect-node-selection.md](google-geoip-per-ip-hk-redirect-node-selection.md) |
| 2026-11-19 | Amazon 结算报告 V1/V2 与 XML：旧格式会让 Tax/FBA 静默少算 | [amazon-settlement-v1-v2-flatfile.md](amazon-settlement-v1-v2-flatfile.md) |
| 2026-11-19 | 账期币种匹配：全角括号与零宽字符让币种/汇率变空、人民币全 0 | [amazon-period-fx-currency-label-invisible-chars.md](amazon-period-fx-currency-label-invisible-chars.md) |
| 2026-11-11 | 账期 Tax 必须用「每个收款币种一行」的汇率表，别名拆开表会把税额乘多遍 | [amazon-period-tax-fx-alias-multiplies.md](amazon-period-tax-fx-alias-multiplies.md) |
| 2026-11-09 | Amazon 账期 Phase3 写表须用 Spreadsheet ID，勿与 Colab notebook 文件 ID 混用 | [amazon-period-phase3-gsheet-not-colab-id.md](amazon-period-phase3-gsheet-not-colab-id.md) |
| 2026-11-02 | 钉钉原生「销售收款确认单」可用 API 带附件发起 | [dingtalk-oa-create-receipt-with-attachments.md](dingtalk-oa-create-receipt-with-attachments.md) |
| 2026-11-06 | 邮件域名到期 → Gmail 550-5.7.26 拒收：续费≠恢复，注册商≠DNS 托管商；含 RDAP → 权威 NS → 真实 zone 三层排查与自定义 DKIM selector | [email-domain-expiry-gmail-550-5-7-26.md](email-domain-expiry-gmail-550-5-7-26.md) |
| 2026-11-05 | git push 报 `Permission denied (publickey)` —— 密钥没问题，是 GitHub SSH 链路间歇性阻断；含三步判定法与一键 HTTPS 回退 | [github-ssh-intermittent-publickey-denied.md](github-ssh-intermittent-publickey-denied.md) |
| 2026-10-08 | 布局类字段带 in_list_view=1 会让整个 DocType 的元数据写不进去（现象是「每次登录都弹窗」） | [layout-field-in-list-view-breaks-metadata-writes.md](layout-field-in-list-view-breaks-metadata-writes.md) |
| 2026-09-23 | grok-bot（美东）SSH 接入——对称 NAT 下打不成直连，只有经上海跳板有收益（235ms vs DERP 373ms），Vultr 跳板实为绕远路 | [grokbot-ssh-via-shanghai-jump-symmetric-nat.md](grokbot-ssh-via-shanghai-jump-symmetric-nat.md) |
| 2026-09-22 | 重定向用 307 会让浏览器重放 POST —— 退出登录报 405 | [redirect-307-replays-post-405.md](redirect-307-replays-post-405.md) |
| 2026-09-22 | 自建服务接入公司钉钉 OIDC 桥（客户端侧做法） | [dingtalk-oidc-bridge-client-onboarding.md](dingtalk-oidc-bridge-client-onboarding.md) |
| 2026-09-22 | 前缀化反向代理下的登录跳转：`return_to` 必须用浏览器可见路径 | [reverse-proxy-prefix-return-to.md](reverse-proxy-prefix-return-to.md) |
| 2026-09-22 | 承运商批量导入面单的字段长度上限——UPS Reference 35 字符、FedEx poNumber 30（多 SKU 合并后必须主动截断） | [carrier-label-batch-field-length-limits.md](carrier-label-batch-field-length-limits.md) |
| 2026-09-22 | 背贴品名缺失怎么补——通途SKU 在 EN 有两种登记写法，且不在 item_languages 里 | [sku-name-backfill-via-en-customer-code.md](sku-name-backfill-via-en-customer-code.md) |
| 2026-09-21 | Amazon 账期报表只能走赛狐「插件获取报告」——API 不可触发，且文件地址 1 小时过期 | [sellfox-amazon-settlement-plug-only.md](sellfox-amazon-settlement-plug-only.md) |
| 2026-09-18 | 赛狐备货单改「单个头程费用」——无 Excel 路径，只能走私有接口 | [sellfox-restock-headfee-api.md](sellfox-restock-headfee-api.md) |
| 2026-09-18 | 赛狐成本补录单——公开 OpenAPI 只读，创建/审核走内部接口（完整契约实测） | [sellfox-cost-adjust-api.md](sellfox-cost-adjust-api.md) |
| 2026-09-18 | 赛狐调整单写链路——createV2 一步到位，batchConfirmAdjust 只适用「待调整」态 | [sellfox-adjust-order-write-chain.md](sellfox-adjust-order-write-chain.md) |
| 2026-09-08 | CLIProxyAPI `auth_unavailable`：升级、浏览器 OAuth 与真实模型验收 | [cliproxyapi-auth-unavailable-oauth-recovery.md](cliproxyapi-auth-unavailable-oauth-recovery.md) |
| 2026-09-08 | new-api/sellfox-proxy 离职自动封号不可靠——双通道检测加固 | [dingtalk-offboarding-hardening.md](dingtalk-offboarding-hardening.md) |
| 2026-09-07 | GLS 波兰自发货跟踪——公开无鉴权 REST 免账号可行 + 口径坑(日历/脏单元格/返件) | [gls-track-public-rest-calendar.md](gls-track-public-rest-calendar.md) |
| 2026-09-01 | Cursor state.vscdb 膨胀 + Synology Drive 连续备份吃光 C 盘 | [cursor-state-vscdb-synology-cdrive-backup.md](cursor-state-vscdb-synology-cdrive-backup.md) |
| 2026-08-13 | Tongtool ERP2 MCP 接入与双 App 共享限流验证 | [tongtool-erp2-mcp-shared-rate-limit.md](tongtool-erp2-mcp-shared-rate-limit.md) |
| 2026-08-28 | 群晖 NAS 多域名访问 — OpenWrt ACME、DSM 反代与 QuickConnect | [nas-multi-domain-access-openwrt-quickconnect.md](nas-multi-domain-access-openwrt-quickconnect.md) |
| 2026-07-27 | IvyeaOps AI 问答 503 — deepseek-v4-flash | [ivyeaops-assistant-deepseek-v4-model-name.md](ivyeaops-assistant-deepseek-v4-model-name.md) |
| 2026-07-24 | FZH 统一 AI 接入方案 — 选型结论 | [fzh-unified-ai-access-conclusion.md](fzh-unified-ai-access-conclusion.md) |
| ChatGPT Edu 账号 CLIProxyAPI 429 限流机制调研 | [chatgpt-edu-cliproxyapi-429-rate-limit.md](chatgpt-edu-cliproxyapi-429-rate-limit.md) |
| 钉钉 SSO 登录 new-api（OIDC Bridge 桥接方案） | [dingtalk-sso-new-api-oidc-bridge.md](dingtalk-sso-new-api-oidc-bridge.md) |
| 2026-10-17（2026-11-09 补） | 通途SKU↔EN物料 权威映射（子表 customer_items.ref_code；组件多对多、完整 SKU 唯一）+ gsheet 源头修正 | [tongtu-en-item-mapping-and-gsheet-source-fix.md](tongtu-en-item-mapping-and-gsheet-source-fix.md) |
| 2026-11-05 | FBA SKU 别名归一化、KS0001 优先与 EN 客户物料号登记 | [tongtu-fba-alias-normalization-registration.md](tongtu-fba-alias-normalization-registration.md) |

---
okf: v0.1
type: Log
title: sellfox_settlement 变更日志
tags: [sellfox, amazon, settlement, okf, log]
---

# 变更日志

## 2026-11-20
- **新增账期业绩报表口径**：`账号-按应收`（26 列）按 渠道账号 落 7/8/9 月普通簿与 `-特殊规则` 簿；收入=OA 账期 04–03、成本=当月 `写回`（自发货按发货日、FBA 按付款/销售日）；`应收业绩=应收−四段成本−附加费−Tax`，`剔预留业绩=销售额−费用−四段成本−附加费−Tax`；两列主业绩放附加费右边。→ `../docs/solutions/workflow-issues/amazon-period-performance-report-pipeline.md`
- **1.7.0 本地复刻**：只认 `和财务部共享/黄-特殊规则-订单改销售额成本`；用 Colab cell22 原代码重建 `df_order_pre` 后 exec，写 `特殊规则-写回YYYY年M月…`，原 `写回` 不动；FX 改为 ISO+月份唯一，规则重复执行消除、金额逐列不变。旧下划线 `特殊规则_写回…` 为过时快照，禁用。
- **全链路门禁**：新增 13 类门禁（账号覆盖/别名唯一/merge 基数/运营人员/币种 FX/金额尺度/成本恒等/预留恒等/Tax 附加费/源新鲜度/规则版本/期间/写前基线），`validate_account_period.py` 202607–09 × normal/special 六组 FAIL 0 / WARN 4；`validate_ingest.py` 独立检查附件 hash、期间、V1/V2、100 倍。三个 GS writer 已改为 clear 前强制校验；202610 普通簿按同方法产出（83 账号/16 人，尾程/费用待补）；2026-11-27 写回更新使成本 −570.00，10 月报表已重算（应收业绩 −15,814.84）；普通簿与特殊规则簿均新增 `运营人员-按应收`（账号表右侧，按运营人员 pivot，7/8/9 为 17/17/18 人）；P2 最小快照 `snapshot_guard.py` 记录源表 modifiedTime + payload sha256，变化即中止；门禁审计另证实规则缺列扩命中、c82 负/净零行删除、差额≤1 自动调最大行。→ `../docs/solutions/best-practices/account-period-data-gates.md`

## 2026-11-10
- **新增 V2 端到端逐步审核**：对照 A2X/Sellerboard/InventoryLab/Finaloop/Nova，逐 15 环节审「取数/币种/费用六块/账户级费用/预留/退款/赔偿/**Deferred(DD+7)**/订单匹配/COGS/头程尾程/广告/分摊/SKU利润/对账」，分级列出高风险缺口（Deferred 未处理、退款月份+未冲COGS、账户级费用未分摊、off-account 广告缺失、尾程 71% 预估）与 9 项 Cursor 待办 → `docs/research/2026-11-10-amazon-v2-endtoend-audit.md`。
- **诊断 84 未匹配 + 退款跨月 + 行业做法**：FBA 67 在 EN 完全没有（**62 个百纳美国未导入**），FBM 17 在 EN 有但**未发货（14 未发、3 个 11 月才发）**——扩更早月份无效；10 月退款 2,190 行/393 单，**约 55% 来自 8/9 月**；settlement=费用/现金真相非 COGS、账户级费用无 SKU 不能过滤、预留金是资产负债表、站外广告缺失；据此给出 V2→运营利润业绩的修订规划（含分摊与必查项）→ 同上文档 §7–§11。
- **修正 V2→订单匹配调研**：通途 `订单号` 各账号前缀不同（`CUS-`/`BJRYECLTUS-`/`BNKCUS-`/`DANEEYUS-`…），须正则提取内嵌 3-7-7 Amazon 单号；按此归一后 **FBM 覆盖 99.4%（3,165/3,184）**，单看 10 月仅 1,826、补 9 月 +1,322（8月+17、7月+0），**约42% 10月记账单为9月发货**；FBA 1,651 单在非FBA文件 0 命中须走 EN → `docs/research/2026-11-10-v2-settlement-to-order-matching.md`。
- **实测 FBA 覆盖**：V2 的 1,652 个 FBA 单直查 EN `tabTongtool Order`（按订单号集合、单次只读 ~34s）命中 **1,583（95.8%，全 order_type=FBA）**，缺 69；合并 FBM 99.4% + FBA 95.8% = **98.2%（4,748/4,836）**，缺口约 88 单进异常。

## 2026-10-10
- **收尾沉淀（ce-okf）**：新增约定 `docs/solutions/conventions/external-questionnaire-via-notion.md`（外部问卷：单份仓库 MD + Notion 访客通道；三条硬边界：MCP 无邀请工具 / 国内需翻墙 / 数据出境只私享）；AGENT_HANDOFF 增 §11，记录技术负责人已答的 **T01—T08** 原话（含 **通途尾程人工导入、导入后次日才显示、一次下载不能跨太久、EN `tongtool_integration` 待完善、报表 FBA 订单不一定在通途**）作为 Codex 接手入口。
- **合并为单份底稿（Notion 可直接导入）**：把填写区重排为 Notion 友好的 4 列表（编号/需确认事项/建议/你的答复+证据）、相对链接改为纯文本仓库路径、`<>` 自动链接改裸 URL，并删除临时派生稿——底稿本身即可导入 Notion，不再有第二份会漂移的副本。
- **新增填写渠道选型调研**：比较让 ZJ 填写问卷的渠道——Notion 公开页+允许编辑（不推荐，公开可编辑且 prompt-injection 风险）、Notion 访客可编辑单页、Notion 原生表单（公开=匿名、不能改自己的回答）、自建局域网表单（最重、仅内网可达）、Google 表单→表格（最贴合现状，已有 SA+gsheets 读取）、钉钉（候选未深入）；结论与来源见 `docs/research/2026-10-10-zj-questionnaire-collection-options.md`。
- **补充 Notion 访客单页实测要点（§2.4）**：核实「完整 MD 导入成页 + 简单表格可转（复杂表格降级、需清理）」「Can edit 即可直接填写（非提交）」「Google/Apple/Microsoft 免费登录」「Free 10 访客够用」「国内访问 Mixed、需翻墙兜底」「Notion MCP 无分享/邀请工具，访客邀请须界面手动」；给出落地流程与'填写区改数据库更好填'的建议。
- **新增分析底稿**：盘点 2026 年 8 月 Amazon 非 V2 月度交易 CSV 与汇总 PDF，记录 65 对文件、13 套本地化表头、零活动及文件名异常，并拆分平台报送收入/退款候选、Amazon 税费、Settlement/银行回款、EN BOM / Tongtool Cost Review 与 FBM/FBA 成本层。
- **重构为 ZJ 可填写底稿**：新增第 2 节填写区——ZJ 决定与证据总表（F01—F20，含 `ZJ 答复/证据链接/适用主体/生效期间/状态` 列）、技术负责人确认表（T01—T08）、税务顾问复核清单；第 1.1 节给出 ZJ 的填写与回传方式、可直接用 AI 工具、不经用户传话；原「待确认问题」清单收并到第 2 节，避免两处口径不一致。
- **修正文件名并给出期间校验结论**：`如森法国2020608.csv`、`如森荷兰2020608.csv` 修正为 `202608`（已核内部交易日期与配对 PDF 均为 2026-08）；明确当前 65 对文件**未发现已证实的下载不完整或期间选错**，「下载不完整/期间选错」仅作为校验结果状态保留。
- **新增渠道账号命名与别名统一（第 4.4 节）**：以 Google 表 `渠道账号（20260521起在此维护）` 为唯一标准源，`{channel_code}{account_code}{region}` 命名、欧洲站点国家后缀、别名只增不改、禁止裸品牌/裸国家码与歧义别名、身份层级与维护方式。
- **扩展成本链表述**：明确 EN Tongtool Cost Review 同时回出产品成本而不只是尾程；FBM 用 `order id + sku`→包裹号接现有尾程流水线；FBA 只补产品成本（+可得头程），履约/仓储费取 Amazon 报表，不叠加 FBM 尾程；保留「Cost Review 完整选路源码不在本仓库、不得杜撰公式」的边界。
- **新增后续实施路线（第 11 节）**：8 阶段交接计划（文件覆盖/账号归一/多语言标准化+PDF 对账/财务口径配置/FBM 成本/FBA 探针与 EN enrichment 接口/Settlement 银行桥/可复跑月度工作簿），供下一个 AI 继续。
- **补充监管与主体边界**：整理 2025—2026 年平台涉税信息报送及申报比对背景，增加北京、深圳和境外法人归属证据矩阵与财税待确认问题；引用深圳市商务局“阳光化”试点公开信息。
- **更新导航**：将分析底稿加入 `docs/research/index.md` 和模块 `docs/index.md`。

## 2026-09-09
- **补齐发现链与 OKF**：调研文加 YAML `type: Research`；新建 `docs/lessons/`（踩坑 Lesson）；`docs/reference/how-we-tested-2026-09.md`（可复跑测试方法+断言）；AGENT_HANDOFF §9 更正钉钉跨月导出已落地事实；AGENTS.md 模块索引 + skill 触发词（迟交/错位/钉钉账期等）；CONCEPTS 钉清两套「账期月」归属；根 `index.md` 经 `scripts/update_index.py` 同步。
- **初始化 OKF bundle**: 建 `docs/`（index.md/log.md）`docs/research/` `docs/reference/`；`AGENT_HANDOFF.md`；`docs/research/saihu-amazon-settlement-autofetch-2026-09-09.md`（从 `docs/research/` 移入）。
- **新增** `docs/reference/settlement-v2-endpoints.md`、`docs/reference/column-mapping.md`、`docs/reference/gsheet-access-and-channel-account.md`——端点/字段、科目映射、谷歌表访问+渠道账号别名规则。
- **文档沉淀**：`docs/solutions/tooling-decisions/amazon-settlement-autofetch-sellfox.md`（ce-compound 知识沉淀+交接）；`docs/solutions/architecture-patterns/account-period-revenue-reconciliation-ecosystem.md`（账期/收款核算生态地图）；`docs/solutions/workflow-issues/amazon-account-period-late-submission-audit.md`（账期迟交审计+规则+最新状态多账期结果）；`CONCEPTS.md` 增「账期/回款核算」术语簇；技能 `sellfox-amazon-settlement` 入 `.agents/skills/`。
- **工具**：`reconcile_amazon.py`（shops/fetch/fetch-custom/candidates/reconcile，`--currency` 取原币）；`audit_late_submission.py`（单文件多账期桶迟交审计，`--platform` 分流）；交叉表 `out/storeName_to_account_candidates.csv`。
- **实测**：赛狐结算中心V2(6月103结算/16.8k明细)、紫鸟插件列式报表(`getPlugPageList type=3`→ZIP→32列CSV) 均取通；赛狐店名↔渠道账号写入共享表；多账期迟交审计跑通(2026-09-09 导出, 全平台1528行/Amazon ~660行)。

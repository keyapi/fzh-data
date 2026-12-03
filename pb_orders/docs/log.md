---
okf: v0.1
type: Log
title: pb_orders 变更日志
tags: [pb, orders, log]
timestamp: 2026-09-22
---

# 变更日志

## 2026-12-03（AKN 批量预判 + 断货 censoring）

- 预检 6 单整单缺货：用 SPS 订单导出 CSV 的 `Ship No Later Date` 与计划到货比较，3 单需改期（重发 AKN，Ship 02/25/2027 / Delivery 03/04/2027，全部 Accepted），3 单原 ACK 已够期不动。批量初筛口径补进 `sps-portal-ia-akn-operations.md` §0。
- 三角靠枕断货历史表（2026-08→11）用逐日库存重建切 censored 区间；新增「准断货空窗」（连续 ≥7 天仅 1 件）与断货区间分开列。方法补进 `pb-replenishment-sizing-from-sales.md` §5。

## 2026-12-01（SPS 部分缺货 AKN + 新 SKU 进 IA + 7 天补发）

- 11 个 PO 的 AKN 重发（Expected 02/25/2027 / Delivery 03/04/2027），交易列表全部 Accepted；
  138462052 仅对 4020032 行做 `Item Accepted - Date Rescheduled`（Ship 02/25、Delivery 03/04），已发运行不动。
- 新 SKU `TT0312673K0064329`（329）/ `TT0312672K0064328`（328）首次进 IA：
  Item Sourcing → Auto Sourcing（39→41 行）→ IA 模板覆盖（329 `0/50/02/25/2027`、328 `100/空`）
  → 补发 `IA20261201-1…-7`（12/01–12/07）全部 Accepted。
- 11/30 批 invoice 已清理：x69/4525.5 → x59/4004.82（10 张整单 + 138462052 的 4020032 行）。
- 文档：SPS IA/AKN §1.1/§2.2、断货闭环 §7/§11、handoff 坑 55–57、pb-orders skill 铁律。

## 2026-11-30（exclude_pos 部署到现网）

- **代码**：`4dc4c0bb`（PR #297 HEAD）`git archive pb_orders` 解到 `/opt/pb-orders`，
  不覆盖 `.env` / `runtime` / `data`；`PB_ORDERS_PIPELINE_VERSION=pb-web-4dc4c0bb`；
  备份 `pb_orders-code.bak-20261130-154746.tar.gz` 与 `.env.bak-20261130-154746`。
- **构建坑**：默认 `PIP_INDEX_URL=https://pypi.org/simple` 在国内下载卡了 20 分钟；
  用 `--build-arg PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/` 重建成。
  `up -d --no-deps pb-orders-web pb-orders-worker`，redis 未重启。
- **验收**：`/pb/api/v1/healthz` → `{"status":"ok"}`；OpenAPI 含 `exclude_pos`；
  容器内 `JobOptions.exclude_pos` 存在；`jobs` 表已迁移出 `exclude_pos_json`（77 个历史任务仍在）；
  带 Key 读 job 200、无 Key 401；首页 `/pb/` 仍 303 钉钉登录。
- **功能**：出件/一步出件都可用 `exclude_pos` 排除没有 ASN/Shipment 的 PO（PO Box 等），
  不用再重跑库存预检。

## 2026-11-20（Label 与背贴按页序 1:1）

- **坑**：手工重做时只抽了 5 页 label，却配了完整 52 页背贴，页序会错位。
  `service.py` 明确 `df_join 行序 == PDF 页序`，`pb_label_pdf` 与 `pb_back_label_pdf`
  都按同一 dataframe 顺序生成；同 PO 多件时不能按 SKU 重排。
- **做法**：重做子集必须从 label PDF 和背贴 PDF 用**同一 package index 列表**同序抽取，
  并断言两份的 PO/Line 序列一致。2026-11-20 已生成 5 个未揽收包裹的同序 label+packing / 背贴两份。

## 2026-11-19（第三十一轮：部分包裹未发 / 已付不重开票 / 旧标签复用）

- **场景**：PO 137770200（ASN 12262，2 件）第一件 8/28 揽收、9/1 签收；第二件只建 UPS 标签
  `1ZC0019E0315985060`、从未揽收。invoice `INV0580626000011991` 按 2 件开 $103.40，PB 9/25
  已按整张发票 ACH 付款。11/19 补发缺的 1 件。
- **口径**：`shipment x*.csv` 的包裹数看 **`Pack Level Carrier Tracking ID`**（空格分隔全部包裹），
  `Carrier Tracking` 只是主号；每个包裹是否真发只认 UPS 取件。
- **发票**：PB 按整张 invoice 付款；2 件已付、只到 1 件 → 欠 1 件货，补发不再开新 invoice；
  若新建 ASN 触发自动 invoice，必须先拦截/取消。
- **旧标签**：美国 UPS 通常 90 天有效；8/27 标签在 11/19 仍 `Label created`、未 Voided，
  约 11/25 到期。从 `20260827/Packslip 美中 x25 20260827.pdf` 第 10 页原样抽出到 20261119
  （第 9 页是已发件，第 10 页是未发件）。
- **补发 CSV**：11 个 Open PO + 137770200 缺的 1 件 = 12 PO / 14 件；137770200 用 `-3`、
  138099748 用 `-2`；137828896/138350793 各 2 件无历史发货记录，保留。已在 `build_order_df`
  干跑验证 14 行。
- **命名口径**：Packslip 文件名 `xN` 的 **N = 真实标签页数（包裹数），不是 shipment 数**。
  2026-11-19 实例：37 个 shipment → 40 页标签 → `x40`；把 137770200 旧标签 1 页合并到第一页 →
  **41 页 → `x41`**。不要按 37/38 命名。
- **通途导入**：2026-11-19 用 MCP 导入 41 行 xlsx（模板 `PotteryBarnFromOrder` / 渠道
  `PotteryBarn` / 账号 `PBUS` / 每行一个），无重号。导入后顺序必须是 **先选销售渠道
  PotteryBarn → 本页全选 → 重新核查**；41/41 全部匹配 SKU 与美中-DANEEY 仓库。
- **WXP 交接**：钉钉给吴晓鹏只发一条摘要（`PB 美中 41单，通途已建单` + 补发备注），
  文件按需单独发；一次发太多条会被要求撤回。DWS 回执 `sendStatus=SUCCESS`。
- **日期来源**：`Ship No Later`/`Requested Delivery` 来自 SPS Order；`01/19/2027` 这类是
  IA 计划（TBC），不是 EN 出货 ETA；EN 实际出货看 DN/Shipment。TT0031010K0062878/80 是
  **床楔形枕**（楔形白色153/194），不是三角靠枕；`CEN803NLinen-Black-153` 是**三角靠枕**
  （三角黑色153）。
- **Notion 范围**：只登记「断货 → 到货 → 发货」；正常订单到货后美中暂时迟发不登记；
  建行前按 PO 查重。给 Diane 的 HTML 表格回复先发 `us@mxdeals.com` 自检表头/数据行，再发 Diane。

## 2026-11-02（第三十轮：JSON API 部署到现网 api.vilavi.cn/pb）

- **做了什么**：把 PR #297 HEAD `60e30ff1` `git archive` 解到 `/opt/pb-orders`（不覆盖 `.env` / `runtime/` / `data/`），
  `PB_ORDERS_PIPELINE_VERSION=pb-web-60e30ff1`，清华源重建镜像，只 `up -d --no-deps` web/worker。
  备份 `pb_orders-code.bak-20261102-172115.tar.gz`。
- **验收（公网，不是 localhost:8412）**：
  `GET /pb/api/v1/healthz` → JSON `{"status":"ok"}`；
  无 token 的 `GET /pb/api/v1/jobs/{id}` → JSON 401（不再跳钉钉 HTML）；
  带 `sk-` Key 可读出件任务与产物；首页 `/pb/` 仍 303 钉钉登录。
- **隔离**：只有 `pb-orders-web` / `pb-orders-worker` 的 StartedAt 变了；
  Redis 与 nas-mcp / new-api / sellfox-api-proxy 未动。
- **上线必做**：`python -m web.backfill_order_numbers --apply` 写入 **338** 个历史订单号（16 个任务）。
  建 Key：`docker exec pb-orders-web python -m web.api_keys create …`（compose 服务名是
  `pb-orders-web`，文档里写 `exec web` 会找不到服务）。明文只显示一次，放本机 `pb_orders/.env`。
- **部署前的坑**：镜像还是 10-08 HTML-only 时，healthz 走闸门 → 钉钉页。分支有 `api.py` 不代表容器有。
  当时出件用签会话 cookie + `POST /pb/jobs/{id}/fulfill`；CSRF `Path=/pb/`，直连 8412 会 403。
- **产物名**：续出件的通途 xlsx 叫 `PB_0_导入_原始_{checked CSV 词干}_on_{ts}.xlsx`，
  文件名里有 `checked0stock`，容易被当成库存检查表。1:1 口径是 **Packslip 页数 = 件数**
  （某 PO `Qty Ordered=2` → 2 页），不是 CSV 明细行数。

## 2026-10-22（第二十九轮：restock date 必须先查 EN 上游 + 钉钉头程）

- **背景**：复盘「一个断货 SKU 的完整流程」时发现，之前的闭环只查了本地 CSV / SPS / UPS /
  通途库存，**漏了 EN 销售订单、生产工单、工厂出库和钉钉头程表**；这四块决定 restock date，
  不查就只能拍「+3 个月」。
- **补进 reference §1.2**：EN **SO / PP / WO / 工序卡 / DN** + 钉钉 **`2026年下单表` /
  `发货信息总表`**（ZMT、离港/到港/入库）+ 通途**采购在途** + 通途海外仓可用。
  有在途且 ETA 早于客户最晚发货日 → 以在途为准；没有才按下单+提前期推，标 TBC。
- **顺带修正**：§1 的 UPS 判据从 `Carrier Tracking` 改为 **`Pack Level Carrier Tracking ID`**
  （一单多件时前者可能是汇总号，10-19 实测看错过）。
- **文档**：`docs/reference/stockout-closed-loop.md`、`docs/solutions/.../pb-stockout-...md` §7、
  skill、handoff 同步。

## 2026-10-21（第二十八轮：138120551 断货闭环 + IA 模板改法补精确步骤）

- **背景**：美中仓反馈 `PBUS-138120551`（2017724 / TT0031010K0062878，Queen 1 件）无货。
  UPS 仅建标未取件；SPS Order 已 Complete（ASN 12646 Accepted）；invoice 已开。
- **执行**：清 20261019 批 invoice（2083.13→2048.14，31→30）；Notion 建行（白色153）；
  AKN 重发（01/19/2027 / 01/26/2027，新文档 3038979845）；IA 模板改 2878（Stock 0 / On Order 50 /
  01/19/2027）并补发 10/21–10/27 共 7 份；网页断货清单加 2878；GSheet「处理特殊订单」登记；
  给 Diane 发英文邮件并 APPEND 到已发送。
- **文档修正**：`docs/solutions/workflow-issues/sps-portal-ia-akn-operations.md` §2/§6.3 ——
  **IA 模板入口是交易列表右上 Create New**（模板文档页没有 Create New）；
  **Handsontable 只认真实键盘事件**：JS `focus()` textarea → `keyboard.type` → `Enter`，
  不要用 `fill()` 或 JS 设 value + dispatchEvent。
- **教训**：这两个点上一轮文档写得含糊，导致本次先走了弯路；已把可复跑步骤写死。

## 2026-10-19（第二十七轮：SPS Order 先点开 + AKN 到底要不要重发）

- **动机**：预检断货后，SPS 里 Order 状态仍是 `New`（下次操作会重复处理）；
  且过去默认「断货就重发 AKN」，其实**有空档就不必发**。
- **新增判断口径**：读 **Order 单据明细行**的 `Ship No Later` / `Delivery Requested`
  （**原 ACK 表头日期常为空**，不能当基准）——
  计划到货 ≤ Ship No Later → **只点开 Order，不重发**；晚于它 → 重发（Expected Ship = 到货日，Delivery = +7）。
  **同一 SKU 不同 PO 给期可能不同**，必须逐单看。
- **动作**：4 单 New → Open；只有 `138113357` 重发 AKN（`01/19/2027` / `01/26/2027`，新文档
  `3036283408`，`Accepted`）；过程全部追加进 Notion 对应行备注。
- **纠正一条旧断言**：「一次 Send 发不出去」不是铁律（10-19 一次即成）——
  **以交易列表是否出现当天新 ACK + Accepted/In Transit 为准**。
- 文档：`docs/reference/stockout-closed-loop.md` §2 第 4 步 + skill 同步；
  `docs/solutions/workflow-issues/sps-portal-ia-akn-operations.md` 新增 §0 判断口径。

## 2026-10-19（第二十六轮：闭环补上第 5 步 —— 网页预检的断货 SKU 清单）

- **动机**：断货闭环原来只有四步（清 invoice / Notion / 邮件 / SPS），**漏了「把断货 SKU 加进网页平台的断货清单」**。
  不改这一步，下一批库存预检仍然会把这些 SKU 当成有货放过去 —— 断货件会继续被打出来。
- **本次实测**：`api.vilavi.cn/pb` 的断货清单（`app_settings.default_no_stock`）里 7 个旧 SKU，
  **没有** `TT0031010K0062880`（楔形枕白194）与 `CENC/LINEN-YELLOW-60`（三角靠枕黄60）→ 已补上（现 9 个）。
- **存储与改法**：`sh-erpnext-test:/opt/pb-orders/pb_orders/runtime/jobs.sqlite`；服务**每次请求现读、无需重启**。
  网页设置页要钉钉登录，无登录态可直接改 DB（改前抄旧值、改后回读；`updated_by` 写清是谁）。
- **到货后必须删掉**该 SKU，否则以后每批预检都会把它当缺货剔除。
- 文档：`docs/reference/stockout-closed-loop.md` 改为「五步」，并给到货流程补了「删清单 + 改 IA 模板」两行；
  skill 同步。

## 2026-10-16（第二十五轮：Notion 操作记录补落点规则与换行坑）

- **背景**：上一轮加了「所有操作过程都要记进 Notion 该行备注」，但**跨单/不挂在 PO 上的操作**
  （BOM 成本刷新、补货量决策、断货预警）没有落点 —— 塞进某一条 PO 的备注并不合适。
- **补齐两条**（`docs/reference/notion-stockout.md` §5.1 / §5.2）：
  - **落点规则**：只涉及某几个 PO 的操作 → **追加到该行「备注」**；
    **跨单/非单**的 → 在 `任务202408-` 库**建任务页**（`Name` + `Status` + `标签`），
    正文分「事件表 / 操作清单 / 其他操作 / 待办」四块。
  - **换行坑**：MCP 写 `备注` 时换行要写真换行符 —— 写成 `\n` 字面量会存成字母 `n`
    （实测整段变成 `…下单。n【操作记录】n① …`）。**写完回读一次确认。**
- **本次实际执行**：`138093033` 到货日期填 `2027-01-19`（备注注明「WX 提醒可能延到 2 月，差距不大」）；
  在 `任务202408-` 建页「PB 断货处理 2026-10-16（2 单…）」，把当天全部操作（含 BOM 刷新、
  补货决策、断货预警）记进去。

## 2026-10-16（第二十四轮：SPS 后台 IA/AKN 实操成文 + 邮件发信渠道纠正）

- **动机**：断货后在 SPS 门户的两条动作（重发 AKN 855、改 IA 846）此前**全无步骤记录** ——
  `sps_automation.py` 只每天自动发 IA，不碰 AKN，文档里标着「唯一黑盒」。本次实操作两单补上。
- **跑通的三条**（详见 `docs/solutions/workflow-issues/sps-portal-ia-akn-operations.md`）：
  - **AKN 一次 Send 发不出去**：当前单据变 `Overridden Draft` + 冒出**新草稿**，
    必须**对新草稿再 Send 一次**；判据是状态到 **`In Transit`**（`Saved` 不算发）。
  - **IA 是「发送日 + 7 天」的单日报告**（实测 `IA7_20261016_124353` / Date `10/23/2026`，
    Report Start/End 空）→ PB 对某一天的认知 = 那天往前 7 天发的那份 → **改模板只管 7 天后，
    已发出的 7 天窗口要逐天补发**。
  - **批量补发**：Create New → 「I don't have a source document.」→ Inventory Advice →
    选模板 + 填 **`Number of Documents`**（最多 100）→ 建 N 份草稿（**日期全继承模板旧值，要逐份改**）
    → 勾选 → **底部工具条的 ✈**（不是卡片上那个）一次发出。
- **邮件纠正**（两处过期断言）：① 可用 **SMTP 直发**（Tencent Exmail `smtp.exmail.qq.com:465`，
  `us@mxdeals.com`），**不是** Foxmail 手动、也不是「项目里没有发信代码」；
  ② **Tencent Exmail 不会把 SMTP 发出的信自动存进「已发送」** → 发完必须 IMAP `APPEND`
  （本次实测 Sent 5553 → 5554）。
- **本次执行**：AKN 两单（`138093033` Ship 01/19/2027、`138099748` Ship 12/02/2026）；
  IA 模板改 `TT0031010K0062880` 与 `CENC/Linen-Yellow-60`；IA 批量补发 8 份（advice date 10/16–10/23，
  编号 20261016–20261023）全部 `Accepted`；英文邮件已发 PB 采购对接人。
- **Notion**：两行（`138093033` / `138099748`）备注已补当日全部操作记录。

## 2026-10-16（第二十三轮：补货量估算 —— 美中 Daneey 口径 + 剔除断货月 + Excel 交付）

- **动机**：PB 床楔形枕头 8 款（`TT0031010K0062870–62881`）连续几个月没下补货单、已断货，
  要**当天**算出建议下单量交 WX（下单 → 到货 3 个月，拖一天就晚三个月）。
- **口径与数据源**（详见 `docs/solutions/workflow-issues/pb-replenishment-sizing-from-sales.md`）：
  - 只算**美中 Daneey 仓**；仓名一整族 alias 都收（`美中-FZH-DANEEY` / `FZH-DANEEY-成品仓` /
    `-半成品仓` / `-退货产品仓` / 历史名…），**波兰与 FBA 排除**。
  - 销量读 `通途订单YYYYMM` 的 **`2026年X月订单`** tab；`渠道=PotteryBarn` 即 PB。
    ⚠️ **`通途订单202610` 不存在**；读表要带重试（Google 偶发 SSL EOF）。
  - **在途只看通途采购单**（`erp2_purchase_purchaseorderquery`）：SO 未交量 ≠ 在途、
    EN Bin 不能当库存（不扣减，实测差 351 件）。
  - 断货月 + 到货冲量月剔出月需求率；覆盖期 **6 个月**。
  - 断货窗口**三源交叉**：Notion「任务202408-」任务页 + 已发送邮件 + 逐批 `check0stock` 差分。
- **交付物**：**Excel**（8 sheet，第一张即结论、表头前几列 `通途SKU/EN物料号/物料名称/★建议下单`），
  每个 sheet 都带完整 SKU/物料号/物料名称，EN SO 号与通途 PO 号带在表里供回查。
- **实测**：美中 Daneey 03–09 全渠道 404（PB 268 / 非 PB 136）；在途仅 6 件（`PO021724`）；
  EN 近 5.5 个月未下单；建议 **2880=110、2878=88、2881=33、2879=19、2876=7**，合计 **257**。
- **教训**：子代理报「某 SKU 整表查不到 / 从未发货」，据此误下「通途 SKU 有别名」的结论；
  用户质疑后自己读原表发现数据一行不少。**「查不到」这类否定结论必须自己复核再落地。**

## 2026-10-16（第二十二轮：打单后才发现无货的闭环成文 + 新增 `pb-orders` skill）

- **动机**：出件都做完了、美中仓才回话「这单实际无货」——这条绕过预检的路径此前没有规范。
  20261015 批的 PO `138093033` / `138099748` 就是实例。
- **产出**：`docs/reference/stockout-closed-loop.md`（四步可执行版）+ skill `.agents/skills/pb-orders/`
  （此前 AGENTS.md 有 `pb-orders` 行但**没有对应 skill 文件**，本轮补上）。
- **踩实的三件事**：
  - **invoice 惯例**：总额写在 **0 字节 txt 的文件名**里；摘无货单要把原 csv/原总额搬进
    `invoice/NotUsed/`，新文件用句式 `<新总额> 已去除无货N单<PO…> 之前是<旧总额>.txt`。
    `Invoice Total` 是第 79 列（1-based）只累加 H 行；**H 行才带 PO 号、D 行为空** → 必须整块删。
  - **邮件规律**：主题首封 `SKU:<PB买家SKU> out of stock Vendor 5806`，**之后都回复上一封**
    （主题滚成 `Re:RE: {EXT} …`）；从 `us@mxdeals.com`（Service U.S.）发给 PB 采购对接人。
    `pb@icentrade.com` 是**只收不发**的 AP 汇款信箱（Sent=0）。
  - **两套数字不能混用**：EN 不扣减通途库存 → EN 的 Bin **不能当可用库存**（实测差 351 件）；
    SO 的「未交量」≠ 在途（货常已出境到目的仓，预留量与未交量一一对上）。
    判在途用**通途采购单** `erp2_purchase_purchaseorderquery`。
- **本次执行**：清 20261015 批 invoice（1596.54 → **1526.05**，x22 → x20，原件备份 NotUsed）；
  Notion 加 `白色194` / `黄色60` 两个 SKU 选项并登记两行。
- **缺口**：SPS 后台在指定 PO 上**重发 AKN(855)** 无脚本无记录（`sps_automation.py` 只发 IA）；
  通知邮件无发信代码（Foxmail 手动）。

## 2026-10-15（第二十一轮：库存预检缺货 → Notion 断货库补登记工具）

- **背景**：每次库存预检筛出的「整单缺货」PO 要登记到 Notion 跟踪。2026-10-08 已把老的手写表
  迁成结构化库「**PB 无货未发（一行一个 PO）**」（`collection://fa2f272d-289a-4a88-88eb-9ef39be00e43`），
  此后每批新增缺货靠人对照手抄。20261012 那批 4 个缺货 PO 就是这次要补的。
- **本次做了什么**：
  - 把 20261012 批次 3 条新缺货补进 Notion（`138066286` `138067758` 草绿153、`138083193` 草绿138；
    `138034395` 10-08 已录，不重复）。库从 32 行 → 35 行。
  - 新增 `notion_stockout.py`：读操作表 → 算出待追加行 → 产出可直接喂 `notion-create-pages` 的 JSON。
  - 新增 `data/notion_sku_map.json`（Vendor Style → SKU 简称/通途SKU/到货日期）与
    `data/notion_pb_nostock_pos.json`（已有 PO 快照，去重用）。
- **为什么是「半自动」**：Notion 的写入只有交互式 MCP 可用 —— 它缓存的 OAuth token 打 REST API
  **实测返回 401**（token 只对 MCP 服务器有效）。所以脚本**不连 Notion**，只产出 JSON，
  由 Agent 推。用户明确选择「不要新凭证」，不引入 Notion 集成 token。
- **硬约束（都不静默）**：Vendor Style 不在映射表 → 退出码 2 且**不产出半成品**；
  「缺货明细」里标 `全部缺货` 的行必须与「全部缺货PO」sheet 完全一致；命中去重的 PO、
  同一 PO 多缺货行、缺到货日期，全部写进 `summary`。
- **顺手修**：`打单` 列部分缺货时填的是 `部分`（Notion select 的取值），不是 PO 库存状态的
  `部分缺货` —— 单测先写错、跑出来才发现。
- **测试 +15**（`tests/test_notion_stockout.py`）：归一化、真实批次 4 行、去重、
  未映射报错且不产出、两表不一致报错、属性编码、部分缺货、缺到货日期、同 PO 多行、
  日期覆盖、文件名无日期报错、CLI 端到端、映射表完整性。全套 178 passed / 2 skipped。
- **边界**：不接网页/worker/定时；推完后 `到货日期` / `通途单号` / `invoice` / `顾客`
  仍由人在 Notion 维护；`data/notion_pb_nostock_pos.json` 快照需推完手工追加。
- **文档**：`docs/reference/notion-stockout.md`（库契约 + 流程 + 参数）。

## 2026-10-08（第二十轮：通途导入 Excel 支持「重复建单自动加后缀」）

- **需求**：通途不允许重复订单号；同一 PO 分两次建单（部分缺货，有货先发、缺货到货后补发）
  第二次要换号。以前靠人手工改 CSV 的 `PO Number`，现在做成功能。
- **规则**（§10）：后缀 = 该 PO 已用过的**最大 `-N` + 1**；只见过裸号/查无 → `-2`。
  `-N` 与同批多行的 `Line#` 后缀**同一命名空间**，所以按 max 递增，不能固定 `-2`。
- **数据源**：**扫本地历史 `PB_*导入*.xlsx` 的 `PO Number-Line` 列**（离线）。实测 286 个文件，
  结果与 Notion 表里「通途建单」勾选完全吻合，可靠。**不查通途 API**（PB 账号码未确认 + 限流）。
- **实现**：`pb_tongtu_excel` 新增 `parse_reorder_spec` / `scan_used_order_numbers` /
  `next_reorder_suffixes`，`build_order_df(path, order_suffixes=…)` 在 `PO Number` 上、
  `Line #` 派生之前拼后缀；`service.JobOptions` 加 `reorder` / `history_dirs`，
  `report["reorder"]` 记录 `{PO: "-N"}` 与扫过的文件数；CLI（`run_pb_orders.py` 与
  `pb_tongtu_excel.main`）加 `--reorder PO[=N]` / `--history-dir DIR`。
- **边界**：**只做本地**（命令行 + 核心函数）。网页服务器上没有历史导入文件，网页表单/worker
  **不接**这条链路。PDF/标签/背贴不受影响（join 按 `-` 截断 PO）。
- **测试 +8**：历史扫描（含跳过坏文件与 `~$`）、后缀规则三档、显式/自动解析、
  `build_order_df` 加后缀、`run_job` 端到端（后缀进产物且 join 不断）。

## 2026-10-08（第十九轮：判定「真发」以 UPS 取件为准 + 通途重复建单加后缀 `-2`）

- **背景（无货表维护）**：核对 Notion「PB 无货未发」表里的 PO 到底发没发。早前拿 SPS 的
  shipment / ASN 记录反推「已发货」—— **这是错的**：通途 `orderStatus=despatched` 和 SPS 的
  ASN 行都只等于「**建了标签**」，不等于 UPS 真取件（用户纠正：通途常出现「标记发货实际未发」）。
- **正解**：`ups_track` + UPS 官方 Track API（`--env prod`）查跟踪号（号从本地 `shipment*.csv`
  按 PO 列取）。判据是 **`We Have Your Package` 时间点**：有 = 真发；只有
  `Shipper created a label, UPS has not received the package yet.` = 无货未发。
  实测 10 个 PO：真发 2（`137770200-1` 09/01 签收、`137974027` 的 -194 09/29 取件 / 10/05 签收），
  其余 8 个只建标未取件 → 确认无货未发。据此修正了 Notion 表里 7 行原先写「待核实」的备注。
- **新增业务规则（用户明确，非个别单）**：同一 PO **再次**建通途单要换一个没用过的 `PO Number`
  （加 `-N`，通途不允许重复订单号），H/D 两行都要改。⚠️ **后缀不是固定 `-2`** —— `-N` 是同一命名空间
  （同批多行占 `-1`…`-M`、跨批补发继续往后），**下次可用 = 已用过的最大 `-N` + 1**，从未用过才从 `-2` 起。
  例：`137770200` 在 20260827 一批里建了 `-1`、`-2`（导入 xlsx 可见），两单都没发则补发用 `-3`。
  **查「用到哪」**：① 通途模糊搜 `PBUS-{PO}`；② 翻历史 `PB_*导入*.xlsx` 的 `PO Number-Line` 列（离线）。
  历史实例 `20250815/…/灰色po133729896_…_新建改PO号.csv`。**`pb_tongtu_excel` 目前无注入后缀的入口**
  （靠人手工改 CSV）—— 待实现，见 `AGENT_HANDOFF.md` 坑 40。
- **文档**：`docs/reference/workflow.md` 新增 §10「订单号与重复建单加后缀」；`AGENT_HANDOFF.md` 新增坑 40。

## 2026-10-08（第十八轮：顾客留言行 Record Type=O 不再挡住整批）

- **现象（使用者，20261005 批次）**：`check0stock order x8 20261005_1014_590799.csv`
  报 `Record Type 含无法识别的值：'O'`，整批跑不动；使用者只能手工删掉那一行。
- **真因**：SPS 会导出**顾客留言行**（Record Type=O）—— 整行只有 PO 号 +
  `Notes/Comments` 里的礼物留言（实测：`A little extra comfort while you recover!…`），
  没有行号/数量/SKU，且字段数比表头短（99 vs 147）。我这版要求每行必须是 H/D，
  于是把整批拒了。
- **历史证据（扫了全部 102 个历史订单 CSV，2025-08 至今）**：Record Type 只有
  `D` 2803 / `H` 2685 / **`O` 7**，全部是留言。而且**历史 `checked0stock` 文件里也留着这些
  O 行**（`checked0stock order x28 20250828…`、`x43 20251008…`）—— Colab 时代是「不处理、
  原样留着」，只是它的流水线后续只认 D 行所以没出事。**是这个工具把它升级成了错误。**
- **处理**：非 H/D 的行，只要**不含明细数据**（行号/数量/两列 SKU 全空）就当成留言行，
  从 checked CSV 剔除，并在报告里报出来（`note_rows` + 「提醒」区块 + CLI `[提醒]`）。
  ⚠️ **安全网**：如果非 H/D 的行**带着明细数据**，那更像列整体错位 → 仍旧拒绝
  （`invalid_record_type`），不能因为这次要放行留言就把错位检测一起放掉。
  留言行跟着它的 PO 走 —— PO 整单缺货被剔除时，留言行一并消失，不留孤儿。
- **验证**：自动结果与使用者**手工删掉 O 行**的那份**逐字节一致**
  （sha256 `3d4eff7a…`，9,389 字节）。出件阶段读带 O 行的原始文件也正常（D-only 过滤）。
- **测试 151 → 155**：留言行被剔且不致命、整单缺货 PO 的留言行不留孤儿、
  非 H/D 但带明细数据仍旧拒绝、出件读取忽略留言行。
- **顺带**：测试夹具里的换行统一改用 `chr(10)` —— 之前用转义写法经过多层转义
  （heredoc → 工具参数字符串）被写成了**字面反斜杠加 n**，CSV 里根本不是换行，
  逐字节比对的测试会因此失真（这次还直接写成语法错误才发现）。

## 2026-09-24（第十七轮：同名重复上传的保证 + 记号在中间时也剥掉）

- **问题（使用者提）**：同名文件多次上传、内容相同或不同，会不会互相覆盖？
- **结论：不会，已实现且有测试固定**（内容寻址存储，与尾程打单/EN File 同一套思路）：
  - **同名 + 同内容** → 落盘**去重成一份**（`artifacts/<hash前2位>/<hash前16位><ext>`），
    两个任务都指向它；每个任务自己的 `inputs/<job>/order.csv` 各自独立、都在。
  - **同名 + 不同内容** → **两份都保留**，页面上是同样文件名两行，靠 **SHA-256** 区分；
    浏览器下载时同名的第二个文件由浏览器自动加后缀（与钉钉附件的行为一致）。
  - 物理名固定（`order.csv`）**不会覆盖**，因为每个任务有自己的目录 `inputs/<job>/`。
  - 先例核对：`sellfox_shipping/package_repository.py` 的 artifact 就是
    `Like ERPNext File: same content_hash → one blob on disk`，落盘名
    `private/files/{stem}_{content_hash[:8]}{suffix}`；pb_orders 用同一思路。
  - **没用 EN File 的「被单据字段引用」那套**：pb_orders 是独立服务、不在 Frappe 里，
    没有单据可以挂文件；它的对应物是产物表的外键（`artifacts.job_id` → `jobs.id`）。
- **命名修正**：`_output_stem` 原来只剥**开头**的 check/checked0stock 记号，而使用者的文件名
  `已和2单手动合并 check0stock order x16 …` 记号在**中间** → 拼出
  `checked0stock 已和2单手动合并 check0stock order x15 …`（一前一后各一个）。
  改为按出现位置统一剥掉 → `checked0stock 已和2单手动合并 order x15 …`。
  ⚠️ 顺手踩到一个正则坑：`checked?0stock` 只匹配 `checke/checked`，**匹配不到 `check`**，
  要写 `check(?:ed)?0stock`。
- **测试 147 → 150**：同名同内容去重且不移走源文件、同名不同内容两份都在、
  记号在中间时的精确命名。

## 2026-09-24（第十六轮：上传的输入也能下载核对）

- **动机**：使用者要能核对「我到底传了什么」。此前只有产物可下载，输入只能看到文件名。
- **做法**：建任务时把上传的输入也登记成产物（复用既有的 `input_packslip` /
  `input_order` 两个 kind 与中文名），走内容寻址存储 → **下载入口就放在任务页顶部
  「输入」那一行**（使用者原话：「人自然会去操作上传的上面找，不需要劈开成 2 部分放在下面」），
  每个输入旁边给「下载」+ SHA-256。
  ⚠️ 第一版把入口放在页面下方的独立区块里，页面有十几个区块、它排第 10 个，
  使用者**根本没发现** —— 功能在但要人往下翻就等于没有。
- **摆放踩了两轮（记下来）**：第一版放在页面下方独立区块 → 使用者说看不到；
  第二版改成顶部行内一行一个 `类型：文件名 [下载] hash` → 使用者说「超过 2 个按钮的位置没对齐，能不能变成列表」。
  最终：**顶部「输入」行里放一张表**（类型/文件名/大小/SHA-256/下载），
  列对齐、和「产物下载」同一套样式。教训：**同一区域的多个同类条目要用表格，
  不要用行内拼接** —— 文件名长短不一会让按钮位置参差。
- **关键约束**：新增 `storage.publish_input_copy()` —— 与 `publish_artifact` 不同，
  **绝不移走原文件**（inputs/ 里那份还要给 worker 用、还要供「用相同输入重新处理」）。
  优先**硬链接**（inputs/ 与 artifacts/ 同在 /runtime 同一卷，不额外占磁盘），
  不行再复制。已加断言：登记后 `inputs/<job>/order.csv` 必须还在。
- **覆盖 4 条建任务路径**：库存预检、直接出件、续出件（显示被复用的 checked CSV）、重跑。
- **登记失败不连累建任务**（吞异常并记日志）：少一个下载口也比建不出任务强。
- **测试 144 → 147**：输入可下载且内容逐字节等于上传件、输入/产物分区、
  续出件任务能看到复用的 checked CSV；另更新 3 处断言
  （仅校验 /「校验失败」这类语义改成"无**产物**，输入仍在"）。

## 2026-09-24（第十五轮：修「数据行末尾多空字段」读不进来 —— 真实批次踩到）

- **现象**：用户上传 `已和2单手动合并 check0stock order x16 20260924_0145_20820.csv`
  （16 单，由 14 单主导出 + 2 个单独 PO 导出手工合并）报 `csv_read_failed`，
  页面只给一句「无法读取 SPS 订单 CSV / 请确认没被 Excel 另存过」。
- **真因**：20260924 批次的形状是 **表头 147 字段 / H 行 146 / D 行 148** ——
  D 行在所有列之后多**一个空字段**（SPS 自己导出就这样）。pandas 遇到「比表头多」的行
  直接 `ParserError: Expected 147 fields in line 3, saw 148`，整批读不进来。
  **不是手工合并弄坏的**：逐字节比对了 3 个源文件与合并结果（32 行进、32 行出、
  无重无漏、逐行一致），并且**未经手改的原始导出同样失败**。
- **修法**：新增 `pb_tongtu_excel.strip_trailing_empty_fields()` ——
  多出来的**都是空的**就削掉（在所有列之后，不影响列对齐）；**有非空值就拒绝**
  （无法判断属于哪一列）。两个读取器共用：`stock_precheck._read_csv` 与
  `pb_tongtu_excel.load_order_csv`（出件阶段读 checked CSV，也会撞同一个坑）。
  checked CSV 仍**逐行照搬原文**（空字段一起照搬），字节契约对任何形状都成立。
- **不静默**：削掉空字段会在报告里留 `warnings`（页面新增「提醒」区块 + CLI `[提醒]`）。
- **错误信息不再吞真因**：带上 pandas 原文 + 可能原因 + 下一步；
  `invalid_record_type` 里的空值显示成 `(空)`（以前提示以冒号结尾、看着像 bug）。
- **安全网**：只看尾部空不空判断不出*中间*错位，靠 `_validate`
  （Record Type 必须 H/D + PO/Line/两列 SKU 非空 + 数量正整数）兜。
  实测末尾非空 → `ragged_source`；中间插入/删除 → `invalid_record_type`。
- **回归**：20260917 批次仍**字节级一致**（sha256 `e99a9b78…` 不变）。
  测试 138 → 144。

## 2026-09-24（第十四轮：部署到 EN 测试服务器 + 真机端到端验收）

代码 `598baae`（= PR #274 的 HEAD，**当时尚未合并**）已部署到
`/opt/pb-orders/pb_orders`，`PB_ORDERS_PIPELINE_VERSION` 同步改为 `pb-web-598baae`。

- **部署**：备份 `pb_orders-code.bak-20260924-101745.tar.gz`（`.env` 另有 `.env.bak-*`）；
  解包用 `git archive`（只含跟踪文件），服务器上的 `.env` / `runtime/` / `data/` 未被覆盖；
  构建带 `--build-arg PIP_INDEX_URL=…tsinghua…`（老坑）。
- **隔离**：全程只有 `pb-orders-web` / `pb-orders-worker` 被重建；
  其余 7 个容器（含 `pb-orders-redis`）的 `StartedAt` **逐字节未变**；
  既有端点返回码 `/`(200) `/oidc/…`(200) `/sellfox/`(404) `/nas/mcp`(401) 与部署前一致。
- **真机端到端验收**（真实 NGINX + 公网入口 + 真 Redis/RQ worker，不是同步替身）：
  - 走 `https://api.vilavi.cn/pb/checks/new` 上传 **147 列宽表**（真实导出脱敏：个人信息列清空、
    列结构/参差形状原样保留）→ 303 → 真实 worker → 2 秒内 succeeded；
  - 任务页渲染出四张明细表、两个 SKU 并列、部分缺货提醒、数量按整数显示；
  - 下载 checked CSV：**41 行 / 146 个逗号（147 列）/ 末列名为空 / 数据行仍比表头少一列** ——
    宽表与参差形状在真机上也原样保留；
  - 报告：PO 21 → 全有货 19 / 部分缺货 0 / 全缺货 2，保留 19；明细 23 → 21 / 2，差 0
    （与历史 20260917 批次一致，产物名 `checked0stock … x19 …`）；
  - 续出件：`/pb/jobs/{id}/fulfill` **只传 21 页 Packslip PDF**，checked CSV 由系统复用
    （任务里 `source_job_id` 指回检查任务、`no_stock` 留空）→ 出件成功：
    **1:1 通过（21 页 = 21 行）**、join 未匹配 0、三个产物可下载，
    标签 PDF **42 页**（= 页数×2）、背贴 PDF **21 页**（= 订单行数），与文档口径一致。
- **验收怎么做的（下次照做）**：公网入口要过钉钉登录，自动化测试用的办法是
  **用容器自己的密钥签一个会话 cookie**（不改任何鉴权配置）：
  `docker exec pb-orders-web python -c "…make_session_token(…secret=os.environ['PB_ORDERS_SESSION_SECRET'])"`，
  再把 `pb_orders_session=<token>` 手工写进 cookie jar。
  ⚠️ **必须走真实的 `/pb/` 入口**：CSRF cookie 的 `Path=/pb/`，直连 `127.0.0.1:8412`
  时浏览器/curl 都不会带上它，POST 会 403（这是路径作用域，不是缺陷）。
- **实测发现两处问题，都已修并重新上线**（见下一条）：
  ① 网页出件的通途 xlsx 名叫 `PB_0_导入_原始_order_on_{ts}.xlsx`，看不出是哪一批；
  ② 订单 CSV 缺列时页面只给「输入数据有问题：'Ship To Country'」，看不出到底缺什么。
- **未做**：PR #274 尚未合并（部署的是分支 HEAD）。服务器上留了 4 条 `actor=验收测试` 的任务
  （2 条检查成功、1 条出件成功、1 条失败），需要时再清。

### 2026-09-24（第十五轮：修掉实测发现的两处，重新上线并复测）

- **① 网页出件的通途 xlsx 名看不出批次**（不是本轮引入）：
  网页路径的订单 CSV 磁盘名固定是 `order.csv`，`service.py` 用 `csv_path.stem` 命名
  就得到 `PB_0_导入_原始_order_on_….xlsx`。命令行路径没这问题（用的是原始文件名）。
  修法：`JobOptions` 加 `csv_stem`，worker 把页面上那份 CSV 的词干
  （`job["input_order"]`，续出件时就是 checked CSV 的名字）传进去；
  命令行不传 → 行为与从前**完全一致**。词干来自用户文件名，一并洗掉非法字符、洗空了回落 `order`
  （`service._output_csv_stem`）。
- **② 订单 CSV 缺列时只给一句「输入数据有问题」**（实测踩到）：
  拿 7 列的瘦 CSV 走出件，深处抛 `KeyError: 'Ship To Country'`，页面提示却是
  「请核对上传的 PDF 与 CSV 是否属于同一批」——没指到真因。
  修法：`pb_tongtu_excel.REQUIRED_COLUMNS` + `build_order_df` 开头先检查，
  报「订单 CSV 缺少必需列：Ship To Country、Unit Price。出件要用 SPS 导出的**完整**订单 CSV」。
- **测试 132 → 138**（新增 6）：`csv_stem` 优先级与默认值、词干清洗与回落、
  缺列提示（含「别混 markdown 记号」）、经 service 时转成带正确指引的 `PBJobError`、
  完整夹具不被误挡、网页产物名的回归断言。
- **两个错误提示都改了措辞**：缺列信息去掉 markdown 记号（纯文本里会原样显示 `**`）；
  并把这一层的 `ValueError` 包成 `PBJobError(code=order_csv_invalid)`，
  否则页面会落到通用提示「PDF 与 CSV 可能不是同一批」——指错方向。
- **复测（重新上线后，真机，逐条对着页面输出核）**：
  - 缺列提示：`订单 CSV 缺少必需列：Ship To Country、Unit Price。出件要的是 SPS 导出的完整订单 CSV
    （checked0stock …），不是只有几列的摘要。` + 提示「请用 SPS 导出的完整订单 CSV 重新提交；
    本批的 checked0stock 文件见「检查 SPS 新订单」任务。」+ 错误码 `order_csv_invalid`
    （以前是 `输入数据有问题：'Ship To Country'` + 误导的「PDF 与 CSV 不是同一批」）。
  - 产物名：续出件出来的通途 xlsx 叫
    `PB_0_导入_原始_checked0stock acc_on_2026-09-24_10-51-29.xlsx`（以前是 `…_order_on_…`）。
  - 整批回归：真实宽表（147 列）→ 检查 succeeded → 只传 21 页 Packslip → 出件 succeeded，
    **1:1 通过（21 页 = 21 行）**、join 未匹配 0。
  - 隔离：三次部署期间仍只有 `pb-orders-web` / `pb-orders-worker` 被重建。
- **遗留**：服务器上累计 **13 条** `actor=验收测试` 任务（检查 6 条、出件成功 4 条、失败 3 条，
  失败的都是刻意用瘦 CSV 造的错误路径用例）。删除属于破坏性操作，**等用户确认再清**。
  另有 `service.py` 的 `_UNSAFE_STEM` 与 `stock_precheck._UNSAFE_STEM` 两处同样的正则
  （各管各的输出命名，暂不合并，等真需要共用时再抽）。

## 2026-09-23（第十三轮：库存预检 —— 把「出件前的手工筛选」做进模块）

- **动机**：出件用的 `checked0stock` CSV 不是 SPS 直接给的。每批出件前，要先把当批
  New 订单**全选导出原始 CSV**（`check0stock order x{N} …`），按 `Vendor Style` 对照
  断货清单筛掉缺货明细，再拿它在 SPS 里勾 ASN 明细、给缺货的发新日期通知，
  然后才导出 Packslip PDF。这一步以前全靠人在 Excel 里做。
- **新增** `stock_precheck.py`（步骤 0）+ `run_stock_check.py`（CLI）+ 网页入口。
  上传原始 CSV → `checked0stock …csv` + `SPS库存检查操作表-….xlsx`（7 个 sheet）+ 对账报告。
  硬校验（缺列 / 非 H·D / 明细空值 / 数量非法 / `(PO,Line)` 重复 / Header 不唯一）
  任一不过就**不产出任何产物**。
- **口径按明细行、不按整单**（用户两次纠正后定稿）：部分缺货的 PO **保留 Header、
  只剔缺货明细**，并在操作表里醒目提示「不要整单取消，ASN 只勾有货行」；
  只有全部明细缺货才整组剔除。早期「有一个没货就整单剔」会让 PB 发催单邮件。
- **每个明细表永远并列两个 SKU**（用户明确要求）：对方
  `Buyers Catalog or Stock Keeping #`（在 SPS 里定位明细行）+ 我方 `Vendor Style`
  （内部对照，也是库存匹配的键）。
- **checked CSV 与 SPS 导出的那份字节级一致**：做法是**逐行照搬源文件原文**
  （`_source_lines()`），不重新序列化 —— SPS 的导出是参差的（表头 147 列、
  数据行 146 列、末列无名），经过 pandas 往返会写出字面量 `Unnamed: 146`
  与每行一个尾逗号。实测 2026-09-17 真实批次与历史
  `checked0stock order x19 20260917_0341_630468.csv` **SHA-256 完全相同**
  （`e99a9b78…`，19,363 字节）。行数对不上（字段含换行）时报 `ragged_source` 而不是出个格式不同的文件。
- **网页两入口 + 续出件**：导航「检查 SPS 新订单」与「直接生成发货文件」分开；
  检查任务成功后页面出现「继续生成发货文件」→ **只需再传 Packslip PDF**，
  worker 用 `storage.link_or_copy` 把上次那份 checked CSV 落成新任务的 `order.csv`，
  `source_job_id` 指回检查任务，历史可追溯。
- **数据库**：`jobs` 加 `job_type`（`fulfillment` / `stock_check`），老库启动时
  `ALTER TABLE` 自动补列，已有任务默认 `fulfillment` 不受影响；worker 按类型分发。
- **测试 89 → 132**（新增 43）：预检服务 23、worker 分发 2、仓库迁移 3、Web 15。
  全套通过、2 项跳过（需 Docker 的 Redis/RQ 生命周期用例）。
- **网页版明细表**：任务页直接列出部分缺货 PO / ASN 有货明细 / 缺货明细 / 全部缺货 PO
  四张逐行表（两个 SKU 并列、数量按整数显示），与 xlsx **同一批 DataFrame**；
  超过 300 行截断并在页面上写明。旧任务没有 `tables` 则跳过，不 500。
- **产物名里的 PO 数改为筛完剩下的**：`order x21 …` → `order x18 …`（用户要求），
  源导出的时间戳/流水号保留以便回溯。
- **PR #274 复审修正（Cursor 审出 7 条，全部已修并补回归）**：
  ① 断货 SKU 只按逗号切 → 多行输入被当成一个 SKU、缺货行静默漏掉；两个入口
  改用 `app.parse_sku_list()`（同一个缺陷在出件入口也存在，一起修）；
  ② 回读校验拿**规范化后**的 DataFrame 比逐行照搬的原文 → 源文件里 Record Type
  写成小写 `d` / 字段带空格这类合法输入会误报 `output_verify_failed`；改为比源文件原文；
  ③ 同名产物在 Windows 上 `shutil.move` 直接失败，且先移 CSV 再移 XLSX 会留下
  「新 CSV + 旧 XLSX」；改为先统一探占用（`output_locked`）再 `os.replace` 原子覆盖；
  ④ xlsx 里以 `=` 开头的值会被 openpyxl 写成**公式**（公式注入）；`_excel_safe()` 只给
  xlsx 加 `'` 前缀，checked CSV 保持原始字节；
  ⑤ `report["tables"]` 先把整表转 Python 列表再切片 → 先 `head(limit)`；
  ⑥ 老库升级时 Web 与 worker 会同时 `ALTER TABLE`，输的那个收到 duplicate column name
  → 只放过这一种错误；
  ⑦ 页面写「每个 PO 的 Header 都保留」不准确（整单缺货的 PO 会整组剔除）→ 改成
  「除整单缺货被拿掉的 PO 以外，Header 全部保留」；
  ⑧ **真机上又发现一处**：`open(path,"ab")` 预探**探不出字节区间锁**（Excel 常是这类），
  预探通过后失败发生在 `copy2`，用户看到的是一坨 `PermissionError` 堆栈。改为不做预探，
  在发布函数里捕获 `OSError`、`PermissionError` 翻译成 `output_locked`，并把已发布的**回滚**
  （备份到同卷临时目录 → 全部成功才算数）。用真 `msvcrt.locking` 验过：
  被挡住、两个产物都没动、无残留，解锁后重跑正常覆盖；
  ⑨ 公式转义条件与 openpyxl 源码**逐字对齐**（`len > 1 且以 = 开头`）：实测 `+` / `-` / `@`
  开头 openpyxl 存的是 `t="inlineStr"` 文本单元格（CSV 才需要防那三个），
  顺手加上反而会把 `-1`、`+A1` 这类正常值改坏；
  ⑩ `run_stock_check.py` 模块注释「每个 PO 的 Header 一律保留」不准确，一并改。
- **后续**：见第十四轮（2026-09-24 已部署并真机验收）。

## 2026-09-23（第十二轮：断货 SKU 列表改为网页上自己维护）
- **动机**：断货清单原先只能改服务器 `.env` + 重启容器，等于每次断货/恢复有货都要
  找人改。使用者要求「有个地方能自己设置」，这次补上。
- **新增**「断货 SKU」设置页（导航进入，`/settings` → POST `/settings/no-stock`）：
  可增删清单、保存后立即影响新建任务的预填，并显示上次修改时间与修改人。
- **存储**：新增 `app_settings` 表（`CREATE TABLE IF NOT EXISTS`，老库自动补表）。
  取值顺序是**页面设过就用页面那份，否则回落到 `.env` 的初始值** —— 所以 `.env`
  降级为「初始值」，README / `.env.example` / AGENT_HANDOFF 都按这个口径改了。
- **解析**：`app.parse_sku_list()` —— 中英文逗号/分号/空格/换行都算分隔，按小写去重
  （保留首次出现的写法），空项丢掉；留空 = 不过滤。
- 顺带修正两处过期陈述：AGENT_HANDOFF §4.1 的「启动时一律把 queued/running 标失败」
  （2026-09-22 起只有 running 会被标失败 + 有队列对账），以及 `app.py` 启动日志里
  「未设白名单 = 任何钉钉用户可登录」（桥 2026-09-23 起按组织成员判定）。
- **测试**：新增 `tests/test_settings.py`（解析规则 7 例 + 页面/保存/清空/CSRF 5 例）
  与 `test_auth.py` 两条「未登录不能看也不能改设置」。全套 89 项通过、2 项跳过
  （另有 Redis/RQ 生命周期用例需本地 Docker，默认跳过）。

## 2026-09-23（第十一轮：桥收口后更正登录措辞 + 把积压改动一起上线）
- **桥已收口，登录措辞更正**：钉钉 OIDC 桥（`new-api-dingtalk-oidc`）2026-09-23 起按
  **组织成员**判定 —— 不在本公司通讯录的人返回 `60121` 直接拒绝。此前桥的 `corpId`
  校验因授权未申请 `corpid` 而**从不生效**，所以「任何钉钉账号都能登录」这句是对的，
  现在不成立了。四处说法一起更正：`README.md`、`AGENT_HANDOFF.md` §10、
  部署文档 11.5/11.6、`docs/solutions/.../dingtalk-oidc-bridge-client-onboarding.md`。
  `PB_ORDERS_ALLOWED_USERS` 从「兜底必需」降级为**可选加码**（留空即信任桥的判定）。
- **上线（本次把积压的改动一起部署）**：此前线上停在第九轮那版（303 修复），
  `a39fcc1`、`#266` 复查修正、`2866ac9` 定期对账都没上。本次一起部署到
  `/opt/pb-orders/pb_orders`（备份 `pb_orders-code.bak-20260923-135501.tar.gz`）。
  - **验证**：未登录访问 `/pb/jobs/new` → 303 + `Set-Cookie: pb_orders_csrf=…`
    （CSRF 中间件确实生效，这是新代码上线的标志）；`/healthz` 正常；
    任务库 2 个成功、**无僵尸任务**；只重建 `pb-orders-web/worker`，
    `new-api` / `sellfox-api-proxy` / 桥 / `nas-mcp` / mysql / redis 全程未动。
  - 部署时代码 `HEAD` 的 `pb_orders` 内容 = `81662db`，故把任务里记录的
    `PB_ORDERS_PIPELINE_VERSION` 从过期的 `pb-web-20260922b` 改为 `pb-web-81662db`
    （该值会写进每条任务记录，属于可追溯性的一部分）。
  - **注意**：解包用 `git archive`（只含跟踪文件），所以服务器上的 `.env`、`runtime/`、
    `data/` 都没被覆盖；`sellfox_shipping/`、`tongtool_order_cost/` 也不在本次包内。

## 2026-09-22（第十轮：重启不再丢队列 / CSRF / 保留清理，及复查修正）
- **重启不再把排队任务当失败**：`queued` 还在 Redis 里、新 worker 会继续跑，
  所以启动时只把仍处于 `running` 的标为中断（条件更新，盖不掉已成功的）。
  同时上传改为固定物理名（`packslip.pdf` / `order.csv`，按槽位校验扩展名）、
  同站 POST 加 CSRF 令牌、已完成任务按 `PB_ORDERS_RETENTION_DAYS`（默认 90 天）清理，
  仍被别的任务引用的产物文件留下。
- **复查修正（代码）**：
  ① `queued` 不再被无条件标失败后，**Redis 丢队列**（`--save 60 1 --appendonly no`，
  快照间隔内重启 / flush）会让任务永远停在「处理中」—— worker 启动时用
  `housekeeping.reconcile_queued` 对账 Redis 侧的 `worker_job_id`，查不到就标失败并允许重跑；
  ② 上传的**原始文件名**不再丢失：磁盘名保持固定，`jobs.input_packslip/input_order`
  重新存用户原始文件名（仅供展示），worker 改为按 `storage` 的固定常量拼路径，
  不再拿数据库字段当路径。
- **复查修正（文档）**：本条这一轮的 4 项改动此前**没进任何文档**，一并补上；
  `AGENT_HANDOFF.md` §7 补坑 17-19、§10 清单更正（测试数、入口 URL、鉴权、保留策略）。
- **共 73 个测试**（新增 2 个：`queued_jobs` 过滤、丢队列对账只动失联任务）。

## 2026-09-23（worker 活着时定期对账）
- Redis 重启：RQ 2.12.0 的 `dequeue_job_and_maintain_ttl` 对 `ConnectionError`
  指数退避重连，**进程不退出**（`TimeoutError, quitting` 那条路径实测没走到）。
  compose 的 `restart: unless-stopped` 因此不会被 Redis 重启触发。
- `FLUSHALL` 同样不断开连接。两种丢失都靠 `start_queue_watch`（默认 60 秒）把库里
  仍 `queued`、Redis 已无 job 的任务标失败。
  新增不依赖 Redis 的对账测试；真 Redis 生命周期用例默认跳过，设 `PB_ORDERS_RQ_DOCKER=1` 才跑。

## 2026-09-22（第九轮：时区修正 + 登录跳转 bug）
- **修复登录后跳错页**（使用者实测发现）：挂在前缀 `/pb/` 下时，`return_to` 记的是
  反代剥掉前缀后的**应用侧路径**（`/`），登录后把浏览器送到 `https://api.vilavi.cn/`
  —— 那是公司的 new-api 大模型路由。现在回写浏览器的 URL 一律补前缀，
  并限制 `return_to` 只能落在 `/pb/` 之下（顺带挡同域跳到隔壁服务）。
- **时区**：容器默认 UTC，页面上「创建/开始/结束」比北京时间少 8 小时，
  标签时间戳与产物文件名里的 `MM.DD` 同理。compose 统一设 `TZ=Asia/Shanghai`；
  已有两条任务记录的 UTC 时间戳一次性纠偏为 `+08:00`。
- **共 65 个测试**（新增一个专测回归本 bug 的用例）。
- **再修一个同类 bug（用户实测发现）**：点「退出」报 `{"detail":"Method Not Allowed"}`。
  `RedirectResponse` 默认 **307 会保留请求方法**，退出是 POST，浏览器就拿 POST 去请求
  只接受 GET 的首页、再被闸门 307 拦到只接受 GET 的登录路由 → 405。
  **退出 / 闸门 / 登录回调统一改 303**；补两条回归用例（断言状态码，不只是 Location）。
  测试数 67。

## 2026-09-22（第八轮：公网 HTTPS + 钉钉登录，修界面问题）
- **诊断出「慢」的真因**：服务器本机 1-3ms、公网 HTTPS 125ms、**Tailscale 20-30 秒**
  （走香港中继 relay "hkg"，`tailscale ping` 超时，TCP 握手就要 12-19 秒）。
  后果是 12MB 标签 PDF 传不完（用户本地留下 `.crdownload`）、表单提交十秒无反馈。
- **改走公网**：`https://api.vilavi.cn/pb/`，前端加钉钉登录；容器只绑 `127.0.0.1`，
  公网 8412 仍拒绝连接。NGINX 只加了一段 `location /pb/`（含
  `client_max_body_size 128m` —— 默认 1m 会 413 掉 11MB 的 PDF），
  改前备份、`nginx -t` 通过才 `systemctl reload`。
- **认证层**：复用公司 OIDC 桥与 `sellfox_shipping.auth_oidc` 的会话签名；
  state 改存 Redis（上游用内存 dict，多 worker 会「Invalid state」）；
  登录后跳回原页面；加可选白名单 `PB_ORDERS_ALLOWED_USERS`。
  **已知风险**：桥的 corpId 校验时灵时不灵，实际上是任何钉钉用户都能登录，
  白名单是补这道口的（当前留空，待确认使用者后填）。
- **修两个界面问题**：①「处理完了左上角还显示处理中」是真 bug ——
  顶部状态标签不在轮询区域内，改为轮询到终态时整页 reload（已用 running→succeeded
  的确定性实验验证）；②提交后加「正在上传，请勿关闭页面」反馈。
- **无货 SKU 做成配置项**：`PB_ORDERS_DEFAULT_NO_STOCK` 预填表单、可随手改，
  改断货情况只需改 .env + `docker compose up -d`。
- **新增 URL 前缀支持**：`PB_ORDERS_URL_PREFIX`，同一份镜像既能挂根路径也能挂 `/pb/`。
- **新增 22 个测试**（共 64 个）：闸门拦截、签名/篡改/过期 cookie、白名单、
  登录回调（state 一次性、return_to）、开放重定向防护、前缀渲染、无货预填。
- **公网验收**：上传 11.2MB 用 0.62 秒；**12MB 标签 PDF 4.7 秒完整下完**（之前下不完）；
  真实批次 50 页 4 秒出件、1:1 通过、对账差全 0；产物与 Colab 等价
  （通途 xlsx 0/5000 单元格差异、标签 PDF 归一化时间戳后 0 像素差异）。
- **既有服务零影响**：6 个既有容器运行时间一字未变、无重启；
  `/`、`/oidc/`、`/sellfox/`、`/nas/mcp` 返回码改动前后完全一致。
- **用户实测发现并已修的 bug**：登录后跳到 `https://api.vilavi.cn/`（域名根路径，
  那是公司的 new-api 大模型路由），而不是 `/pb/`。根因是 `return_to` 记的是
  **反代剥掉前缀后的应用侧路径**（`/`），登录后直接拼成域名根。
  修法：闸门把 `return_to` 补成浏览器可见的完整路径（`/pb/...`），
  `safe_return_to` 同时限制只能回到本前缀之下（顺带挡住跳到同域其它服务）。
  已加回归测试。教训：**前缀化部署下，「应用侧路径」与「浏览器看到的路径」必须分清**。

## 2026-09-22（第七轮：部署到 EN 测试服务器）
- **已部署**：EN 测试服务器（`sh-erpnext-test`）的 `/opt/pb-orders`，
  Compose 项目 `pb-orders`，入口 **`http://100.119.28.72:8412`**（仅 Tailscale）。
  该栈是与 EN 并列的**独立服务**，不是 EN/Frappe Custom App，不接入 bench。
- **构建坑**：服务器上 `pypi.org` 索引可达，但容器内下载包文件（`files.pythonhosted.org`）
  超时；必须 `--build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple`。
  Docker 守护进程已配 daocloud 镜像源，`python:3.11-slim` 可直接拉取，`redis:7-alpine` 机器上已有。
- **资源限额按实测下调**：真实 50 页批次峰值 RSS ≈ 492MB，而服务器可用内存仅约 1.9Gi，
  故 worker 1g / web 384m / redis 128m（可用环境变量覆盖）。
- **隔离验证**：既有 6 个容器（nas-mcp / new-api 系列 / sellfox-api-proxy）部署前后
  **运行时间一字未变、无重启**；仅新增 `pb-orders-net`；公网 8412 端口拒绝连接。
- **远端验收**：脱敏合成样例上传→后台 1.3 秒出件→1:1 通过、对账差全 0、三件产物可下载；
  `docker compose restart` 后三个容器仍 healthy，已成功任务仍可查、下载仍 200。
- **未做**：页面无登录鉴权（只靠 Tailscale 限制）、保留策略无定时清理、未接 NGINX、
  代码版本标记是人工填的 `pb-web-20260922`。

## 2026-09-22（第六轮：Phase 1 网页版 + 隔离 Docker 落地）
- **新增 `service.py`**：把编排从 CLI 抽成结构化服务层（`run_job` / `JobOptions` / `JobResult` /
  `PBJobError`），硬校验失败**不产出任何产物**；`run_pb_orders.py` 退化为薄适配器，
  输出格式与退出码不变。重构后重跑 20260921：通途 xlsx 0/5000 单元格差异、
  背贴 PDF 字节与像素一致、标签 PDF 归一化时间戳后 0 像素差异 —— 与重构前、与 Colab 等价。
- **新增网页版**：FastAPI + Jinja（无 CDN/SPA）+ Redis/RQ worker + SQLite 任务库。
  上传 → 建任务 → 后台处理 → 页面看对账与校验明细 → 逐个下载；关浏览器不影响处理。
- **新增隔离 Docker 栈**：独立 Compose 项目 `pb-orders`、独立网络与 Redis、
  容器名全 `pb-orders-*`、端口默认仅绑回环；不改动任何既有服务。
- **离线原则落地**：worker 强制 `cache_only=True`，缓存缺失直接失败（`cache_missing`），
  绝不在出件路径上访问 Google。
- **修两个真实缺陷**：`--allow-unmatched` 的 NA 穿透（reportlab 画 `nan` 崩溃 +
  背贴 `IntCastingNaNError`）现在补可见占位符与「一页=一件」；无货拆分时
  标签页/背贴页对账总数与分项打架，改为全量口径并按 `total - 各分项` 实算 diff。
- **新增 42 个自动化测试**（合成夹具，不需要 Redis 与客户数据），覆盖服务层、
  存储层、任务库与 Web 全链路。
- **实测**：真实批次（11MB PDF / 50 页）上传后后台 6 秒出件；无货拆分（真实 2 个 SKU）
  得 有货 37 / 无货 13、四条对账差全 0；停 worker 造出中断任务 → 重启 Web 标
  `worker_interrupted` 且可重跑，已成功任务重启后仍可下载；故意用 49 页 PDF 触发 1:1 失败，
  页面只显示可读原因与错误码，0 产物、0 路径泄露。
- **未完成**：本机 Docker Desktop 启动失败（`connect ENOENT \\.\pipe\errorReporter`），
  容器构建与 `docker compose up` 未在本机实测（`docker compose config` 已通过）；
  本地验收改用 WSL 的 Redis + 本机 Python 进程完成。EN 测试服务器尚未部署。

## 2026-09-22（第五轮：EN 测试服务器部署架构调研）
- **新增**: `reference/server-deployment-architecture.md`，对比 Frappe Custom App、同步 FastAPI、FastAPI + Redis/RQ、SPA、Streamlit/Gradio。
- **结论**: 第一阶段采用独立 FastAPI + Jinja/HTMX + Redis/RQ worker；任务、输入、报告和输出持久化，浏览器关闭或 Web 重启不影响已入队任务。
- **离线原则**: 普通 PB 出件只读本地 SKU 名称缓存；Tailscale/OpenWrt 美国出口仅在管理员刷新 Google Sheet 缓存时显式启用，不作为运行依赖。
- **边界**: 暂不做 SPS 自动下载，也不提前建设通用低代码处理平台；第二个同类流程出现后再抽 job/artifact/auth/storage 公共层。
- **依据**: 核查仓库内 `sellfox_shipping` 上传、artifact、OIDC、Docker 模式和 `EN_API/image_upload_app.py`，并对照 FastAPI、Frappe、Tailscale 官方文档；原始 URL 已写入文档。

## 2026-09-22（第四轮：把一致性验证做成可复跑脚本）
- **新增**: `compare_runs.py` —— 一条命令把本工具当天三个产物与 `<dir>/Colab处理/` 的三个逐项对比：
  通途 xlsx **逐单元格**、背贴 PDF 页数/字节数/**逐页像素**、标签 PDF 页数/几何签名/逐页像素，
  并额外做一次「用 Colab 里的时间戳重建标签 PDF 再比」——把「差异只来自生成时刻」从猜测变成证明。
  退出码 0=一致 / 1=有实质差异。
- **背景**: 用户昨天发出的仍是 Colab 版（本工具产物当时尚未验证）。本脚本就是为了让用户
  不必依赖口头结论：下一批两边都生成、跑一次、显示 ✓ 再用。
- **当日结果**: 通途 xlsx 0/5000 单元格不同；背贴 PDF 字节数一致(65,576)且**像素 0 差异**；
  标签 PDF 100 页几何签名一致，像素差异 167,832 全部来自时间戳，**换成 Colab 时间戳重建后 0 差异**。

## 2026-09-21（第三轮：无货拆分）
- **新增**: `--no-stock` 指出无货 SKU 时，按「页 = 包裹」把出件拆成两份，**默认流程不变**：
  - 主标签/背贴 PDF 只含**有货**订单的页（避免误发无货的）
  - 另出 `无货{N单M件}-{MM.DD} …` 子集标签/背贴，给无货那几单单独留着
  - 通途额外出 `PB_1_不可导入_无库存_` / `PB_2_导入_库存有货_`
- **新增**: `--no-stock-note` 自定义无货子集文件名里的描述（历史写法如 `4单6个三角灰97`）。
- **新增**: `pb_label_pdf.extract_pages()` —— 按页序抽出子 PDF。
- **改**: 1:1 硬校验与 join 改为对**全量**订单行做（原先对过滤后的集合，给了 `--no-stock` 会直接中止）；
  join 必须用全量行，否则无货页拿不到 SKUxQTY、标签上会缺 SKU。
- **验证**: 模拟无货（`CENC/LINEN-YELLOW-60` + `CEN1607NLINEN-IVORY-97`）
  → 通途 45 可导入 / 5 无库存；主标签 45×2=90 页、无货标签 5×2=10 页；
  主/无货背贴 `PO: PO-Line` 集合**交集为空、并集 = 全量 50 页**；主标签内**无无货 SKU**。
  回归：不给 `--no-stock` 时输出与改动前**逐页文字一致**（差异仅运行时间戳）。

## 2026-09-21（第二轮：修时间戳位置 + Acrobat 差异定位）
- **修复**: 叠加页时间戳坐标的**单位翻译错误**。notebook 的 `drawString(x5 + 30, y5 + 140)` 里
  `36 * mm` 已是 point，`+ 30 / + 140` 加的是 point；我误按 mm 写成 `(66mm, 215mm)`，
  导致两个时间戳都落到打包单区域、**标签页没有时间戳**（用户肉眼发现）。
  常量区改为按 notebook 变量名一一对应（`X1..X7, Y1..Y7`），不再手工换算单位。
- **验证**: 把时间戳替换成 Colab 那个值重建后逐页 diff —— **100 页 0 个不同像素**，
  与当天真实 Colab 产物像素完全一致（此前只能做到"差异仅在时间戳区域"，无法排除其他偏差）。
- **定位（未改）**: Colab 产物在 Windows Acrobat 打开全白、Chrome 正常；本版两者都正常。
  可验证差异只有：Colab **每页 /Resources 有 2 个内联字体字典**（PyPDF2 `merge_page` 写法），
  今天 200 个 / 09.17 84 个 / 09.14 128 个 —— 长期存在，非当天引入；本版为 0。
  页面几何、图片对象（52 种 / 10.91MB）两版一致，qpdf 对两版均不报错。

## 2026-09-21
- **初始化**: 创建 OKF bundle（index.md / log.md / reference/ / lessons/）。
- **新增**: `run_pb_orders.py` — 总入口。`--dir` 自动挑当天最新 Packslip PDF 与订单 CSV；
  编排步骤 1-2/3/4/4.2；汇总报告 + 数量对账；1:1 硬校验；`--dry-run` / `--no-stock` /
  `--check-shipment` / `--allow-unmatched` / `--cache-only` / `--out`。
- **新增**: `sps_pb_pdf.py` — 步骤 1-2。PyMuPDF 抽取每页 `Purchase Order Number` 与 `Item Number`，
  派生 `Line` / `Line Count` / `PO Number-Line`；`join_pages_with_orders` 按 (PO, Item Number=Buyer Catalog #) 关联 SKUxQTY。
- **新增**: `pb_tongtu_excel.py` — 步骤 3。SPS 订单 CSV → 通途导入 xlsx：
  组内 ffill → 留 D 行 → 按 Qty 拆行 → 派生 SKUxQTY → 删 31 列 → 砍到 ≤100 列；
  无货 SKU 过滤（默认空 = 不过滤）产出 `PB_0/PB_1/PB_2`。
- **新增**: `pb_label_pdf.py` — 步骤 4。SKUxQTY 叠加页（A4 竖版、文字转 90°、箭头/剪刀/时间戳）→
  逐页 merge → 每页裁成「打包单（rotate+scale 0.732）」与「UPS 标签（rotate）」两页。
- **新增**: `pb_back_label_pdf.py` — 步骤 4.2。读 `US SKU Name` → `SKUName`（重试 + 本地缓存回退），
  中文名去英文后缀（nltk，可降级）、西语名含中文则清空，去重后关联 `Vendor Style`，
  生成 4×2 英寸背贴 PDF（`PO: PO-Line` + Code128 + 中/西品名表）。
- **修复（相对 Colab）**: pandas 3.0 兼容（`ffill` / `groupby.ffill` 丢键 / `fillna(inplace=True)` 静默失效）；
  `copy(page)` 共用 `/Contents` 导致 `scale_by` 污染标签页（改为单次读取 + 自实现缩放 + 共用流断言）；
  凭证改读父仓库 secrets/（支持 worktree 向上查找），不再明文硬编码私钥；
  背贴 QTY 由 `1.0` 修为 `1`；名称表重复键去重 + 告警；
  `PO Line #` 保持字符串（`to_numeric` 会让导出值 `'1'` 变 `1`，与 Colab 不一致）。
- **体积修复**: 先用「两趟处理各写一个中间 PDF」修缩放污染，结果同一张图各存一份 ——
  图片对象 130→260、体积 12.8MB→24MB（超邮件附件限制）；`compress_identical_objects()` 只压到 181。
  改为**同一 reader 单趟读取 + 自实现缩放**后回到 130 个对象 / 13.0MB，且快 25 倍。
- **实测（20260921）**: PDF 50 页 / 唯一 PO 40 / 通途 **50 行 × 100 列** / join 未匹配 **0** /
  标签 PDF **100 页** / 背贴 PDF **50 页**；ASN 核对 50 件全发无缺货。
- **A/B 验收（对比用户当天 16:44 的原 notebook 产物 `Colab处理/`）**:
  通途 xlsx **5000 单元格 0 处不同**；背贴 PDF **渲染像素完全相同**（字节数也一致 65,576）；
  标签 PDF 差异仅剩时间戳竖带（x 382..396）；页面 mediabox/cropbox/rotate 与图片 bbox 完全一致。
  另与 20260917 历史产物同源对照一致。
- **未做**: 原 notebook 步骤 3.x（赛狐导入）、4.3（按仓库分拆，20260831 起停用）。
  （「无货子集」已在 2026-09-21 第三轮实现。）

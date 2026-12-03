---
okf: v0.1
type: Reference
title: SPS 门户的 IA 与 AKN 操作 — 断货后重发 Inventory Advice / PO Acknowledgement
date: 2026-10-16
last_updated: 2026-12-03
category: workflow-issues
module: pb_orders
problem_type: workflow_issue
component: tooling
severity: high
applies_when:
  - "预检筛出断货 PO，要先判断「这单到底要不要重发 AKN」—— 读 Order 的 Ship No Later / Delivery Requested 与计划到货日比较"
  - "PB 断货后要在 SPS 上给某个 PO 重发 PO Acknowledgement（EDI 855 / AKN），填新的 expected ship date"
  - "要把断货 SKU 的库存 / 在途 / 到货日同步进每天自动发的 IA"
  - "发现已经发出去的 IA 报的库存是错的，要补一批纠正"
tags: [pb, sps, inventory-advice, acknowledgement, edi, stockout, sps-portal]
related_components: [pb_orders, ups_track]
---

# SPS 门户的 IA 与 AKN 操作

## Context

PB 断货后有两条必须在 **SPS 门户**上做的动作，此前**全无步骤记录**（`sps_automation.py` 只会每天自动发 IA，
不做 AKN）。2026-10-16 实际操作两单（`138093033` 楔形枕白194、`138099748` 三角靠枕黄60）把两条都跑通了。

两条动作对应的 EDI：

| 简称 | EDI | 作用 |
|---|---|---|
| **IA** | 846 Inventory Advice | 告诉 PB「我们各 SKU 有多少可发」 |
| **AKN** | 855 PO Acknowledgement | 对某个 PO 回复「确认 + 新的预计发货日」 |

门户入口：`https://commerce.spscommerce.com/fulfillment/transactions/list/`，partner = `WILLIAMS SONOMA INC`，
登录账号 `us@mxdeals.com`。

## Guidance

### 0. 先判断：这一单到底要不要重发 AKN

**断货 ≠ 必须重发 AKN。** 判据是「我们的计划到货日」与「PB 给的最晚发货日」谁更晚：

```
计划到货日（= 能发货的最早日期） ≤ Order 明细行的 Ship No Later
    → 来得及，只点开 Order 即可，不要重发 AKN
计划到货日 > Ship No Later
    → 必须重发 AKN，把 Expected Ship/Pickup 改到计划到货日、Delivery 改 +7 天
```

**日期从哪读（关键）**：

- **读 Order 单据**（不是 Acknowledgement）明细行的 `Delivery Requested` / `Ship No Later`。
  这两个日期是 PB 下单时给的，实测 **Delivery = Ship + 7 天**。
- **原 Acknowledgement 的表头日期常常是空的** —— 我们的 ACK 类型是
  `Acknowledge - No Detail or Change`，`Expected Ship/Pickup Date` 与
  `Current Scheduled Delivery` 都不填。所以「SPS 现在认为哪天发」要去 **Order** 上读，
  拿空白 ACK 当基准会误判。
- **批量预判（2026-12-03）**：SPS 导出的订单 CSV（`check0stock order xNN ….csv`）每个 D 行
  已带 `Ship No Later Date` 与 `Requested Delivery Date`，可先对整批做「要不要重发」初筛；
  真正操作前仍以 Order 单据核对为准（导出与门户偶有先后）。

**2026-10-19 实测（同日 4 单断货）**：

| PO | SKU | 计划到货 | Ship No Later | Delivery Requested | 结论 |
|---|---|---|---|---|---|
| 138112580 | 草绿153 | 10/30/2026 | 11/09/2026 | 11/16/2026 | 来得及，**不重发** |
| 138113357 | 白194 | 01/19/2027 | **10/29/2026** | **11/05/2026** | **重发** → 01/19/2027 / 01/26/2027 |
| 138121964 | 黄138 | 11/17/2026 | 11/25/2026 | 12/02/2026 | 来得及，**不重发** |
| 138126605 | 白194 | 01/19/2027 | 02/03/2027 | 02/10/2027 | 来得及（PB 已按长周期给期），**不重发** |

> 同一 SKU 的两单可能给期不同（白194 的 `138113357` 是默认 14 天、`138126605` 是 3 个半月），
> **必须逐单看**，不要按 SKU 一刀切。

### 1. 重发 AKN（PO Acknowledgement，填新 expected ship date）

```
交易列表搜 PO 号 → 打开该 PO（Order 单据）
→ Workflow 面板「Order Status → Acknowledgement」旁的 New
→ 弹窗 Step 3/4：Type = PO Acknowledgement，Document Creation = Auto Fill - Recommended
→ Create New → 进 Data Entry
→ 卡片右侧「Expand for full view」
→ 改两个字段：
     Current Schedule Ship Date     = 下一批发货日
     Current Schedule Delivery Date = Ship + 7 天
→ Save（**只存草稿**）
→ 点 Send Document → 确认 Continue
```

**⚠️ 坑：一次 Send 不一定真的发出去。** 2026-10-16 两次实测都是同一个模式：

```
点 Send Document → Continue
   → 当前单据变成 "Overwritten Draft"（Send 按钮消失）
   → 同时冒出一条**新的 Saved 草稿**（日期已带过去）
   → 打开那条新草稿 → 再 Send Document → Continue
   → 状态变 In Transit   ← 这才是真发出
```

**但 2026-10-19 实测只发一次就成功了**（Send + Continue 后直接跳出
`1 document for <PO> source document has been sent`，交易列表里出现当天的新 ACK，状态 `Accepted`）。
所以别死记「必须发两次」——**判据是交易列表**：

```
搜 PO 号 → 应看到 1 条 Order + 2 条 Acknowledgement
第二条 ACK 的日期 = 今天，且状态 Accepted / In Transit → 成功
只有一条 ACK（还是旧日期）→ 没发出去，回去对新草稿再 Send
```

`Accepted` 是 PB 侧回执后的终态（比 `In Transit` 更后一步）；当天处理快时会直接跳到这里。

### 1.1 部分缺货 PO：只对缺货那一行重发 AKN（2026-12-01）

普通 AKN 是 `Acknowledge - No Detail or Change`（整单）。当一个 PO 有多行、**只有某一行缺货**时，
整单 AKN 会把已发运的行也改期。做法：

1. 建 AKN 时仍选整张 Order（Source 只有整单可选）；
2. Data Entry → Expand → **Detail** 标签；
3. 在 Detail 的 Item 表里只保留缺货那一行（`Add a Line Item` 选 Buyer/Vendor；多余行点行尾垃圾桶删除）；
4. 点该行 **Item Acknowledgement** 列的嵌套表图标 → 弹窗：
   - 第 1 行：`Item Accepted - Date Rescheduled`，Quantity=原始数量，
     Date Type=`Current Schedule Ship Date`，Date=新 ship date；
   - 第 2 行：同样 `Item Accepted - Date Rescheduled`，Quantity=原始数量，
     Date Type=`Current Scheduled Delivery Date`，Date=+7；
5. 关闭弹窗 → Save → Send → Continue；交易列表应出现当天新 ACK `Accepted`。

2026-12-01 实例：PO 138462052 两行，3710853 已发、4020032 缺货；只对 4020032 做上述两行
（Ship 02/25/2027、Delivery 03/04/2027），整单其他行不动。

### 2. IA 每天自动发，模板就是「内容」

每天的定时任务从模板 **`IA Template 20250605 x100`** 建一份 IA 发出去。
**改模板 = 改以后每一天发的 IA**，比一次性的补发更根本。

**⚠️ 入口不是模板文档页**：打开状态为 `Template` 的那条单据后，页面上**没有** Create New
（2026-10-21 实测只有 Edit Tags）。正确入口是**交易列表右上角的 Create New**：

```
交易列表 → 右上 Create New
→ 1 Select Trading Partner: WILLIAMS SONOMA INC
→ 2 勾选「I don't have a source document.」→ 选 Inventory Advice
→ 3 选「Select an existing template」→ 下拉选 IA Template 20250605 x100
     Number of Documents = 1
→ Create New → 进 Data Entry（1 份草稿，页面标题可能是 UNDEFINED，正常）
→ 点卡片「Expand for full view」→ Detail 标签
→ 表格滚到目标行（虚拟化，只渲染可视区；直接 scrollTop = scrollHeight 到底）
→ 逐行改：Stock Quantity / On Order Quantity / On Order date
→ 【不要点单据的 Save】← 那是保存单据，不是保存模板
→ ⋮（dataEntry_document-actions-dropdown）→ Manage Templates
→ ● Overwrite an Existing Template → 下拉选 IA Template 20250605 x100 → Save
→ 绿条 "Template of this document has been overwritten."
```

**改表格单元格的正确手法（先照这个做，别试 `fill()`）**：

| 列 | 编辑器 | 操作 |
|---|---|---|
| Stock Quantity / On Order Quantity | `textarea.handsontableInput` 浮层 | 点单元格 → **JS `focus()` 那个 textarea** → `keyboard.type('0')` → `keyboard.press('Enter')` |
| On Order date | `input`，placeholder `MM/DD/YYYY` | 点单元格（input 自动聚焦）→ `keyboard.type('01/19/2027')` → `Enter` |

**不要用** `locator.fill()` 或 JS 直接设 `textarea.value` + `dispatchEvent` —— Handsontable
不会把这当成提交，单元格仍显示旧值（2026-10-21 实测反复踩）。**必须走真实键盘事件 + Enter。**

**⚠️ 覆盖模板不是原地改，而是生成一个新的模板文档**顶替旧的（旧的那份变成 `UNDEFINED / Saved` 草稿）。
所以「打开原文档看内容」会看到**旧值** —— 要**从列表点开状态为 `Template` 的最新那份**才准
（覆盖后列表里会出现一条新的 Template 文档，时间就是刚才）。

### 2.1 IA 模板的取值口径（2026-11-16 用户明确）

**不要自己猜**；模板里的每个 SKU 按当前库存状态二选一：

| SKU 状态 | Stock Quantity | On Order Quantity | On Order date |
|---|---:|---:|---|
| **有货** | **100** | **留空** | **留空** |
| **无货** | **0** | **50** | **该 SKU 的到货日** |

- 有货 SKU **不要填 On Order**（也不要保留旧的 On Order/日期）。
- 无货 SKU 才填 `On Order = 50` + 到货日；同一到货批次用同一个日期。
- 2026-11-16 实例：黄色97、黄色60 → `0 / 50 / 11/18/2026`；
  TT0031010K0062878、TT0031010K0062880 → `0 / 50 / 01/19/2027`；
  其余模板 SKU → `100 / 空 / 空`。
- 项目里没写死的取值，**先问用户**再改模板。

**清空单元格**：
- `On Order Quantity`（数字）：点单元格选中后按 **Delete**（不要进 textarea 再退格，容易回滚）。
- `On Order date`：点单元格让 `MM/DD/YYYY` 输入框聚焦 → `Ctrl+A` → `Backspace` → `Enter`。

**加新 SKU 行**：`Add a Line Item` 会打开 “Select items to include” 选择器；勾选后 `Continue`。
若模板/选择器已自动带出建议行，可能出现**重复行**（相同 Line Number、一个带 On Order 一个不带）；
先核对行数，再用每行右侧垃圾桶删掉多余行。**每款只能保留一行。**

### 2.2 新 SKU 第一次进 IA：Item Sourcing → Auto Sourcing → 模板 → 7 天补发（2026-12-01）

新上线的 SKU **不会自动出现**在 IA 的 `Add a Line Item` 里 —— IA 的选品列表来自 Auto Sourcing 规则。
顺序：

1. **Item Sourcing**（`/fulfillment/items/`）→ Add Item：Part Number=Vendor SKU、Part Description、
   Unit Cost、Product Type（如 `Home - Bedding Accessories`）。
   - 搜索/导入前先把左上角 **Key Item ID 从 `UPC` 改成 `Part Number`**，否则新物料搜不到。
2. **Settings → Auto Sourcing → WILLIAMS SONOMA INC - Inventory Advice → Detail → Edit repeatable group**：
   - 点 `Add a Line Item`（**不要用 Import**）→ **双击**单元格填写：Line Number（顺延）、
     Buyer Part Number（PB 买家号）、Vendor Part Number（TT SKU）、Product Description、
     Stock Quantity（可先填默认值，如 20）；
   - 多余空行点行尾垃圾桶删除，**不要留空行**；
   - `Apply` → 页面右上 `Save`（Activated 保持开）。
3. 回 **IA 模板**：Create New → Inventory Advice → 选 `IA Template 20250605 x100` → Create New →
   Detail → `Add a Line Item`，此时新 SKU 已可搜索/勾选；
   - 按 §2.1 设 Stock/On Order/日期：有货=100/空/空，无货=0/50/到货日；
   - **不要点单据 Save**，走 ⋮ → Manage Templates → Overwrite → 选模板 → Save，确认绿条。
4. **补发 7 天**：模板只影响 7 天后；按 §4 一次建 7 份，日期填今天…今天+6，编号唯一，
   勾选后底部工具条 Send → Continue。

2026-12-01 实例：TT0312673K0064329（329）/ TT0312672K0064328（328）第一次进 IA；
Auto Sourcing 39→41 行；模板 329 `0/50/02/25/2027`、328 `100/空`；
补发 `IA20261201-1…-7`（12/01–12/07）全部 Accepted。

### 3. ⚠️ IA 的关键特性：**单日、且日期 = 发送日 + 7**

实测今天发出的那份：

```
Inventory Advice #:        IA7_20261016_124353      ← 编号里的 20261016 = 发送日
Inventory Advice Date/Time: 10/23/2026              ← = 发送日 + 7
Report Start Date / End Date: 空
```

→ **IA 只覆盖「一个日期」，而且那个日期是发送日往后 7 天。**

**推论（重要）**：**PB 对某一天 X 的库存认知 = 第 X−7 天发出的那份 IA 决定的。**
所以**改了模板或补了库存，只能影响 7 天后的那一天**；**已经发出的那 7 天（今天 ~ 今天+6）仍然带着旧值。**

### 4. 补发 IA 纠正错误窗口 —— SPS 支持一次发多条

改完模板后，把「已经报错的窗口」按天补一遍：

```
交易列表 → 右上 Create New
→ 1 Select Trading Partner: WILLIAMS SONOMA INC
→ 2 Select Document type: 「I don't have a source document.」→ Inventory Advice
→ 3 Select an existing template → IA Template 20250605 x100
     并填 【Number of Documents】(最多 100)   ← 关键：一次建 N 份
→ Create New → 进 Data Entry（N 份草稿）
→ 逐份改 Inventory Advice #（编号）与 Inventory Advice Date（日期）
→ 勾选 N 份 → **底部悬浮工具条的 ✈**（不是卡片上那个）→ 确认 "send all N documents"
```

**几个坑**：

- 批量建的 N 份**日期全都继承模板里的旧日期**（本次是模板里存的 `07/09/2024`），**必须逐份改**。
- 编号：手工补发时不必沿用脚本的 `IA7_{发送日}_{时分秒}` —— 直接用 **advice date**（如 `20261016`）更好认。
- 日期字段是 date-picker，`fill()` 能直接写；也可点开日历选（`>` 翻月）。
- 编辑后**表格会滚回顶部**，要重新滚到底才能看到目标行。
- 发送按钮在**底部悬浮工具条的 ✈**，前提是**先把卡片勾选**（勾选后底部才会出现 `N Items Selected`）。
- **同一 advice date 再发一份不会覆盖旧单，而是多出一份 IA**。2026-11-16 修正错误值后重发 11/16–11/23，
  交易列表每个日期都有两份 `Accepted`（旧 3:11 / 新 4:06-4:07），**以最新时间为准**；
  如果业务只认某一份，需要另外约定/加 tag，不能靠“重发自动替换”。

### 5. 每次改动后要核对

- AKN：**交易列表搜 PO，确认出现今天的新 Acknowledgement 且状态 `Accepted` / `In Transit`**；
  再打开新 ACK 核对 `Expected Ship/Pickup Date` 与 `Current Scheduled Delivery` 两个值
- IA：模板列表里那份 `Template` 的**内容**（用它的 Content 视图逐行核）—— 注意别读成旧文档
- 都可在交易列表按 PO 号 / 编号搜出来回查

## 6. 给 Agent 的可执行细节（Playwright MCP）

**这套流程 Agent 可以自己点**（本次就是这么做的）。以下是复现所必需的选择器与坑，省得下次重新摸。

### 6.1 页面结构：两层 iframe，且**跨域**

```
page
└─ iframe[data-testid="app-frame"]        ← SPS 应用壳
   └─ iframe(再一层)                       ← 单据内容渲染在这里（blob:…sps-cdn.com）
```

**⚠️ 跨域**：`page.evaluate` 进不去内层（`contentDocument` 为 `null`）。**只能用 Playwright 的
`page.frameLocator('[data-testid="app-frame"]')`** 定位；要读单据内容时遍历 `page.frames()` 找含目标文本的那个 frame。

### 6.2 常用选择器

| 用途 | 选择器 |
|---|---|
| 文档搜索框 / 搜索按钮 | `searchField__input` / `advancedSearchToolbarSearchBtn` |
| 交易列表行 | `table tbody tr`（`filter({hasText})` 定位） |
| Create New（列表右上 / 模板文档） | `getByRole('button', {name:'Create New'})` |
| 展开卡片 | `dataEntryCard__expanding` |
| Detail 标签 | `getByRole('tab', {name:'Detail'})` |
| **IA 编号 / IA 日期**（卡片头部） | `inventoryAdvice.header.reference-input__input` / `inventoryAdvice.header.reportDate-input_date_input` |
| AKN 的两个日期（展开后） | `poAck.header.scheduleShipDate-input_date_input` / `poAck.header.scheduleDeliveryDate-input_date_input` |
| 单据 ⋮（More Actions） | `dataEntry_document-actions-dropdown` |
| **批量发送（底部工具条）** | `dataEntry_document-actions-send`，**且 boundingBox().y > 900** 才是底部那条 |
| 确认弹窗的「继续」 | `modalOkBtn` |
| 覆盖模板的 radio | `radioBtnOverwriteTemplate__radio-input`（用 `.check({force:true})`，直接被 label 挡住） |

### 6.3 三个操作层面的坑

1. **表格是 Handsontable，提交只认真实键盘事件**：点单元格进编辑态后出现
   `textarea.handsontableInput` 浮层。**先 `evaluate` 里对它 `focus()`，再用 `page.keyboard.type()`
   + `keyboard.press('Enter')`**。不要用 `locator.fill()`，也不要在 JS 里设 `value` + `dispatchEvent`
   —— 单元格会显示旧值（2026-10-21 反复实测）。清空再填：`Ctrl+A` → 输入 → `Enter`。
2. **编辑后表格会滚回顶部**：行是虚拟化的，目标行会离开 DOM。**每次改完要重新滚到底**
   （`scrollTop = scrollHeight`）再定位行。
3. **日期单元格是 `input`（placeholder `MM/DD/YYYY`）**：点单元格后 input 自动聚焦，
   `keyboard.type('01/19/2027')` → `Enter`。不要依赖 `fill()`；点日历用坐标也可，但坐标每次会变。

### 6.4 建议的执行顺序（一次跑完）

```python
# 伪代码
fr = page.frame_locator('[data-testid="app-frame"]')
# A. 改 IA 模板（入口是列表右上 Create New，不是模板文档页）
列表 → Create New → Partner → 勾 "I don't have a source document." → Inventory Advice
     → Select an existing template → Number of Documents = 1
     → Create New → Expand → Detail → 滚到目标行
     → 单元格：JS focus textarea + keyboard.type + Enter（数量）；input + type + Enter（日期）
     → ⋮ → Manage Templates → Overwrite → 选模板 → Save
# B. 批量补发
列表 → Create New → Partner → "I don't have a source document." → Inventory Advice
     → Select an existing template → 填 Number of Documents
     → 逐份改 reference / reportDate（header 的 input 可直接 fill）
     → 勾全选 → 底部 ✈（用 send 按钮的 last()，本次在 y≈850）→ modalOkBtn
# C. 核对
列表搜索编号/PO，看状态是 In Transit（AKN）或 Accepted（IA）
```


- **IA 是「发送日 + 7」的单日报告**，这个特性决定了「改了模板为什么不等于改了一切」：
  已经发出去的那 7 天窗口**不会自动回填**，必须**逐天补发**。不知道这点就会以为改完模板就完事。
- **一次 Send 发不出去**这件事很反直觉：界面上会显示成功样式的状态变化，但单据其实还是草稿；
  不认「`In Transit` 才算发」就会把「没发出去」当成「发出去了」。
- **覆盖模板生成新文档**这个行为会让人误判「改动没生效」（打开旧文档看还是旧值）。
- 这两条动作**每天/每批都要做**，且都作用在**发给零售商**的单据上，做错的代价由对方承担。

## When to Apply

- 预检筛出断货 PO，先判断要不要重发 → §0（读 Order 的 Ship No Later 比计划到货日）
- 断货件要改 SPS 侧的预计发货日 → §1（AKN）
- 断货/到货导致可发库存变化 → §2（改模板）
- 发现 IA 报错了库存 → §3 先算窗口，再 §4 批量补发
- 任何一次 SPS 操作之后 → §5 核对

## Examples

**2026-10-19 实测（同日 4 单断货，先判断再动手）**

- 4 单全部只做了「点开 Order（New → Open）」，然后逐单比日期：只有 `138113357`（白194）
  的计划到货 01/19/2027 晚于 Ship No Later 10/29/2026 → 单发这一单 AKN：
  `Expected Ship/Pickup = 01/19/2027`、`Current Scheduled Delivery = 01/26/2027`，新文档
  `3036283408`，状态 `Accepted`。其余三单**没有发**（详见 §0 表）。
- **一次 Send 就成功**（与 10-16 的「两次」不同）—— 以交易列表出现当天新 ACK 为准。
- 四单操作过程都追加到了 Notion「PB 无货未发」对应行的「备注」。

**2026-10-16 实测（两单）**

- **AKN**：`138093033`（白194）填 Ship `01/19/2027` / Delivery `01/26/2027`；`138099748`（黄60）填
  `12/02/2026` / `12/09/2026`。两单都经历「第一次 Send 没发出去 → 对新草稿再 Send」才变 `In Transit`。
- **IA 模板**：把 `TT0031010K0062880` 改成 Stock 0 / On Order 50 / 01/19/2027；`CENC/Linen-Yellow-60`
  改成 Stock 0 / On Order 50 / 12/02/2026。其余 SKU 不动。
- **补发**：实测今天那份 IA 的 date 是 `10/23/2026`，而此前 8 天（10/16–10/23）报的都是旧值
  → `Number of Documents = 8` 一次建 8 份，日期分别 `10/16`…`10/23`，编号用 `20261016`…`20261023`，
  底部工具条一次发出 → 列表里 8 份全部 `Accepted`。

**2026-12-01 实测（11 单断货 + 两个新 SKU）**

- 11 个 PO AKN 全部按 02/25/2027（Ship）/ 03/04/2027（Delivery）重发，交易列表全部 `Accepted`；
- 138462052 两行、仅 4020032 缺货：按 §1.1 只对该行做 `Item Accepted - Date Rescheduled`
  （两行日期），未动已发的 3710853；
- 两个新 SKU 按 §2.2 走 Item Sourcing → Auto Sourcing（39→41 行）→ IA 模板覆盖；
  329 `0/50/02/25/2027`、328 `100/空`；
- 补发 7 天 IA：`IA20261201-1` … `IA20261207-7`（12/01–12/07），底部工具条一次发，全部 `Accepted`。

## Related

- [pb-stockout-post-shipment-closed-loop.md](pb-stockout-post-shipment-closed-loop.md) —— 断货后的四步闭环（清 invoice / Notion / 邮件 / SPS）
- [pb_orders/docs/reference/stockout-closed-loop.md](../../../pb_orders/docs/reference/stockout-closed-loop.md) —— 可执行版
- [.agents/skills/pb-orders/SKILL.md](../../../.agents/skills/pb-orders/SKILL.md) —— 触发词与可复跑清单
- `SPS_Selenium_Local/sps_automation.py` —— 每天自动发 IA 的脚本（只发 IA，不碰 AKN）

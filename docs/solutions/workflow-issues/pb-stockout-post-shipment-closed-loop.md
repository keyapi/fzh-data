---
okf: v0.1
type: Reference
title: PB 打单后才发现无货的闭环 — invoice 清理惯例、邮件成链、两套库存不能混用
date: 2026-10-16
last_updated: 2026-12-01
category: workflow-issues
module: pb_orders
problem_type: workflow_issue
component: tooling
severity: high
applies_when:
  - "美中仓回话说某 PO 实际无货，而这批已经出件/建了 ASN/invoice 也生成了"
  - "要在月底往钉钉提交 invoice 之前把无货件摘掉"
  - "要给 Diane 发断货通知邮件，想知道主题该不该新开一封"
  - "要报 restock date，但不确定该不该先查 EN 销售订单/生产/出货与钉钉头程"
  - "想拿 EN 的库存数或 SO 的未交量判断『还有多少货、在途多少』"
tags: [pb, stockout, invoice, diane, notion, erpnext, tongtool, closed-loop]
related_components: [pb_reconciliation, ups_track, tongtu_automation]
---

# PB 打单后才发现无货的闭环

## Context

PB 走 SPS dropship，正常流水线是「库存预检 → 出件（通途 xlsx + 标签/背贴）→ 建 ASN → 出 invoice」。
但**试探性发货**是常态：订单和标签照常发给美中仓，美中有货就发走，**没货才回头通知我们**。
所以存在一条绕过预检的路径 —— 出件都做完了，才发现某几单实际无货。

这条路径此前没有成文规范：invoice 怎么改、Notion 怎么记、邮件怎么发、SPS 后台点什么，
散落在历史批次的文件名和邮件里。2026-10-16 一次实际执行（PO 138093033 / 138099748）
把它整理成文，落到 `pb_orders/docs/reference/stockout-closed-loop.md` 与 skill `pb-orders`。

## Guidance

### 1. invoice 的「总额」写在**文件名**里

每批 `<批次>/invoice/` 下有一个 **0 字节 txt，文件名就是该批 invoice 总额**（如 `1596.54.txt`）。
摘掉无货单时：

```
新总额 已去除无货N单<PO…> 之前是旧总额.txt      ← 沿用这个句式，别自创
invoice x<新PO数> 已去除无货N单 <原时间戳>.csv
NotUsed/  ← 原始 csv + 原始总额 txt 原样搬进去
```

「新总额」= 旧总额 − 被摘单的 `Invoice Total`。`Invoice Total` 是第 **79** 列（1-based），
**只累加 `Record Type = H` 的行**。

### 2. 删 invoice 明细要**整块删**（H + 它的 D）

invoice CSV 里 **H 行才带 PO 号，D 行的 PO 列是空的**（与 `check0stock` 同构）。
只匹配 PO 号删 H 行 → 留下一堆孤儿明细行。要按「H 行决定这一块删不删」逐块处理。

回写保持 **UTF-8 无 BOM + LF**，且**只做行筛选、不重新序列化**（与 checked CSV 同一套理由：
SPS 导出的列数参差，过一遍 pandas 就变形）。

### 3. 通知 Diane 的邮件是**一条链**，不是一封封新开

主题首封 `SKU:<PB买家SKU> out of stock Vendor 5806`，之后**每次都回复上一封**，
主题滚成 `Re:RE: {EXT} SKU:<旧> out of stock  SKU:<新> out of stock Vendor 5806`。
取消类另起一条链：`Re:WSI WISMO/Cancel Request/CHAD - 5806 Centrade Inc <日期>`。

从 `us@mxdeals.com`（显示名 Service U.S.）发出，收件人是 PB 采购对接人 Diane
（**邮箱地址见历史邮件 / Notion 台账，不写进仓库**）。
模板见 reference 文档 §2 第 3 步。**可以直接用 SMTP 发**：Tencent Exmail `smtp.exmail.qq.com:465`（SSL），
账号 `us@mxdeals.com`（凭据见父仓库未跟踪处）。
**⚠️ Tencent Exmail 不会把 SMTP 发出的信自动存进「已发送」** —— 发完必须再 IMAP `APPEND` 一份到
`Sent Messages`，否则自己邮箱里查不到这条线。（`pb@icentrade.com` 是**只收不发**的 AP 汇款信箱，与发信无关。）

**带表格的状态回复先给自己发测试件**：给 Diane 的 Shipments/ACK/状态回复如果含 HTML 表格，
先发一封到 `us@mxdeals.com` 自检（multipart/alternative；HTML 里 `<table>` 存在、表头 + 数据行完整），
确认后同一正文再发 Diane；两封都 `APPEND` 到 Sent。2026-11-19 实测：先测后发，避免把压扁的表格发出去。

### 4. EN 的库存数**不能当可用库存**用

EN 侧**没有对接通途库存、不做扣减**（2026-10-16 用户确认），所以：
- EN 的 Bin（如 `美中USTX到货仓`）是账面数，**不代表实际可发**；
- **`美中USTX到货仓` 在未执行收货前一律不要看**（2026-11-19 用户再次强调）：
  它是到货在途的账面仓，数量再大也不能当可用库存；
- 判可用要看**通途**（`erp2_stocks_stocksquery`，含 `intransitStockQuantity`）。
- 实测两者差 351 件、方向还不一致（白153：通途 4 vs EN 94）。

将来考虑用**定时通途 API 同步**（赛狐侧已有每周同步通途库存的任务）。

### 5. SO 的「未交量」≠ 在途

`SO-26-00034`（194 白，60 件只交 1）看起来有 59 在途，但 **通途在途为 0**。
原因是这批货**已经出境**，在 EN 成品仓形成**预留**（预留量与未交量一一对上）——
即「SO 未交」表达的是「目的地还有多少没被消化」，不是「还在路上」。

**判在途的可靠来源 = 通途采购单**：`erp2_purchase_purchaseorderquery`（可按 `skus` 查），
看 `PONum` / 状态 / `purchaseArrivalDate`。实测该家族 55 张 PO 里只有 1 张未到货
（`PO021724`，6 件，且**通途没填到货日**）。

### 6. 别用通途库存判「断货」

通途为标记发货要先「报溢」，所以**可用库存恒 0 是常态**。断货判据是
PB 的 0 库存导出 + 美中仓人工回话；「真发」只认 UPS 取件。详见
[pb-out-of-stock-notification-and-zero-stock-orders.md](pb-out-of-stock-notification-and-zero-stock-orders.md)。

**通途「已发货 / despatched」是 WXP 的正常操作顺序，不是状态异常**（2026-11-19 用户明确）：

```
WXP 先在通途「标记发货」→ 标签/背贴发给美中 → 美中有货就发走，没货才回头告诉我们
```

所以打单后才发现无货时，通途里这单会挂着「已发货」、包裹甚至显示 `delivered` —— 这只是标记。
**不要要求作废或改成未发**；处理方式是 **在 GS「处理特殊订单」登记**，月底核算时删掉这单即可。
判断真发仍然只看 UPS 取件。

### 7. restock date 必须先查上游（EN SO/生产/DN + 钉钉头程）

**2026-10-22 补。** 断货不等于「没库存 → 拍一个 +3 个月」。给 Diane / Notion 的日期
必须从下面六处推出来，否则会把「其实有在途」「其实工厂已经做了」的货重复下单或报错日期：

| 要回答 | 查哪里 | 陷阱 |
|---|---|---|
| 有没有已下单未交 | EN **Sales Order** | SO 未交量 ≠ 在途（§5） |
| 生产做到哪 | EN **Production Plan / Work Order / Job Card** | 工单头部状态会滞后，看最后一道真实扫码 |
| 工厂出了没有 | EN **Delivery Note** | 部分出库按行看 |
| 在海上吗 / 何时到 | 钉钉 `2026年下单表`（`2026年度订单明细` + `物流信息表`→ZMT 号）+ `发货信息总表`（`物流跟踪Tracking`） | **用 EN 销售订单编号匹配，不是 `po_no`**；批次号只在首行有值，要向下填充 |
| 有没有采购在途 | 通途**采购单**（§5） | 通途可用库存恒 0 是常态（§6） |
| 海外仓还有没有 | 通途对应仓可用 | EN Bin 不能当可用库存（§4） |

**判定**：有在途且 ETA 早于客户最晚发货日 → 以在途 ETA 为准，不重复下单；
没有在途 → 用「补货下单日 + 采购/生产提前期」推，并**明确标注 TBC**。
**报出去的日期必须是工作日**：ETA / 预约送仓落在周末或节假日 → **顺延到下一个工作日**
（2026-11-19 实例：预约送仓 12/12 周六 → 报 12/14 周一）；临近圣诞也不要为了「多加几天」
写成 12/24 之后。
所有日期按 `事实 / 推导 / 估算 / 人工判断` 标注来源，别把估算写成事实
（参见 `docs/solutions/architecture-patterns/en-end-to-end-supply-chain-fulfillment-visibility.md`）。

**来源标签必须写全，不能混着说**：

- `Ship No Later` / `Requested Delivery` = **PB/SPS Order 明细行**；
- `01/19/2027` 这类「计划到货」= **IA 模板/补货计划**（估算/TBC），**不是 EN 出货 ETA**；
- EN 实际出货看 **Delivery Note / Shipment**；SO/PP/WO 只能说明下单与生产状态。
- 2026-11-19 实例：楔形白色153/194（TT0031010K0062878/80，**床楔形枕，不是三角靠枕**）
  同属 EN `SO-26-00125` / `PP-26-00040`，WO 仍 Draft、无 DN/Shipment；
  `01/19/2027` 只是 IA 计划值，不是 EN 已出货日期。

**SO 的 delivery_date 不是承诺，不能单独拿它推 ETA（2026-12-01 实测）**：SO 的 delivery date 只是
客户请求；本轮 WO 仍 Draft、planned_end 为空、0 工序卡，12/24 完全不可依赖。没有已开工/在途证据时，
按「下单日 + **至少 3 个月**」做安全预估并标 TBC；面料/资金紧张会再延
（实例：SO-26-00140 2026-11-25 下单 → 报 2027-02-25，而不是按 12/24 推的 2/3）。

### 8. WSI/Cancel 回信必须带 **HTML 表格**，纯文本会把表格压扁

2026-11-16 实测：Diane 的 `WSI WISMO/Cancel Request/CHAD` 邮件后面是**一整张 HTML 表格**
（`<table class="MsoNormalTable">`，最后一列 `Vendor Comment`）。回信时：

- 主题：`PO <PO> Cancel accepted Re:WSI WISMO/Cancel Request/CHAD - 5806 Centrade Inc <日期>`
- 正文：`Hi Diane` / `PO <PO> Cancel accepted` / `Best` / `Key`，下面引用原邮件
- **必须发 multipart/alternative：纯文本 + HTML**；HTML 部分嵌入原邮件 HTML，并把该行最后一个
  `<td>` 填成 `Cancel accepted`。只发纯文本时，客户端会把整张表压成一行。
- 发完 IMAP `APPEND` 到 `Sent Messages`；可以先用 `[TEST]` 主题发给自己检查表格。

### 9. 通途「付款日期」= 导入 xlsx 的 `PO Date`；超过 3 个月会从等待配货消失

`PBUS-137682252-2`：11/16 导入、`saleTime=11/16`，但 `paidTime=2026-08-12`（原 PO Date），
WXP 的「等待配货」只显示付款时间在 3 个月内的订单 → 这单看不到。处理：

- 补发旧 PO 时，服务层会把**导入 xlsx 用**的 `PO Date` 超过 90 天的改成当天（源 CSV/报告保留原值），
  并写 `report["po_date_adjustments"]` + warning。
- 手工单行补建 xlsx 时，`PO Date` 必须是**文本** `yyyy-MM-dd HH:mm:ss`；Excel 日期单元格会被通途
  拒收（付款日期格式不正确）。
- 相关：EN `Shipment.custom_zmt_appt`（预约送仓日）会被 ZMT 同步在源快照缺失时覆盖成 null；
  已提 issue `keyapi/delivery_plan#5`，读 ETA 时以最新非空快照为准。

### 10. Notion 台账只登记「断货 → 到货 → 发货」，正常迟发不登记

2026-11-19 用户明确：Notion「PB 无货未发」只记录**之前断货、到货后发货**的链路。
正常订单到货后美中暂时迟发/未揽收，**不登记这个台账**（例如 138333288 / 138333550 这类正常单，
只需在钉钉与美中负责人跟踪）。

操作上：

- 新建行前先按 PO 查重；已有行只追加备注，不重复新建（2026-11-19 曾误建 4 行重复）。
- 到货批次发完后要**批量回扫状态**：2026-11-16 的 21 单里，20 单应改为 `已发货` / `已打单`，
  138280979 保持 `已到货待发`（仅建标、UPS 未揽收）；137974181 3 件中 2 件已发、1 件待查。
- 产品命名按用户口径：`CEN803NLinen-Black-153` 是**三角靠枕**（三角黑色153）；
  `TT0031010K0062878/80` 是**床楔形枕**（楔形白色153/194），不要混。

### 11. 对外邮件：先审后发、只写对方关心的事实（2026-12-01 事故）

**所有对外邮件（Diane / 客户 / 供应商）在真正发出前，必须把收件人、抄送、主题、正文全文、附件清单
交给用户逐字审阅，只有用户明确说「可以 / 放行 / 发」之后才能发。测试件不算审批。**

正文只写对方关心的：PB 买家 SKU、Vendor SKU、restock date、受影响 PO、是否已建 ASN / 发货状态。

**绝不写**：生产是否开工、WO/PP、原材料/面料库存、资金/采购延迟、内部库存数字、供应商、成本、佣金、中间人。
2026-12-01 一次更正邮件擅自写入内部生产/采购状态，被用户定性为泄露商业机密；已发无法撤回，
泄露范围先报用户，由用户决定是否补救，**不得自行补发**。

## Why This Matters

- **invoice 提交到钉钉后无法撤销**。月底固化之后再发现无货、或顾客取消，就会挂着一笔收不回的账。
  所以「打单后才发现无货」必须**当天**清 invoice —— 这是这条流程存在的唯一理由。
- **删错 invoice 明细**（只删 H 不删 D）会让整批发票总额对不上，且要到对账时才暴露。
- **拿 EN 的 Bin 当库存**会系统性高估在手量 → 该补的货不补 → 继续断货（本次实测差 351 件）。
- **拿 SO 未交量当在途**会重复订货；反过来以为没在途又会漏补。
- **不查 EN 上游与钉钉头程就拍 restock date**：会把「其实已在生产/已在海上」的货报成「还要等 3 个月」，
  导致 PB 侧重新排期、内部重复下单，或者反过来漏掉真正能赶上客户最晚发货日的在途批次。
- **邮件新开一封**（而不是回复上一封）会打断 Diane 侧的线索，历史邮件明确是串成链的。

## When to Apply

- 美中仓回话某 PO 无货，而这批已经出件 / 已建 ASN / invoice 已生成时 → 四步全走。
- 月底要对 invoice 做「去除无货」处理时 → 只看 §1、§2。
- 任何「我们还有多少货 / 有多少在路上」的判断 → 先读 §4、§5，别信 EN Bin 与 SO 未交量。
- 要给 Diane 发断货通知时 → §3 的主题句式与回复链。

## Examples

**2026-10-16 实测（PO 138093033 / 138099748）**

- 两单都在 `20261015` 批里**已打单**（ASN 12618 / 12617，Ship Date 10/16）、**已有 invoice**
  （`INV…12348` $37.99、`INV…12365` $32.50，挂在 `invoice x22 …csv`，批总额 1596.54）。
- 清 invoice → 摘掉两单的 H+D（22 → 20 单），新总额 **1526.05**，
  文件落成 `1526.05 已去除无货2单138093033 138099748 之前是1596.54.txt`，
  原件搬进 `NotUsed/`；回读校验 40 条记录、H/D 各 20、总额对得上。
- 登记 Notion：`SKU` 列新增 `白色194` / `黄色60` 两个选项，两行分别写入
  `打单=已打单`、`invoice=已去除`、`通途建单=✓`、备注含 ASN / 追踪号 / 原始发票号。

## Related

- [pb_orders/docs/reference/stockout-closed-loop.md](../../../pb_orders/docs/reference/stockout-closed-loop.md) —— 可执行版四步（本文是学习记录）
- [pb_orders/docs/reference/notion-stockout.md](../../../pb_orders/docs/reference/notion-stockout.md) —— Notion 台账列契约与半自动推送
- [.agents/skills/pb-orders/SKILL.md](../../../.agents/skills/pb-orders/SKILL.md) —— 触发词与可复跑清单
- [pb-out-of-stock-notification-and-zero-stock-orders.md](pb-out-of-stock-notification-and-zero-stock-orders.md) —— 断货判据 / PO↔EN 映射 / UPS 复核
- [pb-reconciliation-monthly-update.md](pb-reconciliation-monthly-update.md) —— PB 月度对账（同一数据目录）

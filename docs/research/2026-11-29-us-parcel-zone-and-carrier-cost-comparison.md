---
okf: v0.1
type: Reference
title: 美国分区算法（UPS/FedEx）与多家尾程承运商账单对比方法
description: UPS/FedEx Ground 分区如何由「始发邮编→目的地邮编前3位」确定、两家分区不通用，以及用多家美国尾程供应商账单做公平对比的口径（计费重、分区桶、附加费）
date: 2026-11-29
tags: [shipping, ups, fedex, zone, last-mile, carrier-comparison, 美国分区]
module: tongtool_order_cost
---

# 美国分区算法（UPS/FedEx）与多家尾程承运商账单对比

## Context

财务 ZJ 要评估多家美国尾程供应商的价格，手上有过去几个月各家的账单（含通途包裹号、金额、重量尺寸、邮编）。需要：
1. 确认我们 GS 里用的「美国分区」到底是不是可靠的 UPS 分区逻辑（这套是多年前从网上找的，不确定对错、FedEx 是否一样）。
2. 给出「同重量 + 分区差不多」才可比的正确对比口径。
3. 把「自发货写回」里的 `美国分区` 逻辑补上（已移植到 build）。

## UPS Ground 分区算法（核心）

- **没有一张全国统一分区表**。UPS 公布的是「按**始发 ZIP** 切分的 zone chart」：先由**始发 ZIP**选中对应的图表，再用**目的地 ZIP 前 3 位**在图表里定位行，最后按**服务**（Ground / 3 Day / 2nd Day / Next Day…）选列，交点即 zone。
- 分区是 **ZIP 对（origin→destination）** 决定，**不是固定里程**；同一个目的地，从不同始发仓发货，zone 可能不同。
- 美国本土 Ground 一般 **Zone 2（最近）～ Zone 8（最远）**；AK/HI 另有独立分区/费率表。
- 因此我们 GS `美国UPS邮编分区` 里的 `002..008` 只对**某个特定始发仓**成立；换始发仓（不同海外仓/不同承运商揽收地）这套 zone 就不再准确。

## FedEx 是否一样？

- **概念相同**（都是 origin ZIP → destination ZIP 决定 zone，通常 2–8 区），但 **UPS 和 FedEx 各自有专有的 ZIP→ZIP 分区表，切分点不保证一致**；同一 origin-destination 对，在 FedEx 与 UPS 下**可能落在不同的 zone 号**。
- Ground 与空运也可能用不同分区表（服务敏感）。
- 结论：**不能拿 UPS 分区表当 FedEx 分区用**。要精确对比，必须用各承运商自己的 zone chart（同一始发 ZIP、同一服务）。

## 为特定起运地获取 zone 表（UPS / FedEx 现成工具）

B 方案（每个起运地各自 zone）**可行，且两家都提供按起运 ZIP 生成/下载 zone 表**：

- **UPS**：在 UPS 费率页（Daily Rates / Retail Rates 等）的 **“Download Zone Charts”** 里输入**起运 ZIP** → 下载该起运地的图表，**通常是 Excel**，内含 Ground / 3 Day / 2nd Day / Next Day 各服务对应目的地 ZIP 前 3 位的 zone。UPS 每年约 6/2 更新 zone 表。
- **FedEx**：`fedex.com/en-us/quick-help/standardratesheets.html` → Domestic → 输入起运 ZIP → “Get a U.S. Domestic zone chart” → 可按目的地 ZIP 查 **Express Zone / Ground Zone**，并可导出 **PDF 或 XLS** 的 zone locator（origin 定制）。
- 两家都给的是**按起运 ZIP 定制**的表（如 FedEx 会对 11400–11599 这类 origin 段单独出版），所以 **USNJ 与 USTX 必须各下一份**，不能共用。
- **更省事**：承运商**账单/EDI 里通常直接带 zone**（Ground/Express zone 字段）。若 ZJ 的账单有这一列，直接用它做对比最权威，无需再算。

实现建议：
1. 取 **USNJ 仓、USTX 仓各自的起运 3 位邮编**（从仓库地址/3PL 合同拿）。
2. 用上面工具各下一份 zone 表（xlsx/xls），解析成 `us_zip_zone_<origin>.csv`（邮编前3位→Ground zone）。
3. 写回表加 `起运地` 列；`美国分区` 按订单 `发货仓分类` 选对应 origin 的表去查。
4. UPS 与 FedEx 各一套（两家 zone 不通用）；对比某家就用该家的 zone。



- 现有取值 002–008 是（当年按某始发仓建的）**UPS Ground 分区**，做「距离桶」用是合理的；但它**不是跨承运商的通用 zone**。
- **实测判定：这是「美东 USNJ（新泽西）起运」的 UPS 分区表**——区 002 集中在邮编首位 0/1（NJ/NY/新英格兰，070–089 即新泽西），区 008 集中在 9/8（西部 CA/OR/WA），呈典型「东海岸起运、西海岸最远」。
- 因此：**对美东 USNJ 发货的订单合理**；**对美中 USTX 发货不适用**（zone 是按起运地算的，TX 起运时东北其实很远，不能沿用 NJ 的 002）。两个发货地要各自一套分区，或退回「目的地大区桶」。
- 用途建议：作为**分组口径（distance bucket）**，而不是「某承运商实际 zone」。若对比的几家都从**同一美国仓揽收**，用同一张 UPS zone 当统一桶是公平的；若始发地不同，应换用「目的地 zip3 区域」或各家自己的 zone 做桶。

## 多家尾程账单对比方法（给 ZJ）

原则：**同始发 + 同计费重口径 + 同分区桶 + 含全部附加费的实付单价**才可比。

1. **关联**：用 `通途包裹号` 把各家账单 join 到订单/包裹（拿到同一包裹的实际重量、尺寸、目的地邮编；确认是同一票）。
2. **统一计费重（Billable Weight）**：承运商按 `max(实重, 体积重)` 计费；体积重 = `(L×W×H) ÷ 该承运商的体积除数`，且**各自的除数/进位/最低计费重不同**。不能用一个通用公式套所有家；分别按各家规则算，或用账单里的「计费重」列。
3. **分区桶**：用**同一始发**下的一套 zone（如我们的 UPS zone 002–008）作为距离桶；不要跨承运商混用绝对 zone 号。按 zip3 区域分桶亦可。
4. **分层聚合**：按 `(分区桶 × 计费重档)` 分组，算 **每票实付单价** 和 **单价/磅**；对比同格子里各家均值/分位数。
5. **必须是「全含」金额**：账单金额应含基础运费 + 燃油附加 + 住宅附加 + 偏远/DAS + 额外处理/超尺寸 + 最低收费等；只比基础价会失真（业内实测只比基础价平均会高估/误判约 6%）。
6. **控制变量**：住宅 vs 商业、是否含签名/保险、服务等级与承诺时效、旺季附加费、有效日期都要对齐；费率与附加费会变，**记录报价/账单日期**。
7. **代表性抽样**：按体积/重量/区域（城市/偏远）抽代表样本（如 10 票法），再乘月度票量估算总成本；季度或合同变更后重跑。
8. **看承诺时效**：更便宜要仍满足承诺的时效，否则不可比。

### 建议的对比表字段
`包裹号 | 承运商 | 服务 | 始发zip | 目的zip3 | 分区桶(UPS zone) | 实重 | 尺寸 | 计费重(各家规则) | 基础运费 | 燃油 | 住宅/DAS | 其他附加 | 实付总额 | 总额/票 | 总额/磅 | 账单日期`

## Why This Matters

- 用错 zone 表（把 UPS zone 当 FedEx zone、或不同始发仓混用）会让「分区差不多」这个前提不成立，价格对比结论会错。
- 不比计费重、不漏附加费，会系统性高估/低估某家。
- 我们的 `美国分区` 列本质是**同一始发仓的 UPS zone**，适合做统一分桶；要精确到某承运商报价，仍需其自己的 zone chart。

## When to Apply

- ZJ 做多家尾程报价对比、月度承运商结算复核。
- 判断某票「zone 是否接近」来决定能否放同一格比较。
- 我们新增/更换美国海外仓（始发地变化）时，需重建对应 zone 表。

## Sources

- UPS zone 由始发 ZIP 图表 + 目的地前缀决定：[UPS Shipping Zones: How UPS Ground Zones Work (Atomix)](https://www.atomixlogistics.com/blog/ups-ground-maps-calculator-find-your-ups-shipping-zones-and-rates)
- UPS 分区如何设定：[UPS Zone Chart: How Zones Are Set (SMKlog)](https://smklog.com/lp/ups-zone-chart)
- UPS 分区计算与降本：[UPS Shipping Zones Explained (Sifted)](https://sifted.com/resources/ups-shipping-zones-explained-how-to-calculate-reduce-costs/)
- FedEx 分区（与 UPS 不通用）：[Understanding FedEx Shipping Zones (Sifted)](https://sifted.com/resources/understanding-fedex-shipping-zones/)
- FedEx/UPS 分区如何影响成本（专有图表，不互通）：[Parcel Zones: How They Affect FedEx and UPS Costs (nVision)](https://corporate.nvisionglobal.com/demystifying-parcel-zones/)
- USPS 分区图（1–9 区，另一套）：[USPS Shipping Zone Map (Rollo)](https://www.rollo.com/tools/zone-map/)
- 承运商费率对比方法（全含成本、计费重、附加费、抽样）：[Shipping Rate Comparison (EasyPost)](https://www.easypost.com/blog/shipping-rate-comparison/)
- 计费重/分区/附加费计算与对比：[How to Calculate Shipping Rates (17TRACK)](https://www.17track.net/en/blog/how-to-calculate-shipping-rates-billable-weight-zones-surcharges-and-examples)
- 多家承运商公平对比：[How to Compare Shipping Rates across Multiple Carriers (17TRACK)](https://www.17track.net/en/blog/how-to-compare-shipping-rates-across-multiple-carriers)
- 按起运 ZIP 下载 UPS zone 表（Download Zone Charts）：[UPS Retail Rates and Zone Charts](https://es-us-apps.ups.com/us/en/support/shipping-support/shipping-costs-rates/retail-rates)；操作说明 [How to Determine UPS Domestic Shipping Zones (PostageMaker)](https://postagemaker.com/en/publications/490-how-to-determine-ups-domestic-shipping-zones)
- 按起运 ZIP 下载 FedEx zone 表（Standard Rate Sheets）：[FedEx Standard Rate Sheets](https://www.fedex.com/en-us/quick-help/standardratesheets.html)；[FedEx Zone Chart (ShipRush)](https://docs.shiprush.com/en/shipping-carriers/fedex-reference/fedex-zone-chart~7395985068235255687)

## Related

- `tongtool_order_cost/scripts/fetch_us_zip_zone.py` —— 从 GS `美国UPS邮编分区` 导出邮编前3位→分区
- `tongtool_order_cost/docs/research/2026-11-09-colab-local-parity-audit.md` —— Colab 4.1.1 移植状态

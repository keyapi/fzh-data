---
okf: v0.1
type: Research
title: 通途 Cost Review 三成本（绍兴发货/头程/加工）口径调查与可取数方案
description: 对比 EN tongtool_integration「单据」与「列表上传」两条成本链的口径差异，给出按通途SKU+仓库批量取「绍兴发货成本/头程/国外加工成本」的最小改动方案（含 -Cover/-Foam/-PPCOTTON 与 -N 拆单分摊），并用真实样例只读验证
tags: [tongtool, cost-review, bom-cost-list, split-package-factor, suffix, en, research]
timestamp: 2026-11-30
module: tongtool_order_cost
---

# 通途 Cost Review 三成本调查与取数方案（第一阶段）

> **只读调查报告。** 未改任何生产计费逻辑；样例均在生产库只读（`frappe` 连接 + 事务末尾 `rollback`，未保存）。
> 观测日：2026-11-30。EN 生产 `阿里云-FZH-ERPNext-frappe`，app `keyapi/tongtool_integration`（HEAD `0c4adf9`）。
> 规则口径以 `docs/reference/tongtool-order-canon/`（分支 `origin/docs/tongtool-canon-standalone`；尚未并入 main）为准，本文与其对齐。

## 0. 结论速览

1. **单据 ≠ 列表，而且单据目前基本不产出成本。** 两条链共用 BOM 数据装载（`_load_bom_cost_data`）、同一套列映射与同一套后缀/绍兴总成本兜底；但**单据**走 `_update_order_item_cost_from_bom`，**列表**走另一份实现 `_calculate_single_item_cost`。实测：31 张真实 `Tongtool Cost Review` 单据的明细 `sx_shipping_cost` 全为 0；原因是单据链要求「拆包系数已证 + 明细仓库来源 = line_explicit」，而 Cost Review 明细表既无 `goods_detail_id` 也无 `warehouse_source` 字段，永远拿不到证据 → 整单跳过。**（2026-11-30 追加：这是 2026-11-06~11-10 把拆单系数/多候选门控合入「共享成本函数」后引入的回归；真实单据 `TCR-2026-11-30-0001` 已复现，详见 §11。**（2026-12-01 已修复并上线：EN PR#33 `9f2cc73`，单据改用列表同一计算；生产落库验证见 §11.6。）**
2. **当系数能确证时，两条链公式逐字节一致。** 对系数 `matched_exact` 的明细（如 `-1` 系数 0.333、`-2-1` 系数 0.2），单据与列表三成本完全相同。差异集中在**门控**（未证系数：单据跳过→0，列表按 1.0 计算）和两处细节（`-FOAM` 头程负数：列表 `max(0,·)` 截断、单据保留负值；单据 `-FOAM 成品` 的字段判空用了半成品列）。
3. **三成本数据源** = `Tongtool Settings.bom_cost_file_name` 指向的 **「产品 BOM 成本列表 V2」报告 gzip-JSON 快照**（`bom_cost_list_v2.py` 产出），按行 `item_fg == EN Item` 命中；**每个仓库抽哪一列**由 `Tongtu Shipping Warehouse` 的 8 个列名字段配置决定（美东/美中/波兰/FBA/海外仓各有不同列）。
4. **按 SKU+仓库 取三成本，最小改动路径 = 复用现有列表接口** `process_order_excel_for_costs`（白名单、base64 进出、不落库）。只需喂一个两列表（`通途SKU`、`仓库`），拿回带「绍兴发货成本 / 头程费用 / 加工成本」的 Excel。零改代码、零部署。
5. **不要用本地 `split_cost_for_row` / `_compute_ship_cost` 来做这一层。** 它们按 BOM 导出表直接拆三成本，**不含** `-Cover/-Foam/-PPCOTTON` 后缀矩阵、不含 `Item Customer Detail` 的 1/N 拆单系数、不含 `sx_cost_all` 旧报表兜底；只适合备货单/采购成本这两个独立口径，或用于对「无后缀」三成本的交叉校验。

---

## 1. 问题一：单据 vs 列表上传，两条成本链是否一致

### 1.1 共享部分（一致）

| 环节 | 两条链共用 | 代码 |
|---|---|---|
| BOM 成本装载 | 是 | `order_sync._load_bom_cost_data()` |
| 仓库→列名映射 | 是 | `order_sync._get_warehouse_cost_config()` |
| 绍兴总成本兜底 | 是 | `sx_cost_fallback.resolve_sx_cost_all / is_sx_total_path / scale_sx_value` |
| 拆单系数解析器 | 是（入口不同） | `split_package_factor.resolve_split_package_factor` |
| SKU→ERP Item | 是（`_find_erp_item_by_tongtool_sku`） | `OrderSyncService` |
| 数据源文件 | 是 | `Tongtool Settings.bom_cost_file_name` |

### 1.2 分歧部分（真差异）

| # | 维度 | 单据（`update_costs` → `_update_order_item_cost_from_bom`，order_sync.py） | 列表（`process_order_excel_for_costs` → `_calculate_single_item_cost`，cost_review.py） |
|---|---|---|---|
| A | **未证系数处理** | `is_factor_currently_eligible()` 不通过 → **跳过该行，成本留空/0** | 无论状态，**按 `factor=1.0` 照算** |
| B | **明细仓库来源** | 要求 `resolve_warehouse_evidence` 能确证为 `line_explicit`；否则 `warehouse_unconfirmed` → 跳过 | 直接用 Excel「仓库」列，**不要求来源证据** |
| C | **`-FOAM` 头程负数** | `flt((cp−pk)*qty*factor)` 原样写入，**可为负** | `max(0, cp−pk)` / `max(0, bcp−pk)`，**截断到 0** |
| D | **`-FOAM 成品` 字段判空** | `if cost_sxbzbcp_field:` 再读 `cost_sxbzcp`（判空用错列，属隐患） | `if cost_sxbzcp_field:`（正确） |
| E | **item 匹配门控** | `is_item_match_eligible(..., allow_legacy_without_field=True)` + 技术键去重 | 无 item_match 门控，只按 `_find_erp_item` 反查 |
| F | **系数来源上下文** | `apply_factors_to_document` 走订单族/包裹证据 | `_resolve_split_factor_for_item(order=None,...)` 仅用主数据（Item Customer Detail） |
| G | **`sx_cost_all=0` 时** | 非 `<绍兴总成本>` 路径写原值 0 | 写原值 0 并标 `sx_cost_all_status=not_applicable`（仅审计列不同，成本值同） |

> A/B 是**实质差异**（直接决定是否出数）；C/D 是公式级瑕疵；E/F/G 为门控与审计差异。单位成本公式主体（皮壳/绍兴二次/目的地加工/三档头程）**完全一致**。

### 1.3 实测证据

- 真实单据：`Tongtool Cost Review` 共 **31** 张；近 5 张明细里 `sx_shipping_cost` 非 0 的行数 = **0**。
- `tabTongtool Cost Review Item` 列：**无 `warehouse_source`、无 `goods_detail_id`**（`SHOW COLUMNS` 实测）。⇒ 单据链的仓库证据/行身份在主表 schema 上就不存在。
- 强制给明细补 `warehouse_source="line_explicit"` 后：系数可解析的行（`-1`、`-2-1`）单据与列表**逐位相同**（见 §7）；系数 `invalid_factor/manual_review` 的行单据仍 `factor_unconfirmed` 跳过，列表照算。

**结论：** 单据链在当前代码下**不是可用的取数入口**；列表链 `_calculate_single_item_cost` 才是能稳定出三成本的口径实现。两者「意图一致」但「单据落地被拆单系数门控阻断」。

---

## 2. 问题二：单据 API 现状

### 2.1 `tongtool_cost_review.py` 的白名单方法（`@frappe.whitelist`）

| 行(观测) | 方法 | 类型 | 作用 | 是否可用于取数 |
|---|---|---|---|---|
| 430 | `rematch_skus(self)` | 实例 | 遍历 `self.items`，用通途SKU反查 `erp_item_code`，`save()` | 需已有单据 |
| 456 | `update_costs(self)` | 实例 | `_load_bom_cost_data` + `_update_order_item_cost_from_bom(self)` + `save()` | **当前基本无产出（§1）** |
| 477 | `upload_tongtool_excel(self, file_name/file_content)` | 实例 | 解析 Excel 的 SKU/名称/仓库三列 → 追加子表 → save → `rematch_skus` → `update_costs` | 需已有单据 |
| 614 | `process_cover_excel(file_name, file_content)` | 模块级 | 皮壳专用 Excel 处理 | 否（皮壳清单） |
| **1501** | **`process_order_excel_for_costs(file_name, file_content)`** | **模块级** | **列表上传：算成本+尾程+毛利，返回 base64 Excel，不落库** | **✅ 推荐取数入口** |
| 2330 | `process_fba_order_excel(file_content, file_name)` | 模块级 | FBA 订单 Excel 成本 | 可选（FBA 口径） |
| 2951 | `process_raw_fba_order_excel(file_content)` | 模块级 | 原始 FBA Excel | 可选 |
| 2987 | `process_merge_excel(fba_file, non_fba_file)` | 模块级 | 合并 FBA/非FBA | 否 |

### 2.2 是否存在「创建/计算 Cost Review 单据」的 API

- **没有。** 全仓 grep `new_doc("Tongtool Cost Review")` / `*.insert` / `def *create*cost_review` 均为 0 命中。
- 现有 3 个单据类方法（`rematch_skus/update_costs/upload_tongtool_excel`）都是**实例方法**，必须对一张已存在的 `Tongtool Cost Review` 调用（`frm.call(...)` / `frappe.client.run_doc_method`）。
- 若要程序化建单：`Tongtool Cost Review` 父表只 `date`(必填)+`remarks`+`items`；子表必填实际只有 `tongtool_sku`/`warehouse_name`。可以用 `POST /api/resource/Tongtool Cost Review` 建单，再对 docname 调 `update_costs`。

### 2.3 若要补「单据」能力，缺什么

| 缺口 | 说明 |
|---|---|
| 子表 schema | `Tongtool Cost Review Item` 缺 `warehouse_source`、`goods_detail_id`、`match_status_code`、`split_package_factor_status/reason/source`、`cost_status` 等审计字段 → 拆单系数消费门控无法通过 |
| 仓库证据 | 单据不携带 `raw_data(orderDetails.warehouseName)`、无包裹查询 → `resolve_warehouse_evidence` 永远 `warehouse_unconfirmed` |
| 创建+计算的组合 API | 无单一入口「给定 [{SKU,仓库}] → 建单 → 算 → 返回」。列表接口恰好就是这个能力的「不落库」版本 |

**判断：** 不必补单据 API。列表接口已经是「创建+计算」的无副作用等价物；把它封装成批量取数即可（§6）。

---

## 3. 问题三：三成本数据源与公式

### 3.1 数据源

- **文件**：`Tongtool Settings.bom_cost_file_name`（默认 `bom_cost_list_*.json.gz`）。查找顺序：`files/` → `public/files/` → `File` doctype。
- **内容**：`{"columns":[{label,fieldname}...], "result":[{item_fg, <fieldname>: value, ...}...]}`，是 **「产品 BOM 成本列表 V2」**（`work_order_task/.../report/bom_cost_list_v2/bom_cost_list_v2.py`）的导出快照。
- **命中键**：`row["item_fg"] == erp_item_code`（EN `Item` 编号）。
- **可选兜底**：`enable_bom_cost_backfill == "启用重量模板成本兜底"` 时按「重量模板编号」分组用组内最大值回填 0 值（`_fill_missing_bom_cost_data`）。
- **缓存**：进程内按 `(路径, mtime, 兜底开关)` 缓存，仅留最新一份。

### 3.2 每个仓库抽哪一列（`Tongtu Shipping Warehouse` 配置）

列名映射字段（8 个）+ `warehouse_classification`。实测生产配置：

| 仓库示例 | class | 皮壳成本 | 绍兴半成品 | 绍兴成品 | 绍兴总成本 | 加工成本 | 头程皮壳 | 头程半成品 | 头程成品 |
|---|---|---|---|---|---|---|---|---|---|
| 美东-CENTRADE | USNJ美东分公司 | 皮壳成本 | 绍兴包装半成品成本 | 绍兴包装成品成本 | 绍兴总成本 | `美东加工成本<br>USNJ` | `头程皮壳运费<br>美东USNJ` | `头程半成品运费<br>美东USNJ` | `头程成品运费<br>美东USNJ` |
| 美中-FZH-DANEEY | USTX美中分公司 | 同上 | 同上 | 同上 | 同上 | `美中加工成本<br>USTX` | `头程皮壳运费<br>美中USTX` | `头程半成品运费<br>美中USTX` | `头程成品运费<br>美中USTX` |
| 波兰公司 | PL波兰分公司 | 同上 | 同上 | 同上 | 同上 | `波兰加工成本<br>PL` | `头程皮壳运费<br>波兰PL` | `头程半成品运费<br>波兰PL` | `头程成品运费<br>波兰PL` |
| 美国FBA仓 | 美国FBA | 同上 | 同上 | 同上 | 同上 | **None（无加工）** | None | None | `头程成品运费<br>USFBA` |
| 大件云仓 | 美国海外仓 | 同上 | 同上 | 同上 | 同上 | `美中加工成本<br>USTX` | `头程皮壳运费<br>美中USTX` | `头程半成品运费<br>美中USTX` | `头程成品运费<br>USFBA` |

> 与 canon 04 §4 完全一致：海外仓「加工 + 皮壳/半成品头程借 USTX，成品头程借 USFBA」；FBA 无加工列。判 FBA 的唯一依据 = `warehouse_classification` 含 `FBA`（`is_fba_warehouse`），与 canon UNIV-003 / FBA-001 一致。

### 3.3 物料级基础成本（所有仓库一致）

`皮壳成本`(cost_fg) / `绍兴包装半成品成本`(cost_sxbzbcp) / `绍兴包装成品成本`(cost_sxbzcp) / `绍兴总成本`(sx_cost_all) —— 这四列与仓库无关。

### 3.4 目标三输出与公式（单位成本 × 数量）

输出字段（明细/Excel 列）：
- **绍兴发货成本** = `sx_shipping_cost`
- **头程费用** = `first_freight`
- **国外加工成本** = `valuation_rate`（目的地二次加工）

**绍兴总成本兜底**（`sx_cost_fallback`）：
```
resolve_sx_cost_all(reported, cost_fg, cost_sxbzcp):
  reported>0            -> reported
  reported==0 & bzcp>0  -> cost_fg + bzcp        # 旧报表 0 值恢复
  reported==0 & 两者都0   -> 0 (true_zero)
  reported==0 & bzcp==0 & fg>0 -> 0 (no_packaging_cost)   # 自采购/特殊路径保持 0
  缺失/非法             -> None (unknown，不伪装 0)
is_sx_total_path = 是否「本来消费绍兴总成本」：FBA=True；成品/默认=True，但成品且 -COVER/-FOAM=False
```

**按发货方式 × 后缀**（非 FBA；与 canon 03 矩阵逐条对齐）：

| 发货方式 | 后缀 | 绍兴发货成本 `sx` | 头程 `first_freight` | 加工 `valuation` |
|---|---|---|---|---|
| 皮壳 | 无 | `cost_fg` | `pk_first_freight` | `processing(仓库)` |
| 皮壳 | `-COVER` | `cost_fg` | `pk_first_freight` | **0** |
| 皮壳 | `-PPCOTTON` | **0** | **0** | `processing(仓库)`（保留） |
| 半成品 | 无 | `cost_fg + cost_sxbzbcp` | `bcp_first_freight` | `processing` |
| 半成品 | `-COVER` | `cost_fg` | `pk_first_freight` | **0** |
| 半成品 | `-FOAM` | `cost_sxbzbcp` | `bcp_first_freight − pk_first_freight` | `processing`（保留） |
| 成品 | 无 | `sx_cost_all`（兜底） | `cp_first_freight` | `processing` |
| 成品 | `-COVER` | `cost_fg` | `pk_first_freight` | **0** |
| 成品 | `-FOAM` | `cost_sxbzcp` | `cp_first_freight − pk_first_freight` | `processing`（保留） |
| 默认/未知 | 任意 | `sx_cost_all`（兜底） | `cp_first_freight` | `processing` |
| **FBA** | 任意（绕过后缀） | `sx_cost_all`（兜底） | `cp_first_freight`（USFBA/DEFBA/…） | `None`（无加工） |

> 单位成本在 `_calculate_single_item_cost` 内一律 `× quantity × split_factor`，`flt(...,4)`；落到文档字段时 `precision:3`（仅显示层）。列表 Excel 输出为 4 位浮点。
> **币种：全部 CNY**（BOM 成本为人民币）。汇率（`_get_exchange_rate_and_record` / `_get_exchange_rate_for_excel_row`）只作用于**售价/销售额**，与三成本无关。

---

## 4. 问题四：尾缀与拆单分摊

### 4.1 两种「尾缀」要分开

| 形态 | 例 | 识别函数 | 作用 |
|---|---|---|---|
| **组件后缀** | `-Cover`、`-Foam`、`-PPCotton`（大小写不敏感子串） | 成本函数内 `'-COVER' in sku.upper()` 等 | **切换计价分支**（§3.4 矩阵），不涉及系数 |
| **拆单数字后缀** | `-1`、`-2`、`-2-1`（末尾 `-<数字>`） | `split_sku_suffix` = 正则 `^(?P<base>.+)-(?P<n>\d+)$`（贪婪） | **查 1/N 拆单系数**（`Item Customer Detail`），不切分支 |
| **组件+数量** | `-COVER1…-COVER5`、`-FOAM1…-FOAM5` | 同时命中组件子串与数字后缀 | 分支按组件；数字只影响**历史预估尾程有效重量**，不改成本（canon PRICE-010/§3.5） |

> `-1-1` 会被解析为 `base="...(去掉最后一个 -1)"`, `n=1`（贪婪匹配最后一段）。这类多为平台变体号，若作为通途SKU出现，会按「拆单 1 号」去查系数——需业务侧确认是否预期（本文只记录，不改口径）。

### 4.2 拆单系数（1/N）——`split_package_factor.py`

- **语义**：`factor` 是 `0 < factor ≤ 1` 的**成本分摊比例（1/N）**，乘在全部成本字段上（`COST_FACTOR_FIELDS`：cost_fg/sxbzbcp/sxbzcp/sx_cost_all/valuation_rate/sx_shipping_cost/first_freight/pk/bcp/cp_first_freight）。
- **来源**：`tabItem Customer Detail`，按 `(parent=Item, ref_code=通途SKU)` 命中，字段 `customer_group` + `custom_split_package_cost_factor`（canon C12：系数字段在 `Item Customer Detail`）。
- **客户组**：`WAREHOUSE_CUSTOMER_GROUP_MAP`：`USNJ美东分公司 / USTX美中分公司 → 美国公司`；`PL波兰分公司 → 波兰公司`。
- **选择**：先精确 `customer_group` 匹配；否则唯一「空 customer_group」全局行；多条歧义→不应用；只在**其它客户组**有行→`manual_review`（禁止跨组借用）；无行→非拆单裸 SKU `default_one_non_split(1.0)`，有拆单证据则 `mapping_missing` 阻断。
- **合法性**：`parse_factor` 要求 `0<factor≤1`；**存 0.0 = 非法**（被当无效映射）。

> ⚠️ **实测坑**：多数组件 SKU（`-Cover/-Foam`、以及部分裸 SKU）在 `Item Customer Detail` 里 `custom_split_package_cost_factor = 0.0`。因此解析状态是 `invalid_factor`，系数回退 1.0。
> 对**组件**（`-Cover/-Foam`）而言，1.0 是**正确**的（它们不需要 1/N）；但**单据链**把 `invalid_factor` 当「未证」直接跳过 → 这就是单据出不了数的主因之一。真正需要 1/N 的拆单件（如 `-1` 0.333、`-2-1` 0.2）系数已正确配置并被两链应用。

### 4.3 item 匹配门控——`item_match_resolver.py`

- `is_item_match_eligible(item, allow_legacy_without_field=True)`：
  - 有 `match_status_code` → 按状态判（需 `matched_*`）。
  - 无该字段且 `doctype == "Tongtool Order Item"` → `legacy_unverified` **阻断**。
  - 无该字段但调用方允许 legacy（如 `Tongtool Cost Review Item`）→ `legacy_compatible` 放行。
- 即：订单链对「未验真」的历史行 fail-closed；Cost Review 明细走 legacy 放行（但被 §4.2 的系数门控又挡住）。

### 4.4 与 canon 对齐

| canon 条款 | 实现落点 | 一致? |
|---|---|---|
| 03 §3.2 `-COVER`（三档同：皮壳成本、头程皮壳、加工0） | 三档分支均 `sx=cost_fg, head=pk, val=0` | ✅ |
| 03 §3.3 `-FOAM`（半/成品：皮壳0、绍兴二次=对应成本、头程差、加工保留） | 半/成品 FOAM 分支 | ✅（负数处理见差异 C） |
| 03 §3.4 `-PPCOTTON`（仅皮壳档：三项归零、加工保留） | 皮壳 PPCOTTON 分支 | ✅ |
| 03 §5 FBA 绕过后缀 | `is_fba_warehouse` 优先分支 | ✅ |
| 04 §5 绍兴二次（皮壳/半/成/FBA） | §3.4 矩阵 | ✅ |
| PRICE-008 负成本=数据错误不 clamp | 列表 `max(0,·)` 截断 ≠ canon；单据保留负值 | ⚠️ 列表与 canon 不一致（现状：两种都不应作为口径依据；实测负值 0 例） |
| PRICE-010 数字后缀 >5 不改计价 | 仅组件+数字后缀影响尾程重量 | ✅ |

---

## 5. 问题五：可复用资产与取舍

| 资产 | 口径 | 含后缀矩阵? | 含 1/N 系数? | 含 sx 兜底? | 适合 |
|---|---|---|---|---|---|
| EN `_calculate_single_item_cost`（列表） | **订单成本（canon 口径）** | ✅ | ✅ | ✅ | **本次取数首选** |
| EN `_update_order_item_cost_from_bom`（单据/订单同步） | 同上，但带强门控 | ✅ | ✅（但需要证据） | ✅ | 订单同步；**不适合独立 Cost Review** |
| EN `_load_bom_cost_data` / `_get_warehouse_cost_config` | 数据/映射层 | — | — | — | 所有路线共用 |
| 本地 `warehouse_restock.split_cost_for_row` | 备货三成本拆分 | ❌ | ❌ | ❌ | 备货单；**无后缀**三成本的交叉校验 |
| 本地 `item_cost_sx._compute_ship_cost` | 绍兴发货成本（皮壳/半/成） | ❌ | ❌ | ❌ | 采购成本导入；同上 |
| `cost_adjust/` | 赛狐已入库成本改写 | — | — | — | 第二阶段「写回赛狐」；与取数无关 |

**取舍建议：**
- 本阶段（订单成本口径，需后缀分摊）→ **复用 EN 列表核心 `_calculate_single_item_cost`**，不要用本地函数（会缺后缀/系数/兜底，需重写，且与 canon 漂移）。
- 本地 `split_cost_for_row` / `_compute_ship_cost` 只用于：① 备货单/采购成本这两个**本就独立**的口径；② 对「**无后缀**整件的三成本」做**第二来源交叉校验**（它们与 EN 的皮壳/半/成拆分公式一致：皮壳=pk、半=皮壳+bcp、成=sx_total）。
- 第二阶段「写回通途」暂不实现，占位见 §8；届时商品维度写 `sx_shipping_cost`（绍兴发货成本，与目的地无关），仓库维度写 `first_freight`+`valuation_rate`（随仓库变）——正好对应 EN 已有的数据结构。

---

## 6. 可执行方案（按改动量升序）

### 路线 A（零改代码，推荐立即用）：复用列表接口 `process_order_excel_for_costs`

**请求**
```
POST /api/method/tongtool_integration.tongtool_integration.doctype.tongtool_cost_review.tongtool_cost_review.process_order_excel_for_costs
Authorization: token <ERP_API_KEY>:<ERP_API_SECRET>
Content-Type: application/json

{"file_content": "data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,<...>"}
```
> 凭证在父仓库 `EN_API/.env`。模块点路径已实测可 import。

**输入 Excel**：至少两列 —— `通途SKU`（或 `SKU`）与 `仓库`（或 `仓库名称/发货仓库`）。可选：`发货数量`、`平台SKU`、`国家/地区`、`售价`、`收款币种`、`销售日期`、`渠道`、`渠道账号`（缺则相关尾程/毛利列留空，不影响三成本）。

**返回**
```json
{"success": true, "matched_count": N, "unmatched_count": M,
 "file_content": "data:...base64 xlsx", "file_name": "tongtool_order_costs_*.xlsx"}
```
输出 Excel 内含列：`ERP物料编码`、`绍兴发货方式`、`绍兴发货成本`、`头程费用`、`加工成本`、`皮壳成本`、`绍兴包装半成品成本`、`绍兴包装成品成本`、`绍兴总成本`、`拆包系数`、`拆包系数状态` 等 → 直接取前三列即三成本（单位成本，qty=1）。

**数据依赖**：`Tongtool Settings.bom_cost_file_name`（BOM 快照，需最新）、`Tongtu Shipping Warehouse`（仓库配置）、`Item Customer Detail`（拆单系数）、`Item`（SKU↔Item）。
**注意**：① 每行 = 一个 (SKU,仓库)，给的是**单位成本**；要总额再 × 数量。② 系数 `0.0/invalid` 的组件按 1.0 计（正确）；真拆单件按配置 1/N。③ 该接口不落库、可安全批量。

**客户端脚本**（直接可跑，凭证从 `EN_API/.env` 读）：
```python
# docs/research/2026-11-30-tongtool-three-cost-client.py（需在父仓库目录运行以读到 EN_API/.env）
import base64, io, json, os, re, requests
import pandas as pd

ROOT = r"D:\Work\赛狐\Cursor"                      # 父仓库（worktree 里没有 EN_API/.env）
def _env(path):
    out = {}
    for line in open(path, encoding="utf-8-sig"):
        m = re.match(r"\s*([A-Z_]+)\s*=\s*(.*)", line)
        if m: out[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return out
env = _env(os.path.join(ROOT, "EN_API", ".env"))
BASE = "https://erpnext.vilavi.cn"
METHOD = ("tongtool_integration.tongtool_integration.doctype."
          "tongtool_cost_review.tongtool_cost_review.process_order_excel_for_costs")

def get_three_costs(rows):   # rows: [{"通途SKU":..., "仓库":...}, ...]
    buf = io.BytesIO()
    pd.DataFrame(rows).to_excel(buf, index=False)
    b64 = base64.b64encode(buf.getvalue()).decode()
    r = requests.post(f"{BASE}/api/method/{METHOD}",
        headers={"Authorization": f"token {env['ERP_API_KEY']}:{env['ERP_API_SECRET']}"},
        json={"file_content": "data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64," + b64},
        timeout=120)
    r.raise_for_status()
    js = r.json()
    assert js.get("success"), js
    raw = js["file_content"].split(",", 1)[1]
    out = pd.read_excel(io.BytesIO(base64.b64decode(raw)))
    cols = ["ERP物料编码","通途SKU","仓库","绍兴发货方式",
            "绍兴发货成本","头程费用","加工成本","拆包系数","拆包系数状态"]
    return out[[c for c in cols if c in out.columns]]

if __name__ == "__main__":
    print(get_three_costs([
        {"通途SKU":"TT0001607K0010628",       "仓库":"美东-CENTRADE"},
        {"通途SKU":"TT0001607K0010628-Cover", "仓库":"美东-CENTRADE"},
        {"通途SKU":"TT0031247K0064095-Foam",  "仓库":"美中-FZH-DANEEY"},
        {"通途SKU":"TT0031014K0062875-1",     "仓库":"美东-CENTRADE"},
    ]).to_string(index=False))
```

### 路线 B（内部验证/无 Excel 往返）：bench 只读脚本

直接调 `_load_bom_cost_data` + `_resolve_split_factor_for_item` + `_calculate_single_item_cost`（见 §9 复现脚本）。适合一次性批量核对、不进 HTTP。
- 签名：`_calculate_single_item_cost(erp_item_code, warehouse_name, shipping_method_field, result_data, label_to_fieldname, tongtool_sku=None, quantity=1, split_factor=1) -> dict|None`
- `_resolve_split_factor_for_item(order, erp_item_code, tongtool_sku, warehouse_name=None, cache=None, ...) -> SplitFactorResult`（`order` 传 `None` 即列表口径）
- `_load_bom_cost_data() -> (result_data:list[dict], label_to_fieldname:dict)`；`shipping_method_field = label_to_fieldname["绍兴发货方式"]`
- 数据依赖同路线 A。

### 路线 C（第二阶段前，持久 API；本次不部署）

若要把取数固化成前端/外部可直接调的接口，在 app 内加一个**薄**白名单函数（**不改现有计费逻辑**）：
```python
@frappe.whitelist()
def get_three_costs(items):  # items: json [{"tongtool_sku","warehouse","erp_item_code"?,"quantity"?}]
    # 复用 _load_bom_cost_data / _resolve_split_factor_for_item / _calculate_single_item_cost
    # 返回 [{sku, warehouse, sx_shipping_cost, first_freight, valuation_rate, factor, status, shipping_method, errors...}]
```
- 最小改动范围：新增函数 + 一个 JS 按钮/API 注册；**不动** `_calculate_single_item_cost` 与库表。
- 建议顺带做的**口径对齐**（另立 PR、需业务确认，不在本次）：统一 `-FOAM` 负头程的 clamp 策略（canon PRICE-008 倾向「阻断暴露」而非静默 `max(0)`）。

### 交付物落点建议

- 立即：用路线 A 的客户端脚本按 SKU×仓库批量取数 → 得到「商品维度绍兴发货成本」+「仓库维度头程/加工」两张表。
- 中期：路线 C 加薄接口（第二阶段的写回也复用它）。
- 不在本次：任何写回通途/赛狐的动作。

---

## 7. 真实样例（只读，生产库，2026-11-30）

`_calculate_single_item_cost`（列表口径），`quantity=1`。单位：CNY。

| 采样 SKU | Item | 后缀 | 发货方式 | 仓库 | 绍兴发货成本 | 头程 | 加工 |
|---|---|---|---|---|---|---|---|
| TT0001607K0010628 | KS0248-DM-45-IVORY | 无 | 皮壳 | 美东-CENTRADE | 23.9380 | 3.9360 | 96.5424 |
| 同上 | 同上 | 无 | 皮壳 | 美中-FZH-DANEEY | 23.9380 | 4.0800 | 53.0172 |
| TT0001607K0010628-Cover | KS0248-DM-45-IVORY | -Cover | 皮壳 | 美东-CENTRADE | 23.9380 | 3.9360 | **0** |
| 同上 | 同上 | -Cover | 皮壳 | 美中-FZH-DANEEY | 23.9380 | 4.0800 | **0** |
| TT0031247K0064095-Foam | KS0395-CTTM-218x115x55-CREAMYBEIGE | -Foam | 半成品 | 美东-CENTRADE | 461.0685 | 0.0000 | 374.8191 |
| 同上 | 同上 | -Foam | 半成品 | 美中-FZH-DANEEY | 461.0685 | 0.0000 | 300.9962 |
| TT0031014K0062875-1 | KS0110-KJB-100-BROWN | -1 (factor 0.333) | 皮壳 | 美东-CENTRADE | 61.4268 | 9.1475 | 155.3665 |
| 同上 | 同上 | -1 (factor 0.333) | 皮壳 | 美中-FZH-DANEEY | 61.4268 | 9.4822 | 98.1052 |
| TT0031014K0062875-1 | 同上 | -1 (factor 0.333) | 皮壳 | 波兰公司 | 184.4650 | 43.5500 | 396.7001（PL 无该组系数→1.0） |
| TT0031255K0064131-2-1 | KS0402-KYR-193x108x80-BLUE | -2-1 (factor 0.2) | 半成品 | 美东-CENTRADE | 258.1423 | 87.2480 | 97.6940 |
| 同上 | 同上 | -2-1 (factor 0.2) | 半成品 | 美中-FZH-DANEEY | 258.1423 | 90.4400 | 61.6560 |

**校验（手算 → 实测）**，以 `-1` 美东为例：BOM `KS0110-KJB-100-BROWN` 皮壳成本 184.465、头程皮壳(USNJ) 27.47、美东加工 466.56601；factor 0.333 →
`184.465×0.333=61.4268` ✓、`27.47×0.333=9.1475` ✓、`466.56601×0.333=155.3665` ✓。美中列替换为 `28.475 / 294.61013` → `9.4822 / 98.1052` ✓。
**仓库维度**：同 SKU 同绍兴发货成本，头程/加工随仓库（列）变化 —— 与 §3.2 配置一致。
**`-Foam` 头程=0**：该项 BOM 的 `头程半成品运费` 与 `头程皮壳运费` 均为 0，差额 0，分支正确（非缺值）。

**单据 vs 列表一致性验证**（强制明细 `warehouse_source=line_explicit`）：系数 `matched_exact` 的 `-1`、`-2-1` 两行，单据输出与上表**逐位相同**（61.4268/9.1475/155.3665；258.1423/87.2480/97.6940）；系数 `invalid_factor/manual_review` 的行单据 `factor_unconfirmed` 跳过→0。印证 §1.2 的 A/B/C 结论。

---

## 8. 局限、风险、第二阶段记录（不实现）

**局限**
- 本阶段只证明「能按 SKU+仓库取到三成本（含 -Cover/-Foam/-1/-2-1）」，**未**覆盖：套件 `TJ#`（EN 订单链无实现）、FBA 尾程/毛利、退货、合并组。
- 系数 `0.0/非法` 的语义依赖业务：本次视 1.0（组件正确）；若某些「真拆单件」被人为存成 0.0，列表会高估成本 → **上线前应抽样核对 `Item Customer Detail` 的 0.0 行是否为真非拆单**。
- `-FOAM` 负头程 clamp 分歧（canon 倾向阻断暴露）未改；实测当前 0 例。

**第二阶段（写回通途）— 仅记录**
- 目标：商品维度写「绍兴发货成本」(`sx_shipping_cost`，与目的地无关)；仓库维度写「头程 / 二次加工」(`first_freight` / `valuation_rate`，随仓库变)。
- 同事曾用「头程」里某 2 个字段分别记头程与二次加工。
- 是否走通途 API 还是界面 Excel 上传 **待定**；本阶段不做任何写操作，也不确定字段落点。

---

## 9. 复现脚本（bench 只读）

```python
# /tmp/probe.py on 阿里云-FZH-ERPNext-frappe；cd frappe-bench/sites && ../env/bin/python /tmp/probe.py
import sys; sys.path.insert(0, "/home/frappe/frappe-bench/apps")
import frappe
frappe.init(site="erpnext.vilavi.cn", sites_path="/home/frappe/frappe-bench/sites")
frappe.connect(); frappe.set_user("Administrator")
from tongtool_integration.sync.order_sync import _load_bom_cost_data, _resolve_split_factor_for_item
from tongtool_integration.tongtool_integration.doctype.tongtool_cost_review.tongtool_cost_review import _calculate_single_item_cost

result, l2f = _load_bom_cost_data()
idx = {}
for r in result:
    idx.setdefault(r.get("item_fg"), r)
sf = l2f["绍兴发货方式"]
for item, sku, wh in [
    ("KS0248-DM-45-IVORY","TT0001607K0010628","美东-CENTRADE"),
    ("KS0248-DM-45-IVORY","TT0001607K0010628-Cover","美东-CENTRADE"),
    ("KS0395-CTTM-218x115x55-CREAMYBEIGE","TT0031247K0064095-Foam","美中-FZH-DANEEY"),
    ("KS0110-KJB-100-BROWN","TT0031014K0062875-1","美东-CENTRADE"),
]:
    r = _resolve_split_factor_for_item(None, item, sku, warehouse_name=wh)
    c = _calculate_single_item_cost(item, wh, sf, idx, l2f, tongtool_sku=sku, quantity=1, split_factor=r.factor) or {}
    print(sku, wh, "| sx=%.4f head=%.4f proc=%.4f" % (c.get("sx_shipping_cost") or 0, c.get("first_freight") or 0, c.get("valuation_rate") or 0),
          "| factor=%.4f(%s)" % (r.factor, r.status))
frappe.db.rollback()
```

---

## 10. 证据与引用

- EN app 源码（生产 `阿里云-FZH-ERPNext-frappe:/home/frappe/frappe-bench/apps/tongtool_integration`，HEAD `0c4adf9`）：
  - `tongtool_integration/sync/order_sync.py`：`_load_bom_cost_data`、`_get_warehouse_cost_config`、`_update_order_item_cost_from_bom`、`_fill_missing_bom_cost_data`
  - `tongtool_integration/tongtool_integration/doctype/tongtool_cost_review/tongtool_cost_review.py`：`TongtoolCostReview.{rematch_skus,update_costs,upload_tongtool_excel}`、`process_order_excel_for_costs`、`_process_order_excel_dataframe_for_costs`、`_calculate_single_item_cost`
  - `tongtool_integration/sync/sx_cost_fallback.py`：`resolve_sx_cost_all / is_sx_total_path / scale_sx_value`
  - `tongtool_integration/sync/split_package_factor.py` / `split_package_factor_frappe.py`：`split_sku_suffix`、`resolve_split_package_factor`、`_select_mapping`、`_raw_line_warehouse`、`apply_factors_to_document`
  - `tongtool_integration/sync/item_match_resolver.py`：`is_item_match_eligible` / `item_match_state`
  - doctype JSON：`Tongtool Cost Review`（date/remarks/items）、`Tongtool Cost Review Item`（cost + warehouse 字段，**无 warehouse_source/goods_detail_id**）
- 规则口径：`docs/reference/tongtool-order-canon/`（`origin/docs/tongtool-canon-standalone`）`02-grouping-and-merge.md` / `03-price-matrix.md` / `04-cost-sources.md` / `rules.yaml`（PRICE-001~010、UNIV/FBA）。
- 本地资产：`warehouse_restock/AGENT_HANDOFF.md`（`split_cost_for_row`）、`item_cost_sx/AGENT_HANDOFF.md`（`_compute_ship_cost`）、`cost_adjust/AGENT_HANDOFF.md`。
- 实测：生产只读 bench（`frappe.init/connect` + `rollback`），31 张 Cost Review 单据、BOM 4086 行 / 79 列、6 个仓库配置、5 类尾缀样例（数据见 §7）。

---

## 11. 单据链回归诊断（2026-11-30 追加，用户实测触发）

### 11.1 「上传通途订单」和「上传通途库存SKU」是两套实现

| 入口（界面） | 按钮 | 调用的方法 | 成本计算函数 | 落库 |
|---|---|---|---|---|
| **单据** `Tongtool Cost Review` 表单（`tongtool_cost_review.js`） | 上传通途库存Excel / Rematch SKU / Update Item Cost | `upload_tongtool_excel` / `rematch_skus` / **`update_costs`** | **`order_sync._update_order_item_cost_from_bom`** | 是（`save()`） |
| **列表** `Tongtool Cost Review` 列表（`tongtool_cost_review_list.js`） | 上传通途订单Excel | **`process_order_excel_for_costs`**（模块级） | **`cost_review._calculate_single_item_cost`** | 否（返回 Excel） |

→ **确实是两套计价代码**（同一份 BOM 数据源/同一套列映射，但金额计算与门控是两份）。这正是「维护 2 套代码」的现状来源。

**具体哪些共享、哪些重复：**

| 关注点 | 是否共享 | 落点 |
|---|---|---|
| 通途SKU → EN 物料 | ✅ 共享 | `OrderSyncService._find_erp_item_by_tongtool_sku`（列表经 `_find_erp_item_by_tongtool_sku_sync` 调同一个） |
| BOM 成本表加载/命中 | ✅ 共享 | `_load_bom_cost_data`（`item_fg` 命中） |
| 仓库 → 抽哪一列 | ✅ 共享 | `_get_warehouse_cost_config`（`Tongtu Shipping Warehouse`） |
| 绍兴总成本兜底 | ✅ 共享 | `sx_cost_fallback.resolve_sx_cost_all / is_sx_total_path / scale_sx_value` |
| 数字尾缀 `-N` + 拆单 1/N 系数 | ✅ 共享 | `split_package_factor.split_sku_suffix / resolve_split_package_factor`（→ `Item Customer Detail`） |
| **组件尾缀 `-Cover/-Foam/-PPCotton` 判定** | ❌ 重复（两份内联 `in sku.upper()`） | 两个成本函数各写一遍 |
| **三档×后缀的金额矩阵（取哪三列、头程差额、加工置 0 等）** | ❌ 重复（两份手抄） | `_update_order_item_cost_from_bom` vs `_calculate_single_item_cost` |

→ 即：你最关心的「关联 EN 物料 / BOM 成本表 / 数字尾缀系数」**已经是单一来源**；真正重复、也是这次 bug 藏身处的是**最后那段「组件尾缀判定 + 三成本金额矩阵」**。把它抽成一个共享函数，两条链都调，即可「只维护一套」。

### 11.2 回归时间线（`git blame` / `git log`，生产 HEAD `0c4adf9`）

| 日期 | 提交 | 影响 |
|---|---|---|
| 2026-11-06 | `07a6878a` | 在 `_update_order_item_cost_from_bom` 开头加 `_apply_split_package_fields(order)`（全单先解拆包系数） |
| 2026-11-06 | `#20` 系列（`84c3734`/`3fe9a23`/`64bc409`/`4cd9cf6`/`91e8477`…） | 「仓库来源 + 原子化成本重算 + 家族仓库资格」——用户回忆中的 11 月初「拆分订单相关的激进调整」 |
| 2026-11-09 | `a63c229e` | 在该共享函数内加 `is_item_match_eligible` / 技术键去重 / **`is_factor_currently_eligible` 门控 + `skipped_lines`** |
| 2026-11-09~10 | `#21`(拆包系数) + `#22`(多候选解析器)：`4a9d625`/`d5f34df`/`7342822`/`d6d7952`/`2f4ddeb` | 拆单系数(1/N) 与多候选 SKU 解析合入；`d5f34df` 明确「成本消费者仅接受 eligible 匹配」 |
| 2026-11-17 | **`98a6a73` `fix(cost-review): 恢复Excel逐行成本与尾程处理`（PR #28 `feature/cost-review-row-upload-hotfix`）** | **修「上传通途订单」的 bug（11-13 左右发现）**：把列表/Excel 路径里「按订单号查家族、不完整就阻断导出」整段删掉，改为「逐行、保留输入行、不跨订单查询」；即恢复列表路径。**但只改列表路径，未动单据 `update_costs`** |

→ 结论：**「上传通途库存SKU（单据）」是 2026-11-09 起被拆单系数门控改坏的回归**；同事「几个月前还能用」发生在 11 月前，与时间线一致。11-17 的「恢复」只把列表路径救回，单据仍坏——于是今天变成两套代码、且单据那套不出数。
→ **与用户回忆完全吻合**：「11 月初做了拆分订单相关的激进调整」= `#20/#21/#22`（仓库来源/家族证据/拆包系数/多候选，11-06~11-10）；「11-13 左右发现上传通途订单 bug」= 列表路径被订单家族查询阻断；「后来改回来了」= `98a6a73`(11-17，PR#28) 删掉家族过滤、恢复逐行；**但这次只改列表，单据没跟上**。

### 11.3 真实单据复现（用户实测）

`TCR-2026-11-30-0001` 子行 `k7448h05qb`：SKU `TT0031035K0062924`、仓库 `美中-FZH-DANEEY`、`erp_item_code=KS0153-WGMSRKQCLG-78-GREY`、match=已匹配。点击 Update Item Cost 后：

- `cost_recompute_details.skipped_lines = {"k7448h05qb": "factor_not_current:warehouse_unconfirmed"}`
- 行上 `split_package_factor_status=warehouse_unknown`、`refresh=warehouse_unconfirmed`、`shipping_method`/三成本全空。
- 叠加第二道门控：该 SKU 在 `Item Customer Detail` 有 `美国公司=0.0`、`欧洲公司=0.0` 两行 → `parse_factor(0.0)` **非法** → 即使仓库确证也会 `invalid_factor`。

> **注意：「仓库未被确证」≠「仓库没登记」。** `美中-FZH-DANEEY` **已登记且配好列**（实测 `_get_warehouse_cost_config` 返回 class `USTX美中分公司`，非空）。`resolve_warehouse_evidence` 要的是**这条明细的仓库有可信来源**：要么 `goods_detail_id` 能在原始 `orderDetails.warehouseName` 找到、要么持久化了 `warehouse_source=line_explicit`。Cost Review 子表只有 `warehouse_name` 本值、既无 `warehouse_source` 字段也无原始订单行 → 被判「无法证实」而拒绝使用。这是**证据来源缺失**，不是配置缺失。

**这两条都是「门控误伤普通 Cost Review 行」，不是缺成本数据**：同一 SKU/仓库用列表口径算，结果正常 —— `绍兴发货方式=半成品`、`绍兴发货成本=96.3160`、`头程=22.9500`、`加工=36.0963`（`fg51.244+bcp45.072=96.316`；`bcpF 22.95`；`美中加工 36.096`）。即**成本是对的，被单据链的拆单系数门控挡住了**。

### 11.4 为什么 `-FOAM` 头程会是负数？

公式是 `头程 = 成品头程(cp) − 皮壳头程(pk)`（半成品档用 `bcp − pk`），用来剥离「已经算在皮壳里的那段头程」。**只要某物料的成品头程 < 皮壳头程，差额就为负。**

**实测（回 BOM 成本表逐行核实，2026-11-30）**：按 `item_fg` **去重后只有 10 个物料** 出现「头程成品 < 头程皮壳」（两者都 > 0；原始含重复客户码的行计数为 27，是同一批物料的多行）。其中 **只有 1 个是「成品」档**——`KS0149-WYB-40-WHITE`（皮壳头程 17.056 > 成品头程 8.200，作 `-FOAM` 时差额 = −8.856）；其余 9 个是「皮壳」档（皮壳档不消费 `cp−pk` 差额）。
- 结论修正：这是**真实存在但很窄**的 BOM 数据现象（多为成品头程未维护/偏小，如 `KS0522-XER-100x40x35-PINK` pk=126.28 vs cp=6.56）；**只有成品/半成品档的 `-FOAM` 才会把差额算成负**，去重后当前只命中 1 个物料。所以「一般不会为负」基本成立，但确实存在。
- 列表 `_calculate_single_item_cost`：`max(0, cp−pk)`，**截断为 0**（不出现负头程）。
- 单据 `_update_order_item_cost_from_bom`：`flt(cp−pk,...)`，**写入负值**。
- canon `PRICE-008` 倾向「负成本=数据错误，阻断暴露」而非静默清零。三者需业务拍板统一（**本次不改**）。

### 11.5 「只维护一套」的修复建议（EN app，第二阶段，需测试机先行）

目标：让「单据」和「列表」**共用同一套计价**，并修好单据回归。二选一：

- **方案 1（最小、推荐）**：把 `TongtoolCostReview.update_costs` 改为**逐行调用 `_calculate_single_item_cost`**（与列表同一实现，`order=None`、仓库取自子表 `warehouse_name`、系数用 `_resolve_split_factor_for_item`），写回子表三成本。改动仅限单据控制器，不动订单同步；列表不变。两入口从此同源。
- **方案 2（更彻底）**：把 `_update_order_item_cost_from_bom` 的**成本主体**替换为调用 `_calculate_single_item_cost`，只保留订单同步需要的「匹配/系数门控 + 技术键去重」外壳；单据与订单同步共用。改动面较大（影响订单同步），须回归月结。
- 两方案都需附带口径决策：`-FOAM` 负头程「截断 0 / 暴露阻断」二选一（建议按 canon 暴露 + 标注，但需财务确认）；以及 `Item Customer Detail` 里 factor=`0.0` 的语义（组件=1.0 合理；真拆单件若被存成 0.0 会高估，需数据核对）。
- 验证：EN 测试机 `ensh.vilavi.cn` 先改 → 用 `TCR-2026-11-30-0001` 同类行 + §7 样例回归 → 再按 `feedback_en_custom_app_release_flow` 发生产。
- **已实施并上线（2026-12-01）**：见 §11.6。

### 11.6 实施与上线记录（2026-12-01）

**已按方案1实施并上线。**
- EN app PR [#33](https://github.com/keyapi/tongtool_integration/pull/33)（合并 commit `9f2cc73`）：`TongtoolCostReview.update_costs` 改为逐行调用 `_calculate_single_item_cost`，**无 schema 变更、无迁移**。
- 只读预验证（生产数据、save 置空不落库）：`TCR-2026-11-30-0001` 的 `TT0031035K0062924`@美中-FZH-DANEEY → 半成品 `96.316 / 22.95 / 36.096`；`TCR-2026-11-11-0001` 的 `-Cover`（加工=0）、`-Foam`（半成品分支）均正确；9 月旧单 `TCR-2026-09-10-0001` 恢复出数。
- 生产部署：`git fetch upstream && git merge --ff-only 9f2cc73` → `bench --site clear-cache` + `bench restart`（web + worker 全部重启成功）。
- 落库验证：对 `TCR-2026-11-30-0001` 执行 `update_costs()` 并 commit，明细持久化 `ship=半成品 sx=96.316 first=22.95 val=36.0963` ✅。
- 备注：测试机 `ensh`/`erpnext.vilavi.cn` 上 `frappe_assistant_core` 缺 `__version__` 会阻断临时 raw-python 脚本（与本改动无关），故以「生产只读模拟 + 上线后落库验证」为准。
- 范围：仅改单据 `update_costs`；`_update_order_item_cost_from_bom`（订单同步）未动；未触碰其它计费/数据。

**补充（FAC MCP 上传工具 + 名称可选，2026-12-03）：**
- EN app 已有两个 FAC MCP 工具（`hooks.py assistant_tools`，随 `13f1882` 等提交在 main）：`cost_review_order_excel`（上传『通途订单Excel』→ `process_order_excel_for_costs` 列表口径，返回带成本 xlsx，不写库）与 `cost_review_stock_excel`（上传『通途库存Excel』到指定 TCR 单据 → `upload_tongtool_excel` → 导入+匹配+`update_costs`）。
- `upload_tongtool_excel` 原本**强制**要「货品名称/规格」列；但该字段仅展示（`tongtool_item_name`），成本只需 通途SKU+仓库。已 PR #34（合并 `02ee6f4`）改为**可选**。生产验证：**2 列（通途SKU+仓库）上传成功并出三成本**（`TT0031035K0062924`@美中-FZH-DANEEY → 半成品 96.316/22.95/36.096，名称留空）。
- 注意：`cost_review_order_excel`（订单工具）走完整通途订单表（含「商品成本」等列），给最小两列表会 `KeyError: '商品成本'`；**要 SKU+仓库 的两列入口是「库存」工具/`upload_tongtool_excel`，不是「订单」工具**。
- **2026-12-04 增强（MCP 直接返回三成本）**：`cost_review_stock_excel` 现在**直接返回每行三成本** `costs:[{tongtool_sku, warehouse_name, erp_item_code, shipping_method, sx_shipping_cost, first_freight, valuation_rate, split_package_cost_factor}]`；`tcr_name` 改**可选**——传则导入并写入该 TCR 单据（同时返回 costs），**不传则纯计算、不落库**（2 列 通途SKU+仓库 即可，货品名称可选）。生产实测：`TT0031035K0062924`@美中-FZH-DANEEY → 96.316/22.95/36.096；`-Cover` 行 → 加工=0。PR #35（合并 `b8b2eae`）。
- 现状小结：**通过 MCP「上传通途库存Excel」工具，给 通途SKU+仓库 即可直接拿到 绍兴发货成本/头程/二次加工 三个数**（不落库）；需要落单再传 `tcr_name`。

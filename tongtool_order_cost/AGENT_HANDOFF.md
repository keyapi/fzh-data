# tongtool_order_cost — Agent 交接

> **CLI**: `scripts/run_audit_170.py` · `scripts/remap_gsheet_sku.py` · `scripts/lookup_tongtool_sku.py` · `scripts/upload_monthly_order_sheet.py` · `python -m tongtool_order_cost.tongtu_cost_engine.cli build-order-tabs --month <月> --root .`
> **人读**: [README.md](README.md)
> **Skill**: `.agents/skills/tongtool-order-cost/SKILL.md`

## 业务背景

运营对「特殊规则改成本」有异议时，需要证明 Colab **1.7.0** 逻辑：匹配哪些订单、各科目 before→after→Δ。六月 AMZBAINAUS 多为 **ref（参考值）** 模式。

2026-08 追加：通途允许**改主档 SKU 名**。井的规则表用新名；1.4/Google Sheet 订单仍可能是导出当时的旧名。1.7.0 精确匹配会漏行。处理方式是**改订单表旧名→新名**，不改井的新名。

## 管道

```
订单xlsx(未改成本) + 规则xlsx + FX
  → 时间窗过滤 → 6列去重 → attach FX → ￥参考值
  → backup_* → coeff/ref 写入（FBA 正数尾程跳过；负数账期差异写入）
  → 重算产品成本/订单总成本/利润
  → change_events → 多 Sheet 审计 xlsx
```

Google Sheet SKU 改名（与 1.7.0 审计独立）：

```
bootstrap_gsheets_credentials.py
  → secrets/gsheets-service-account.json（gitignore）
remap_gsheet_sku.py --sheet <标题>          # 默认 dry-run
remap_gsheet_sku.py --sheet <标题> --apply  # 用户确认后
lookup_tongtool_sku.py <SKU...>             # 主档是否存在
```

## 关键模块

| 文件 | 作用 |
|------|------|
| `tongtool_order_cost/engine_170.py` | 与 notebook Cell 22 对齐的应用引擎 |
| `tongtool_order_cost/audit_sources.py` | 只读源盘点/快照 + 分块取数二分失败隔离（U1/U3） |
| `tongtool_order_cost/profitability_audit.py` | 盈利审计核心：行身份/grain/口径矩阵/异常分类/利润倒挂（U2/U4/U5/U6） |
| `tongtool_order_cost/profitability_report.py` | 对账闸门 + JSON/Excel(17表)/管理摘要（U7） |
| `tongtool_order_cost/ustx_cost_compare.py` | 美中 USTX 三方案成本对比：列合同 / B1·B2 成本目录 / 全月逐行比较 / 归因 / 闸门 / 产出（纯离线） |
| `tongtool_order_cost/audit.py` | 事件 → 审计簿 |
| `tongtool_order_cost/io_loaders.py` | 订单/规则/汇率加载 |
| `tongtool_order_cost/pp_cotton.py` | 美中 DANEEY 订单 × BOM Cost List → PP 棉 kg 估算 |
| `tongtool_order_cost/gsheets.py` | 本地 SA JSON → gspread Client / gsheet2df |
| `tongtool_order_cost/sku_map.py` | 已确认旧→新映射；gray60 / Foam97 例外 |
| `tongtool_order_cost/tongtool_goods.py` | ERP2 `erp2_product_goodsquery` |
| `tongtu_cost_engine/domain/build_tabs.py` | **build-order-tabs**：raw+成熟合并+BOM → self 166 / FBA 95 / merged 78 |
| `tongtu_cost_engine/domain/tab_contracts.py` | 三张表的稳定列合同（166/95/78）与产品属性列 |
| `scripts/run_audit_170.py` | 1.7.0 特殊规则审计 CLI |
| `scripts/fetch_month_orders.py` | 导出源表 `YYYY年M月订单`/`FBA订单` → `raw_<月>.csv`/`raw_fba_<月>.csv` + manifest |
| `scripts/fetch_fx_rates.py` | GS `和财务部共享/汇率` 按月导出 |
| `scripts/fetch_us_zip_zone.py` | GS `和财务部共享/美国UPS邮编分区` → `out/us_zip_zone.csv`（邮编前3位→美国分区，展开 a-b/& 区间；Colab 4.1.1） |
| `scripts/fetch_special_orders.py` | 从 ws `处理特殊订单` 导出删除清单；`build-order-tabs` 默认自动应用（`--require-special-orders` 缺失即失败） |
| `scripts/check_warehouse_map.py` | raw 发货仓库 vs `wh_map.tsv` 覆盖检查 |
| `scripts/fetch_warehouse_cost_sources.py` | 仓库 → 成本来源编码映射导出（GS） |
| `scripts/build_product_attribute_master.py` | 从历史 self 表抽取产品属性主数据 TSV |
| `scripts/bootstrap_gsheets_credentials.py` | 从 Colab notebook cell 0 抽出 SA 到 `secrets/` |
| `scripts/remap_gsheet_sku.py` | Google Sheet SKU 列 dry-run / apply |
| `scripts/lookup_tongtool_sku.py` | 通途主档 SKU 存在性 |
| `scripts/estimate_pp_cotton.py` | PP 棉用量估算 CLI |
| `scripts/audit_monthly_profitability.py` | 月度盈利审计 CLI：`list`/`snapshot`(只读冻结)/`analyze`(离线)/`ustx-compare`(美中三方案离线对比) |

## Notebook / Google Sheet 约定（2026-11-10 更新）

1.7.0 读 gs **和财务部共享** → ws **黄-特殊规则-订单改销售额成本**（`use_local_rule_csv_170 = NO`）。
旧 ws **Jeck特殊规则-订单改销售额成本** 自 2026-11-10 起只读留存，不再作为 1.7.0 输入。

**参考值优先（老板 2026-11-10 确认）**：同一行同时有系数和参考值时，按参考值执行、忽略系数；引擎打印 `⚠️ ... 按参考值优先`，并在 `meta["n_mixed_ref_priority"]` 计数。Colab cell 22 同步。

**FBA 列对齐**：28 条 FBA 规则的 `二次加工` 参考值已移到 `绍兴二次加工`（二次=0），参考值数值未改；新成本口径下 FBA 二次加工固定为 0。

**成本口径**：分公司发成品（USNJ/USTX/PL method=成品）二次加工=0（202609 18 行 −1,341.65；202608 16 行 −1,303.48）；FBA 二次=0，绍兴二次直接用 `cost_sxbzcp`，不要再用 `sx_cost_all − cost_fg`（264 行 `sx_cost_all=0` 但 `cost_sxbzcp>0` 会低估；issue `keyapi/work_order_task#6` / `keyapi/tongtool_integration#24`）。最终订单成本表是 `build_tabs/1104 BOM`；`out/merged_202609.csv` 11-04 是旧表，不作最终口径。

六月订单两份 workbook 都有这 3 张 FBA 相关表（列名不完全一样）：

| 工作表 | 常见 SKU 列 |
|--------|-------------|
| `2026年6月FBA订单` | `SKU`（销量汇总） |
| `写回2026年6月FBA订单` | `SKU`（订单明细） |
| `写回2026年6月FBA订单和非FBA订单` | `通途SKU` |

Workbook 标题：`通途订单202606-特殊规则`（1.7.0 用）、`通途订单202606`（不用来跑特殊规则，SKU 仍应对齐）。

## 已确认旧→新（AMZBAINAUS FBA Velvet）

| 订单旧名 | 井/主档新名 |
|----------|-------------|
| `BNFBAvelvetblack-100` | `BNUSFBA-Velvet-Black-100` |
| `BNFBAvelvetgray-100` | `BNUSFBA-Velvet-Grey-100` |
| `BNUSFBA-vel-grey153` | `BNUSFBA-Velvet-Grey-153` |
| `BNvelvetblack-153fba` | `BNUSFBA-Velvet-Black-153` |

**不要替换：** `BNFBAvelvetgray60`（通途主档存在：三角无扣 60CM）；`CENKZ159410287-BLACK-97`（自发货 CEN）。
**规则笔误：** `FoamFBAKZ159410287-BLACK-97` → 应写 `FoamFBAKZ159410287-BLACK-100`（改规则，不改订单 100→97）。

## 去重键（6 列）

`运营人员` + `发货区域` + `通途SKU` + `渠道账号不含国家` + `渠道账号` + `发货仓按销售汇总分类`（`keep=last|first`）

## 验证要点

1. `ref_usd × fx × 发货数量` = 数量列 after
2. FBA 尾程：参考值 **>0 或 =0** 不改 `运费`；参考值 **<0** 按账期差异写入 `运费`
3. `01_科目瀑布` 各科 Δ 与总览一致
4. SKU 替换：apply 后旧名计数为 0，新名计数 = 原旧名计数，gray60 计数不变
5. 混合规则：`meta["n_mixed_ref_priority"]` 应等于同时有系数/参考值的生效规则数；这些行不应进入 `n_skipped`

## 相关档案

- [审派生成本/规则结果的独立验证法](../docs/solutions/best-practices/auditing-derived-costs-independent-verification.md)
  —— 老板质疑成本/利润率时：外部对偶、同名列陷阱、无留档只能"量级吻合"

- [gspread insert_cols 把行当列](../docs/solutions/developer-experience/gspread-insert-cols-rows-as-columns.md)
  —— 批量插列前先确认 API 的 rows/cols 语义；写前备份、写后回读

- [月度盈利审计](docs/reference/monthly-profitability-audit.md)
  —— 老板质疑「平均成本/运费低、回款低反而利润高」时：**先 snapshot 冻结、再 analyze 离线**，
  口径矩阵 + 对账闸门 + JSON/Excel/管理摘要；**只读，不回写 GSheet/EN**。
  含 **美中 USTX 三方案成本对比**（`ustx-compare`：A 现状 / B1 测算表 / B2 EN-import 重建）——
  证明美中改走当地二次加工后四项成本怎么变；**纯离线、不写任何表**。
  要点：B1(人工测算) 与 B2(EN 重建) 非同源，**差异即结论**；头程与现状同源（A 已按绍兴发货方式取 EN 值 → Δ=0），仅「按皮壳重量」勾选项会再差 −16,517；
  另有 **B3 新工资情景**（工资率 167.8→105，只动 `operating_cost`，其余保持 9/3 快照）：7 月美中合计 A 526,225 → B2 791,137 → **B3 717,678**（ΔB3 +191,453）；需 `--wage-boms` 指向 EN 逐 BOM 工序表。见 `docs/reference/en-ustx-bom-wage-rate-spec.md`。
- [Colab 成本引擎逆向规格](docs/reference/colab-cost-engine-spec.md)
  —— 皮壳/头程/二次加工/绍兴二次加工的确切 pandas、仓库→成本来源编码、美中口径不对称的代码证据。
- [EN 直接采购件用「自套 BOM」出成本惯例 + 骨架缺口](../docs/solutions/architecture-patterns/en-direct-purchase-self-bom.md)
  —— 订单成本码为空时，先查物料有没有自套 BOM / 在不在皮壳平均表（`WL-shape-frame` 骨架就是漏项）
- [棉包 KS0050 计价改为配套物料 BOM（44 元/件）与两套报表同口径](../docs/solutions/workflow-issues/tongtu-ks0050-cotton-pack-bom-pricing.md)
  —— 成品 valuation → USTXBZCP BOM；v1/v2 报表同口径；改已提交 BOM 的 frappe 写法与本地快照/167 列表刷新

## 凭证

| 用途 | 本地文件 | git |
|------|----------|-----|
| Google Sheet | `secrets/gsheets-service-account.json` + `tongtool_order_cost/.env` | 忽略 |
| 通途 ERP2 | `tongtool_api/.env` | 忽略 |

Cursor Agent 用用户级 MCP `user-tongtool_erp2_primary`（`~/.cursor/mcp.json`，由 `tongtool_api/setup_cursor_mcp.py` 写入）。CLI 脚本仍用 `tongtool_api/mcp_http.py`。限流仍是商户合计 5 次/分钟。

## 禁止

- 不要把订单/规则大 xlsx 提交进 git
- 不要提交 service account JSON / notebook 私钥
- 不要修改旧 ws「Jeck特殊规则-订单改销售额成本」（只读留存）
- 不要把新 ws 第 511–516、610–614、776–777 行的系数重新填回；参考值优先，系数只作历史对照
- 不要直接 push main；走 `feature/...` + PR

## 通途SKU→EN物料 的权威桥（2026-10-17 起）

排查 USTX 成本时确立，**优先用·别猜解析**：

- **两条权威源**（都不需通途 API）：EN `Item Customer Detail.ref_code`（**REST 403，须 SSH 查 DB**）；gsheet `importBOMCostList.客户物料号`（现成列）。
- EN 物料名 → 重量模板：**去末段(颜色) + 前缀 `ZLMB#`**。
- 口径 **直连优先、旧键兜底**：`ustx-compare` 的 `--direct-map` / 默认取 `客户物料号`；`--no-direct` 关。7 月美中直连覆盖 **99.9%**（4367/4372），相对旧键 ΔB2 264,912→268,610。
- **改 gsheet 前**：`import皮壳成本` 是 `IMPORTRANGE` 拉的，**改它无效**；改源工作簿 `财务部绍兴成本核算表单2023`（`皮壳成本平均…`/`品类使用面料`/`材料价格明细`），且**源表+成本表成对改**。
- 详见 `docs/reference/cost-engine-spec/`（27/28 页）与 `docs/solutions/integration-issues/tongtu-en-item-mapping-and-gsheet-source-fix.md`。

## 通途订单成本引擎迁移（`tongtu_cost_engine`，2026-11-05 起）

- 目标：Colab 成本引擎 → 本地包；主路径 **合并成一件成品 + 月末 BOM 单位成本 × 件数**；EN 订单行存储成本只作对账（会陈旧，如 CENTRADE 0 vs BOM 165.128）。
- 四列：皮壳=BOM `cost_fg`；头程=BOM 头程列；二次加工=目的地 `valuation_rate`（FBA=0、美国海外仓=USTX；**分公司发成品=0**）；绍兴二次=皮壳 0 / 半成品包装半成品 / 成品包装成品 / FBA `cost_sxbzcp`（含半成品包装）。恒等式：四列（除头程）= 1件产品成本。
- 订单全集：EN 有效单（`invalid=1` 只作 aux 校验）；拆分子单 `_1/_2` 保留；GS 原始表作业务骨架，`写回…` 只对拍；FBA 成本用 EN 明细，GS FBA 销量表作 78 列骨架。
- 套件：Product Bundle 全子件 method 一致才派生；TJ# 与子件不得双计；`show_kit_items` 报表可对账。
- Canary：旧值必须取目标写回表（不是销量报表）；写前备份/hash/锁，写后回读；不一致用备份整体回滚。
- 代码：`tongtool_order_cost/tongtu_cost_engine/`；文档：`docs/reference/cost-engine-spec/32-38`；经验：`docs/solutions/architecture-patterns/tongtu-cost-engine-local-migration.md` 等三篇。

### 坑：单独卖皮壳/海绵/PP棉 ≠ 产品歧义（2026-11-06）

- **共享皮壳**（如 `TT0031187K0063920-Cover` 同时挂 KS0340 PP棉 / KS0342 海绵）别名天然多候选；不能当歧义留空。
- **先看原始订单有没有配套行**：同 `order_common` 有 Cover + Foam/PPCotton → 拆单，合并成一件成品计价；只有一行 → 单独卖单品，按 EN 后缀特例逐行计价。
- **行级身份用 EN `erp_item_code`**（行级权威）；但**拆单组内 Cover 行不采信**自己的 EN 物料号（常被默认到另一产品线），由填充行锚定。
- `-COVER`：皮壳成本 + 皮壳头程，绍兴二次/二次=0；`-FOAM`：皮壳=0，绍兴二次=绍兴包装成本，头程=总额−皮壳；`-PPCOTTON`（method=皮壳）：皮壳/绍兴二次/头程=0；FBA 全部绕过。
- 规则与实测：`docs/reference/cost-engine-spec/38-en-line-identity-and-single-item-suffix.md`。

### 坑：拆单合并成本写回（2026-11-09）

- **组行识别**：模板行可能是拆单前公共单号（`Cds-…QFL`）、TikTok 归一化单号（`…-1`）或单行组显示组件 SKU；Phase36 必须按 `order_common` / 数字主体映射，不能按 `(订单号,通途SKU)` 精确匹配后清零。
- **件数**：EN 原单组件行重复不代表件数翻倍；子单皮壳件数可确定时以子单为准，只有 `pieces_ambiguous/zero` 才用原单兜底。
- **产品族**：同一皮壳用于 PP 棉/海绵两种成品；两族 `item_group` 只差「PP棉 vs 海绵」→ 填充行定产品；只差款式/图案 → 皮壳定产品；皮壳 EN 行在错误族时按族前缀替换（`KS0342-HLR-50-DEEPBLUE`→`KS0340-HLR-50-DEEPBLUE`），构造不出则阻断。
- **订单号截断**：模板订单号少一段会表现为 `crosswalk_missing`，不是缺行；本地模板与 GS 要同步改。
- **审计**：合并组按「单位成本 × 发货数量」对比 Phase2 四列合计；组内行不套单品后缀矩阵。
- **FBA 对比**：绍兴包装半成品是共同部分；分公司/FBA 的绍兴二次是扣掉半成品后的增量，`半成品+增量=四列绍兴二次`；FBA合计=皮壳+成品包装+FBA头程。财务表在 `out/fba_vs_branch/`，共享副本在 `D:\Work\王忠于\成本核算\`。
- 经验：`docs/solutions/workflow-issues/tongtu-split-merge-writeback-cost-rules.md`、`docs/solutions/conventions/tongtu-split-types-and-presplit-sku.md`。
- **EN 登记**：只写子表 `customer_items.ref_code`，不写主表 `Item.customer_code`；组件多对多、完整 SKU 唯一；配套 issue `work_order_task#4` / `tongtool_integration#22`。
- **Colab 退场**：截至 4.8 的成本/拆单合并核心已移植；2026-11-10 已补 `build-order-tabs`，可本地重建三表。对照表见 `docs/research/2026-11-09-colab-local-parity-audit.md`。前置脚本：`scripts/fetch_month_orders.py`、`scripts/fetch_fx_rates.py`、`scripts/fetch_special_orders.py`、`scripts/check_warehouse_map.py`、`scripts/fetch_warehouse_cost_sources.py`、`scripts/build_product_attribute_master.py`。GS 读写触点矩阵见 `docs/reference/tongtool-order-pipeline.md` §0.1（唯一未移植写回：`检查运营人员-写回…`）。

### build-order-tabs（2026-11-10，停用 Colab 的关键件）

```bash
cd tongtool_order_cost
uv run python -m tongtool_order_cost.tongtu_cost_engine.cli build-order-tabs --month 202608 --root .
```

- 输出 `out/build_tabs/<月>/`：`self_build_<月>.csv`（166）、`fba_build_<月>.csv`（95）、
  `merged_build_<月>.csv`（78）、`parity_<月>.md`、`manifest.json`、`recon_95_78*.csv`、
  `self_cost_audit.csv`、`fba_cost_audit.csv`。
- **行集合**：成熟合并组 1 行 + 透传行（202608 10,819；202609 6,219，2026-11-11 新增 2 单 QDY 删除）。
  旧 Colab 的「组件行 + 合并展示行」双计 **不复刻**。
- **特殊订单自动处理**：build 默认读 `out/special_orders_<月>.csv`（`fetch_special_orders.py`
  从 ws `处理特殊订单` 导出）并自动过滤 raw、写回 `raw_<月>_filtered.csv`；
  `manifest.stats.special_orders` 记录删除行/单数与命中订单号。正式月跑加
  `--require-special-orders`，清单缺失直接失败（否则断言为 `warn` 并按原始 raw 构建）。
- **合并组金额**：发货数量=pieces；售价=组内组件售价之和；售价*汇率=组售价×财务汇率；
  运费=组内 `物流商运费` 之和。**不要**再用 `包裹总运费`/`通途运费` 当尾程。
- **FBA 95**：按 GS `订单数量` 展开 UUID 行；首行承载量/额，占位行只保留单位成本；
  订单号是确定性 UUID5；单位成本来自 `fba_shadow`。
- **merged 78**：`平台SKU←MSKU`、`通途SKU←SKU`、`售价/汇率` 空、`售价*汇率←销售额`。
- **对拍**（vs `phase36/<月>/gs_ready`）：FBA 全 0；self/merged 成本与数量 0；
  202608 利润 +1,729.97（追回旧表丢的填充物销售额）；202609 运费 +304,541.93
  （旧表生成时尾程只补了 1,344 行，当前快照 3,969 行）→ **重写 9 月 GS 前必须财务确认**。
- **属性口径**：`品类尺寸面料编码` 写 EN 物料号（不是 Colab 旧键）；`品类` 写 EN 物料组；
  旧叶子品类/部分编码从 `product_attributes.tsv` 或旧写回兜底，缺失见 parity 报告。
- **成本列一致性（2026-11-10）**：`皮壳含包装成本/不含/系数` 统一=当前 `皮壳成本`；
  `EN绍兴包装半成品/成品成本` 统一=当前 BOM `cost_sxbzbcp/cost_sxbzcp`。
  **不要**再从旧写回继承这些列，否则会出现 76.961 与 53.939 并存。
- **method 唯一依据（2026-11-10 定案）**：定价 method 一律取 **BOM 主档 `shipping_method`**
  （`load_orders` 按 EN 行级 exact item / 别名候选解析）；EN 订单行 method 只写 `en_method`
  审计，不参与定价。仓库（主仓/退货仓/皮壳仓）不改变 method/成本。
  组件后缀行同样按 BOM method + 后缀矩阵；不要再用 EN method 做任何定价分支。
  202608 仅 46 行、202609 仅 9 行 EN=皮壳 / BOM=半成品，其余完全一致。
- **方法/仓库审计**：`out/build_tabs/<月>/self_method_warehouse_audit.csv`。
  202609 有 468 行 raw 仓库=`美中-FZH-DANEEY` 但 EN=`…-退货产品仓`，同一 SKU 会因此
  出现 绍兴二次 0 vs 16.52；排查先看这张表，不要只看 raw `发货仓库`。
- **GS 写回（2026-11-10）**：先做了 29 列最小修补（8/9 月 6 个 ws，readback 0）；
  随后 **202608 全量替换**为 build_tabs（self 10,870→10,819、merged 12,836→12,785、
  FBA 不变；总成本 0 差异、利润 +1,729.97），readback 0。
  202609 同期全量替换（运费按更新后的快照 +304,541.93，利润 −303,265.29）。
  备份/明细：`out/gs_min_patch_<月>/`、`out/gs_full_replace_<月>/`。
  端到端步骤与判断标准见 `docs/reference/tongtool-order-pipeline.md`。
- **未动列**：`运费`（9 月仍是模板旧值）、销售额、商品属性、`EN绍兴包装*`、
  `是否皮壳/当月类型`、行集合；全量替换 build_tabs 前需逐项确认语义。
- **FBA shadow 缓存**：`fba_shadow_<月>.manifest.json` 记录 BOM/EN/GS 输入 sha256；BOM 变化后 build-order-tabs 自动重建；显式 `--fba-shadow` 不一致直接失败。成本阻断/shadow 缺失已纳入失败门禁。
- **GS 全量写回入口**：`scripts/gs_full_replace.py`（默认 dry-run，`--apply` 写）。
- **FBA 绍兴二次 = `cost_sxbzcp`**（含半成品包装）；上游 `sx_cost_all` 在 `cost_fg=0` 时漏计，已提 `work_order_task#6`，消费侧兜底 `tongtool_integration#24`。
- **GS 写回已切换**（2026-11-10 起 8/9 月；2026-11-12 起 7 月）：入口 `scripts/gs_full_replace.py`
  （默认 dry-run；`--book` 可写 `通途订单YYYYMM-特殊规则`）。
- 详细说明：`docs/reference/build-order-tabs.md`。

- **E2E 门禁（2026-11-18）**：汇率必须唯一/有限/>0；仓库模糊匹配唯一；渠道账号空值、订单号/SKU 空值、数值非有限、FBA 国家未知 → fail；写回要求 manifest + 输入/输出 sha256 + 特殊订单/flags；回读错误停止。见 `docs/reference/build-order-tabs.md` 与 `docs/solutions/best-practices/tongtu-e2e-gates-silent-failures.md`。

### 202607 重算与美国本地成本（2026-11-12）

- **202607**：self 9,552 / FBA 1,653 / merged 11,205；self 总成本 2,750,957.10、利润 2,707,801.37。
  已写回 `通途订单202607` 与 `-特殊规则` 三表（特殊规则表被覆盖为基础表，**1.7.0 需重跑**）。
- **差异主因**：美中二次加工改用目的地 valuation（旧表误用绍兴/半成品）；1104 BOM 皮壳；
  FBA 绍兴二次=`cost_sxbzcp`、二次=0；2 个包裹尾程手工修正 −586.67。
- **美国本地产品（棉包 KS0050）架构**：产品不建 BOM（`cost_fg=0`）；
  成本来自配套物料 `USTXBZCP#KS0050-<尺寸>` 的 BOM = PP 棉 kg × 15.0（价目表「美中USTX标准采购」）
  + 包装工序 **44 元/件**（time_in_mins=13.06672 × hour_rate=202.04＝美中USTX包装净工价 167.8+34.24），
  total = PP用量×15.0 + 44（2.2/5/10/15/20/30LB = **59/78.5/111.5/146/180.5/248**）；
  物料组 `棉包` 发货类型=成品。引擎例外：**成品 + cost_fg=0 + 绍兴=0 + 目的地 valuation>0
  → 二次加工=valuation**（皮壳/绍兴/头程=0，只计一次）。规则见 `cost-engine-spec/32`。
- **2026-12-03 棉包计价改为 BOM 口径**（原为成品 valuation）：`USTXBZCP#KS0050` 六个 BOM 的包装工序
  由「5min×16.607 占位」改为「13.06672min×202.04=44 元」；USNJ 版仍旧口径（待定，本任务未动）。
  两套报表 `BOM Cost List`（key_test，v1）与 `BOM Cost List V2` 的「美中加工成本」**同口径**：
  均取该 USTXBZCP 物料 `is_active=1,is_default=1` BOM 的 `total_cost`，无则回退 `Item.valuation_rate`；
  成品 `valuation_rate` 仅作兜底（BOM 存在时不使用）。10 月三表已按新成本写回：
  二次加工/1件成本/订单总成本 各 **+3,324.05**、订单利润 **−3,324.05**（78 行，系数列 ×1.2 同步）。
- **别名登记**：FBA 3 个 Rosoon SKU 已写入 EN `customer_items.ref_code`；本地补丁
  `config/item_alias_overrides.csv`。美国销售尺寸 138 = EN 140。
- **大件云仓**：第三方大件（金属文件柜）显式零成本 `third_party_warehouse`，不按未登记阻断。
- **已用 EN 报表验证**（`BOM Cost List V2`，filters 见 `build-order-tabs.md`）：KS0050 六个尺寸
  `cost_fg=0 / cost_sxbzcp=0 / shipping_method=成品`；USTX 5LB=78.5（2026-12-03 新口径），
  USNJ 5LB=35.42（仍旧口径）。日报表带 `show_ref_code=1` 会按每个客户码重复行；
  本地导出用 `show_ref_code=0` 或按 `item_fg` 去重。

### 坑：皮壳成本=0 疑似成品 BOM 缺失（2026-11-26）

- **现象**：`build-order-tabs` 的 self 表里，部分 `是否皮壳=皮壳` 的行 `皮壳成本=0`、
  但 `1件产品成本>0`（只剩目的地 `二次加工`）。对拍旧 Colab 表，同一 `通途SKU` 旧 `皮壳成本` 非 0，
  差的就是皮壳那一行（如 `TT0031112K0063740` 旧 191.30→新 117.95）。
- **根因**：1104 BOM 里这些成品 `bom_fg` 为空、`cost_fg=0`，只有绍兴成品包装 BOM（`cost_sxbzcp`）；
  method=皮壳 时绍兴二次固定 0，皮壳一截被丢。**不是** US 本地棉包 KS0050（那类 `是否皮壳≠皮壳`）。
- **系统性**：202607/08/09/10 命中 **50/45/32/36 行**；202610 涉及 14 个物料
  （KS0301-XER-*、KS0001-TR/CMM/CMGDTH/MM/HLR、KS0464），预估少计约 2,700（仅旧值可估部分）。
- **已实现借用（2026-11-27）**：`_apply_finished_bom_borrow` 对 `皮壳 + bom_fg空 + cost_fg=0` 的物料，
  先借同「品类-面料-尺寸」其它颜色的 `cost_fg`（取**众数**，避免个别异常色如 CMM-153-PURPLE=19.575）；
  整族都缺 BOM 的个例走 `config/finished_bom_borrow_overrides.csv` 跨面料指定 lender
  （`MM-153-BLUE←CMM-153=64.93`、`KS0464-FHXYR←MSTWB=43.228`）。只改派生文件 `out/bom_cost_borrowed_<月>.csv`
  的 `cost_fg`，**原始 1104 BOM 不动**；审计 `out/finished_bom_borrow_audit_<月>.csv` + manifest `finished_bom_borrow`。
- **门禁**：`皮壳成本=0但产品有成本（疑似成品BOM缺失）`（`warn`；借完后应为 `pass`）；确认应为 0 的写
  `config/known_zero_shell_allowlist.csv`。与「目的地加工缺失」互补（那是 皮壳>0、二次=0）。
- **10 月已借入并写回**：self 皮壳 +3,268.23（总成本 1,856,044.80→1,859,313.03，利润 −3,268.23），
  FBA Δ0，merged 同步 +3,268.23；三表 readback 0。**7/8/9 月不重算**（已提交财务，老板定）。
- **皮壳成本以成品BOM明细行引用的 PK# `bom_no` 为准**（2026-11-27 定）：`finished_bom_borrow_overrides.csv`
  用 `cost_fg` 绝对列写入「引用的 PK# 子BOM total_cost + 内胆(ND#)子BOM total_cost」：
  - `KS0301-XER-{100,140,194,200,153}-GREYBEIGE = 68.5792 / 83.026 / 106.6008 / 107.9182 / 89.6724`（均引用 **PK#-002**）；
  - `KS0464-FHXYR-60x45x42-RED=45.86704`（引用 PK#-002 36.41784 + ND#-001 9.4492）；
  - `CMGDTH-183-GREY=59.882`、`CMM-153-YELLOW=64.93`（同款换色面料单价相同）。
- **⚠️ 001/002 历史教训**：XER 的 `PK#-001`（雪儿绒 XERML1010）**自 2025-03-27 起被新建的 002 取代停用**
  （140/200/153 在 2025-04-08 又启过、2026-09-10 再停）；**成品 BOM 明细行引用的是 002**。
  教训：**不要因为「某 PK# 有成本/被停用」就启用它**，必须看成品行引用的 `bom_no`。已把误启的 001 恢复停用。
- **全部改用荷兰绒（2026-11-27 定）**：雪儿绒难采购，三角靠枕等改用荷兰绒(HLR1020)降本。
  已把 `PK#-002`：140/200 两道面料 XERML→HLR（MG/CREAM）、153 补 2.1m CREAM（原来漏一道），
  并 `update_cost`。PK# 物料 `valuation_rate` 同步为新 BOM 成本、成品 BOM `update_cost` 后：
  成品 100/140/194/200/153 = **68.579 / 83.026 / 106.601 / 107.918 / 89.672**（与补丁一致）。
  （本版 `rm_cost_as_per` 不支持 "BOM Rate"，只能 Valuation/Last Purchase/Price List，故走「皮壳物料估值= BOM 成本」。）
- **已启用并设默认**：成品行实际引用的 PK#（XER 5 尺寸的 `-002`、KS0464 的 `-002`）及对应 ND# 都置 `is_active=1,is_default=1`。
- **EN 客户码变更（2026-11-27）**：`SXQC-CENKMM-Blue-153` 从 `KS0001-MM-153-BLUE` 改名为
  `删除SXQC-CENKMM-Blue-153`，并新登记到 `KS0001-CMM-153-BLUE`（纯棉麻）。本地 `out/item_refcode.csv` 已同步修改
  （MM→删除…、CMM→SXQC…），`EnResolver` 实测 `SXQC-CENKMM-Blue-153→KS0001-CMM-153-BLUE`。
- **10 月对财务口径**（财务拿的是「第一次借用版」皮壳 345,173.13）：按引用 BOM + 荷兰绒重算后
  `皮壳成本=344,603.13`（**−570.00**）、`绍兴二次加工成本=54,139.00`（**不变**）、
  `订单总成本=1,858,743.04`（−569.99）、`订单利润=1,650,383.95`（+569.99）；self+merged readback 0。
- **根因日期**：大停用批次 **2026-09-10**（登录 `1un_pmvzg…`），同时停了 001 与 002（140/200/153 的 001+002、194 的 002）；
  100 的 002 于 2026-10-09 由高晴启用，194 的 002 于 2026-11-27 由高晴启用。
- **根治**：让 EN/BOM 补成品 BOM（`bom_fg`）；或财务先定「用 `cost_sxbzcp` 当皮壳」的口径（会与
  destination valuation 覆盖面冲突，不能擅自改）。经验：`docs/solutions/workflow-issues/tongtu-missing-finished-bom-zero-shell-cost.md`。
- **BOM 版本事实**：`out/bom_cost_product_with_disabled.csv` = 11-04 启用物料成本（2,142 行，与 11-04 `latest` 0 差异）
  + 11-11 补的 216 停用行 + 6 棉包 = 2,364；**未用 11-18 之后版本**。4 个 XER 至今停用（cost_fg=0）即为此快照早于重开。
- **静默源坑（已修）**：`build-order-tabs` 的 EN 默认曾固定找 `en_items_all_089.csv`，不带 `--en-items` 会
  **静默用错月份 EN**（10 月曾致 5 行组件阻断、2 单拆错、self 6236→6238）。已改为优先取
  `en_items_all_<月>.csv`（8/9 月本就该用 089，不受影响）。
- **美国分区（Colab 4.1.1，2026-11-29 已移植）**：`fetch_us_zip_zone.py` 把 GS `美国UPS邮编分区`
  展开成 `out/us_zip_zone.csv`（邮编前3位→分区）；`build_tabs` 对 US 行按邮编前3位填 `美国分区`（覆盖旧继承）。
  `美国邮编前3位` 本就有（邮编[:3]）。门禁 `美国分区未匹配（US）` 为 warn（202610 仅 3 行/2 个新邮编未命中）。
  注：GS 当前不可达时，`out/us_zip_zone.csv` 可由历史备份反推（848 个前缀，0 冲突，覆盖 4857/4860）。

### 2026-12-04 7-9月基础重算（含两仓/最终尾程）+ 门禁 + 主表写回

- **尾程来源改为 EN TCR「最终尾程费用」**：`scripts/build_raw_from_tcr.py` 把 EN TCR 预估文件当 raw（`物流商运费:=最终尾程费用`），build 的运费守恒门禁自然对最终尾程成立。7/8/9 最终尾程 Σ=709,872.31 / 723,099.42 / 350,602.88。
- **⚠️ 停用仓整类被新导出排除**：`FZH-DANEEY-成品仓/半成品仓` 是 **9 月才停用的真实对外发货仓**；12-04 通途导出把它们整类丢了（7 月 454 行→26,077.86；8 月 292 行→12,048.03；9 月 0）。7/8 必须保留这两仓：用「旧全量 EN 结果(含两仓) + 非停用行用 12-04 最新 EN 覆盖」的结果级合并（`..._含两仓_202612041402.xlsx`）当宇宙，再 `build_raw_from_tcr` 生成 `raw_<月>_tcrfull.csv`。9 月行集一致直接用。
- **重建结果**（tcrfull，全 ok=true）：self 7/8/9 = 9552 / 10819 / 6219（=已提交宇宙）；门禁全 pass：运费守恒(最终尾程)、**重复计成本=0**、整套缺失=0、普通品成本=0、皮壳=0。
- **新增门禁（build_tabs）**：R1 整套+组件都计价（fail）、整套成本缺失（fail）、普通品成本=0（fail）；R2 同单+同SKU多行仅统计不拦（多包裹/多件正常）。`config/whole_component_relations.csv` 只 6133→-2；调研确认无其它跨KS整套/组件零成本（其它套装各有独立BOM，登记会清零→不建议）。
- **主工作簿 7/8/9 三表已写回 readback 0**。Δ（旧GS→新）：运费 7 +680.08 / 8 +23,602.77 / 9 −73,314.72；皮壳 7 +3,999.54 / 8 +3,498.69 / 9 +1,949.64；订单总成本 7 +4,370 / 8 +27,424 / 9 −69,831；利润 对应反向（9 月 +69,831，旧尾程偏高修正）。键漂移 7月5、8月1（同一订单，仅平台SKU合并/加后缀→`--allow-key-drift`）。
- **特殊规则工作簿（`-特殊规则`）本次未动**：按“先基础、之后再说特殊规则”。本地 `run_audit_170/audit_special_rules_170` 只产审计 xlsx，未接 GS 特殊表写回；`engine_170.apply_special_rules` 需接线到 `gs_full_replace --book 通途订单<月>-特殊规则` 才能重生成。
- **Codex 复核（2026-12-04）**：EN 12 映射回单品 PASS、SET4 清空 PASS、利润恒等 7/8/9 逐行 0 误差 PASS、9 月运费差 248.41=special_orders 两笔退款单(DY-LAPW-25883/25909)有意剔除 PASS、KS0405 整套/脚凳归零 3 个月异常组 0 PASS。
- **⚠️ 已知问题（待办，下次算 10 月处理，本次不改）——平台 `-4PCS/-2pC/-3pC/-12PCS` 后缀很可能是「真多件套件」，且通途 SKU 可能被错登记在无后缀单件 SKU 上 → 按 1 件计价少算**：
  - 7 月 `StruseryUS-111-5620978-5927407`：平台 `SUS-RBQW-Beige60-4pcs` 现挂在 `TT0031085K0063341`（单件 60 卷筒，qty=1，1件 21.24），**应为 `TT0031085K0063341-4pcs`**。
  - 9 月 `StruseryUS-112-3636171-2535408`：平台 `SUS-RBQW-DM-Grey90-4pcs`，通途 SKU 记为 `TT0031086K0063344-4pcs`，**应对应一个「套件」物料**（当前被解析成单件 `TT0031086K0063344`，qty=1，1件 30.67）。
  - 影响：两单各少算 3 件成本（≈64 / ≈92），金额小但口径错。**教训：不能用「通途发货数量」反推只发 1 件——根因是登记错；平台名带 pack 后缀不能只看 qty。**
  - 10 月重算前需：在通途/EN 建正确的 `-4pcs` 套件 SKU，或把平台 SKU 重新登记到正确套件；并复核所有「平台名带 `-4PCS/-2pC/-3pC/-12PCS` 且 qty≠pack」的行（本次已见：7 月 `KS0527-Modular Patio Sofa Sets-3PCS` qty1、`DanNB-*-3pC` qty 4/5 等；其余多数 qty==pack 正常）。
- **经验（docs/solutions，新对话必读）**：
  - `docs/solutions/workflow-issues/tongtu-pack-suffix-misregistration-not-set-bom.md`（4件套误判/SET4 回滚/件套判据）
  - `docs/solutions/workflow-issues/tongtu-tcr-final-freight-and-disabled-warehouse.md`（EN TCR 最终尾程 + 停用仓保留 + 门禁）
  - `docs/solutions/tooling-decisions/tongtool-special-rule-writeback-local-regen.md`（本地重建特殊规则-写回 105 列 + 尾程覆盖不自洽坑）
- **特殊规则-写回已按修正基础重算并写回（2026-12-04）**：3 个月 `特殊规则-写回` 用 merged(修正)+join 运营人员+1.7.0、关尾程覆盖（运费=基础=TCR）重算，105 列、readback 0；7 月特殊原始订单原本损坏(413行/166列)已修复=主表(9605×91)。透视表等其余 ws 未动（Colab 后续）。

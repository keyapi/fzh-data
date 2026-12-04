---
okf: v0.1
type: Log
title: tongtool_order_cost 变更日志
---
# 变更日志

## 2026-12-04
- **7-9月基础表按 EN「最终尾程费用」重算 + 含两仓 + 门禁 + 主表写回**：`build_raw_from_tcr.py` 把 EN TCR 最终尾程当 `物流商运费`；`FZH-DANEEY-成品仓/半成品仓`（9月才停用）在 7/8 月用「含两仓」结果级合并保留。新增门禁 R1 整套+组件重复计价(fail)/整套缺失(fail)/普通品零成本(fail)，R2 同单同SKU多行仅统计。主工作簿 7/8/9 三表 readback 0；self 9,552/10,819/6,219，运费 709,872.31/723,099.42/350,354.47。
- **SET4 误建事故已回滚**：曾把「欧式床头靠枕-花边款 4件套」误判为 4 件套件，在 EN 建 10 个 `KS0321-HLR-*-SET4-*` 并挪通途 SKU、污染主表；已把 12 个通途 SKU 挪回单品、删除 SET4 物料/BOM/属性值，主表按未打补丁输入重写（readback 0）。这是一体化单品，非套件。
- **Codex 独立复核**：EN 映射/SET4 清空/利润恒等/运费守恒(9月差248.41=两笔退款单剔除)/KS0405 归零 全部 PASS。
- **已知问题（待 10 月处理）**：平台 SKU 带 `-4PCS/-2pC/-3pC/-12PCS` 可能是真多件且通途 SKU 被错登记到无后缀单件 → 少算。点名 `SUS-RBQW-Beige60-4pcs`(应 `TT0031085K0063341-4pcs`)、`SUS-RBQW-DM-Grey90-4pcs`(应套件 `TT0031086K0063344-4pcs`)。详见 AGENT_HANDOFF。
- **特殊规则工作簿（`-特殊规则`）仍为旧数据（11-12/11-20 写），待接线 `engine_170 → gs_full_replace --book` 后重生成。**

## 2026-11-27
- **皮壳成品 BOM 缺失 → 借用补齐**：1104 BOM 有 142 个 `皮壳 + bom_fg空 + cost_fg=0` 物料（含 4 个 XER 误停用、KS0001-CMGDTH/CMM/MM/TR/HLR、KS0464）。新增 `_apply_finished_bom_borrow`：借同「品类-面料-尺寸」其它颜色 `cost_fg`（众数），整族缺 BOM 的个例走 `config/finished_bom_borrow_overrides.csv` 跨面料指定（MM-153←CMM-153=64.93、KS0464-FHXYR←MSTWB=43.228）。只改派生 `out/bom_cost_borrowed_<月>.csv`，原始 1104 BOM 不动；审计 `out/finished_bom_borrow_audit_<月>.csv` + manifest。新增 `warn` 门禁「皮壳成本=0但产品有成本」（借完为 pass）。
- **202610 借入并写回**：self 皮壳 +3,268.23、总成本 1,856,044.80→1,859,313.03、利润 −3,268.23；FBA Δ0；merged 同步 +3,268.23；三表 readback 0（self 保留 `补发费用` 167 列）。7/8/9 月**不重算**（已提交财务）。
- **静默源坑修复**：`build-order-tabs` 的 EN 明细默认曾固定找 `en_items_all_089.csv`，不带 `--en-items` 会静默用错月份 EN（10 月致 5 行组件阻断、2 单拆错，self 6236→6238）。改为优先 `en_items_all_<月>.csv`。
- **BOM 版本澄清**：`out/bom_cost_product_with_disabled.csv`(11-11 导出) = 11-04 启用物料 2,142 行（与 11-04 `latest` 0 差异）+ 11-11 补的 216 停用行 + 6 棉包 = 2,364；未用 11-18 之后版本。

## 2026-11-17
- **四个月重算**：202607-202610 全部用固定 1104 BOM（仅补 KS0050 棉包 6 行）重建；7/8/9 月 GS 三表重写（readback 0），10 月本地从 GS 源表 + EN 明细重建（self 6,236 / FBA 1,550 / merged 7,786，门禁全 pass）。
- **棉包**：7 月 1 单 +71.77；8 月 4 单 +242.54；9 月 36 个美国棉包 +2,862.32（波兰 Cotton-EU 1KG 仍 0）；10 月 78 行 +4,291.45。PP*LB 不再按配件零成本，按 KS0050 的 USNJ/USTX valuation 计。
- **分公司国外加工理论值**（二次加工×数量）：07 USNJ 774,863.19 / USTX 463,126.77 / PL 122,626.00；08 738,919.45 / 573,826.90 / 167,617.98；09 407,885.27 / 309,834.82 / 155,674.84；10 394,097.39 / 293,100.92 / 190,844.37；四个月合计 4,592,417.90。导出 `out/branch_foreign_processing_202607-202610.xlsx`。
- **对比 11/9 实际发给 ZJ 的 Excel**（不是 decomp 子集）：USNJ 三个月完全一致；USTX 差 +71.77/+698.17/+3,075.28；PL 差 −662.26/−1,303.48/−1,420.83（PL 主要是旧表把分公司发成品 valuation 计为国外二次，成品 662.26/1,303.48/1,341.65；另少量半成品/行集差）。该旧表是“可比较 FBA 子集”，差额还含棉包、单独部件纳入、特殊订单删除，不能全部归为旧算法错误。
- **修复多色皮壳共享填充**：多颜色 Cover 同一产品时，填充行只重挂成本物料（不改 product_id/不合并）；三色魔方凳 绍兴二次 +105.92(7月)/+35.31(9月)、头程 −139.50/−39.52，国外加工不变。7/9 月 GS 已重写（readback 0）。
- **脚凳/整套关系**：KS0405 整套 BOM 已含脚凳，`TT0312566K0064133-2` 作为组件时四列/头程=0（仅保留尾程），关系登记在 `config/whole_component_relations.csv`；4 个月合计少计/多计头程约 −124.18 已修正。
- **尾程刷新与 10 月写回**：202609 源表尾程 2,780 行、−86,441.94 已重导出并入 build；202607/08 无变化；202610 三表已写回（self 6,236 / FBA 1,550 / merged 7,786，readback 0；self 保留 `补发费用` 列）。7-9 月 merged 与本地对拍 Δ=0。
- **系数写回完成**：7-10 月 self/FBA/merged 共 12 张表已按 1.0/1.2/1.6 重算 `*系数` 列并写回，readback 0；7 月特殊规则 merged 同步 readback 0。self 系数口径总成本/利润：07 2,916,943.30/2,541,815.17；08 3,147,475.57/3,234,859.16；09 1,938,631.39/1,631,009.10；10 2,029,171.61/1,479,955.38。
- **实际执行系数（2026-11-17 老板/ZJ）**：USNJ 1.0 / USTX 1.2 / 波兰 1.6，写入 `二次加工成本系数`；7-10 月 3 表重算 `*系数` 列并写回；计算比例仍留档作下一轮参考。
- **分公司系数（provisional）**：ZJ 实际/理论四个月系数 USNJ 0.775581852、USTX 1.184762040、PL 1.902793322；记录 `config/branch_processing_coefficients.csv` 与 `docs/reference/branch-processing-coefficients-202607-202610.md`。仅套 `二次加工成本系数`；不带 `*系数` 列为 BOM 理论，带 `*系数` 列为校准口径。
- **财务提交表**：`out/分公司国外加工成本_202607-202610_提交财务.xlsx`（说明/月度分公司汇总/明细/对比11月9日）。
- **仍缺成本（非阻断）**：1104 BOM `cost_fg=0` 的 `TT0312566K0064133-2`（KS0530 系列）；波兰 `Cotton-EU` 1KG 棉包（补发，按 0）。另有 26 行皮壳商品目的地 valuation=0（11 行枕套/三件套皮壳有依据；15 行星球/石头/地板枕待确认交付形态），清单 `out/processing_zero_audit_pike_202607-202610.xlsx`。4,592,417.90 应标注为“1104 BOM＋棉包补充的初步理论加工成本”，含 PP 棉材料与工时装包，不是纯人工费。

## 2026-11-12
- **202607 全量重算并写回**：主工作簿 `通途订单202607` 三表 + `通途订单202607-特殊规则` 三表（特殊规则表为基础表，1.7.0 需重跑）。self 9,552 / FBA 1,653 / merged 11,205；self 总成本 2,750,957.10（+191,363.05）、利润 2,707,801.37（−190,262.07）；FBA 169,137.97（−26,291.51）/ 439,803.49；merged 2,920,095.07（+165,071.55）/ 3,147,604.86。主要差异：美中二次加工改用目的地 valuation、1104 BOM 皮壳、FBA 绍兴承接、2 个包裹尾程手工修正（−586.67）。
- **修复**：`WFUS-CS670166400_1/_2` 两个子单各自 Cover+Foam → 按子单拆成两件（不再整组阻断）；成本阻断行保留真实运费（运费守恒）。
- **美国本地成本架构（棉包 KS0050）**：产品物料不建 BOM（`cost_fg=0`）；`USNJBZCP#/USTXBZCP#KS0050-<尺寸>` BOM = PP 棉 kg × 美国采购价（USNJ 14.8 / USTX 15.0）+ 5 分钟 × 16.607 元/h；物料组 `棉包` 发货类型=成品。引擎新增例外：`成品 + cost_fg=0 + 绍兴=0 + 目的地 valuation>0 → 二次加工=valuation`（皮壳/绍兴/头程=0）。KS0050 取自现有编码空档（0029–0100 全空，无 Item/Group/BOM 引用）。
- **登记**：RR1155SN1832RS-EU-FBA→`KS0248-MH-60-FLAXGREY`、RR961SN11328RS-USFBA→`KS0001-HLR-140-BLACK`（美国 138 实际=EN 140）、RR961SN11335RS-USFBA→`KS0001-DM-194-GRASSGREEN`；棉包 PP5LB/CEN-PPCotton-5lb→`KS0050-PPM-5LB-WHITE`。`大件云仓` 第三方大件 22 行显式零成本（`third_party_warehouse`）。
- **工具**：`gs_full_replace.py` 支持 `--month` 任意月份与 `--book` 覆盖（写特殊规则工作簿）；`fetch_month_orders.py` 导出源表；`build-order-tabs` 自动应用特殊订单清单；`config/item_alias_overrides.csv` 记录本地别名补丁。

## 2026-11-11
- **新增** `scripts/fetch_month_orders.py`：把 Colab 4.1.0/4.7.1 的源表读取（`YYYY年M月订单` / `FBA订单`）落成本地 `raw_<月>.csv` / `raw_fba_<月>.csv` + manifest（行数/表头/sha256）；新增 4 个单测。补 `docs/reference/tongtool-order-pipeline.md` §0.1「GS 读写触点矩阵」，明确唯一未移植写回是 `检查运营人员-写回…`（依赖 4.9 渠道账号映射）。
- **自动化** `build-order-tabs` 默认应用 `out/special_orders_<月>.csv`（Colab 4.1.0.1）：命中即删 raw 并写回 `raw_<月>_filtered.csv`；manifest 记录删除行/单数与命中订单号；`--require-special-orders` 缺失即失败。新增 3 个单测。202609 QDY 2 单（`DY-LAPW-25909`/`25883`）删除后 self 6,219 / merged 7,488，GS 两表已同步（readback 0）。
- **特殊规则换表**：1.7.0 改读 ws `黄-特殊规则-订单改销售额成本`；旧 `Jeck特殊规则-订单改销售额成本` 只读留存。13 行混合规则按老板口径**参考值优先**（清系数），引擎打印提醒并新增 `meta["n_mixed_ref_priority"]`。
- **FBA 列对齐**：28 条 FBA 规则的 `二次加工`/`绍兴二次` 参考值对调（二次=0、绍兴承接），数值和总净额不变；Colab cell 22 同步参考值优先。
- **成本口径**：记录旧 9/3 BOM 与最新 BOM 的差异，阅读枕第 776–777 行由扣减 −77.8/件变为 +20.2/件；老板 2026-11-10 确认按现有参考值执行。详见 `docs/solutions/workflow-issues/tongtool-special-rule-ref-priority-and-bom-caliber.md`。
- **成本口径补充**：分公司发成品二次=0（202609 18 行 −1,341.65；202608 16 行 −1,303.48）；FBA 绍兴二次直接用 `cost_sxbzcp`，不再用 `sx_cost_all−cost_fg`（264 行 `sx_cost_all=0` 会低估）；最终表是 `build_tabs/1104 BOM`，`out/merged_202609.csv` 11-04 为旧表。

## 2026-11-10
- **修复/门禁** FBA shadow 加 manifest（BOM/EN/GS sha256），输入变化自动重建；`self/FBA 成本阻断=0`、`FBA shadow 已校验` 纳入失败门禁。新增 `scripts/gs_full_replace.py`（dry-run/apply）。测试 301 passed。
- **成本规则修正** 分公司发成品（USNJ/USTX/PL）目的地加工成本固定 0（PL 19 个历史遗留 valuation，如 `PLBZCP#KS0230-60=85.05`）；FBA 绍兴二次改用 `cost_sxbzcp`（含半成品包装），不再用 `sx_cost_all−cost_fg`。后者在 `cost_fg=0`、`sx_cost_all=0` 的 193 行会低估/负数；EN 报表问题已提 `keyapi/work_order_task#6`，同步侧兜底 `keyapi/tongtool_integration#24`。
- **GS 全量重跑**：202608 self 二次加工 −1,303.48、利润 +1,303.48；202609 二次加工 −1,341.65、利润 +1,341.65；最终 self 总成本 2,932,001.62 / 1,781,190.54，利润 3,450,333.10 / 1,789,358.67；readback 0。
- **定案** 定价 method 唯一依据 = **BOM 主档 `shipping_method`**；EN method 仅审计（`en_method`），仓库（主仓/退货仓/皮壳仓）不改变算法；组件后缀也按 BOM method + 后缀矩阵。两月实测仅 46/9 行 EN=皮壳/BOM=半成品，其余一致。见 `docs/reference/tongtool-order-pipeline.md`。
- **GS 全量替换（202608/202609）**：202608 self 10,870→10,819、merged 12,836→12,785、FBA 1,966 不变；订单总成本 0 差异、利润 +1,729.97；202609 self 6,246→6,221、merged 7,515→7,490，运费按快照 +304,541.93、利润 −303,265.29；两月 readback 0。
- **GS 最小修补（8/9 月 6 个写回 ws）**：只写 29 个成本/系数列，修正 `皮壳含/不含/系数` 与 method；202608 self 46 行 +1,920.04，202609 self 9 行 +370.55，FBA 只改含/不含；readback 0。明细/备份在 `out/gs_min_patch_<月>/`；历史与列用途见 `docs/research/2026-11-10-gs-cost-write-history-and-column-map.md`。
- **修复** 订单成本表成本列一致性：`皮壳含包装成本/不含/系数` 不再继承旧写回（76.961），统一=当前 `皮壳成本`（53.939）；`EN绍兴包装半成品/成品成本` 统一=当前 BOM（16.522567/36.930433）。影响 self 202608 10,601 行 / 202609 6,075 行，FBA 1,950 / 1,265 行。
- **修订** method 唯一依据 = BOM 主档 `shipping_method`（1104 BOM）；EN method 仅审计（`en_method`）；仓库（主仓/退货仓/皮壳仓）不影响算法；组件后缀也按 BOM method + 后缀矩阵。两月仅 46/9 行 EN=皮壳/BOM=半成品。新增 `self_method_warehouse_audit.csv`。
- **新增 `build-order-tabs`**：本地重建 self 166 / FBA 95 / merged 78，不再读 Colab 模板。self = raw（已删特殊订单）→ 成熟合并组 1 行 + 透传行 → BOM 四列；金额口径：组售价×财务汇率、运费=组内 `物流商运费`；FBA 按 `订单数量` 展开确定性 UUID；merged 按 78 列合同拼接并做 95↔78 对账。见 `docs/reference/build-order-tabs.md`。
- **新增脚本** `fetch_warehouse_cost_sources.py`（仓库→成本来源编码）、`build_product_attribute_master.py`（历史产品属性主数据）。
- **对拍** 202608/202609（vs 已写回 GS 的 `phase36/gs_ready`）：FBA 全 0；self/merged 成本与数量 0；202608 利润 +1,729.97（追回旧表丢的填充物销售额）；202609 运费 +304,541.93（旧表生成时尾程只补 1,344 行，现 3,969 行）→ 2026-11-10 已按更新后的快照全量替换。
- **口径变更**：`品类尺寸面料编码` 写 EN 物料号；`品类` 写 EN 物料组；旧叶子品类/部分编码走产品主数据兜底（缺失清单见 parity 报告）。

## 2026-11-09
- **调研** Colab（截至 4.8）→ 本地引擎 parity 审计：核心成本/拆单合并已移植，但本地仍依赖 Colab 生成的 166/95/78 列模板；`build-order-tabs` 是停用 Colab 的关键缺口。见 `research/2026-11-09-colab-local-parity-audit.md`。
- **新增脚本** `fetch_fx_rates.py`（GS 汇率按月导出）、`fetch_special_orders.py`（特殊订单删除清单+过滤 raw）、`check_warehouse_map.py`（raw 仓库 vs wh_map）；202608/202609 仓库映射均 0 未覆盖。
- **修复** 拆单合并成本写回五类问题：Phase36 组行匹配（拆单前公共单号/TikTok 归一化单号/单行组显示组件）、EN 原单重复组件不翻倍件数、PP棉/海绵由填充行定产品（族前缀替换兜底）、模板订单号截断、审计按“单位成本×件数”对比组总成本；8/9 月合并组自查 0/0 失败。
- **修复** EN 客户物料号登记：只写子表 `customer_items.ref_code`；8/9 月 23 个组合 SKU 全部登记（14 REST + 9 受控写入）；配套 issue `work_order_task#4` / `tongtool_integration#22`。
- **更新** `AGENT_HANDOFF.md` 新增「拆单合并成本写回」坑位；知识库新增 3 篇（workflow/conventions/tooling）。

## 2026-11-06
- **新增** `cost-engine-spec/38-en-line-identity-and-single-item-suffix.md`：EN 订单行 `erp_item_code` 行级身份；单独卖 `-COVER`/`-FOAM`/`-PPCOTTON` 按 EN `order_sync.py:2941-3003` 计价；拆单组内 Cover 让位填充行；FBA 绕过；含 202608 A/B（订单总成本 −18,040.63）。
- **修正** `AGENT_HANDOFF.md`：新增「单独卖皮壳/海绵/PP棉 ≠ 产品歧义」坑位；文档范围改为 32-38。

## 2026-11-05
- **新增 Phase 2-4.FBA 文档**：`32-phase2-bom-cost-policy.md`、`33-phase3-writeback-rehearsal.md`、`34-phase4-run-package-canary.md`、`35-phase4-fba-shadow.md` — 本地成本引擎（合并成品+BOM）、四列语义、套件/FBA、canary 旧值来源与 EN 别名登记。
- **经验沉淀**：`docs/solutions/architecture-patterns/tongtu-cost-engine-local-migration.md`、`workflow-issues/tongtu-order-universe-invalid-split-fba.md`、`integration-issues/tongtu-fba-alias-normalization-registration.md`。

## 2026-10-16
- **新增 `docs/reference/overseas-bom-labor-ppcotton-findings.md`（只读调查，财务 ZJ 需求）**：三问一次查清——
  **①工时系数 1/1/1.5 落点**：Single DocType `Manufacturing Settings` 的自定义 Table 字段 `foreign_branch_time_multipliers`（标签「分公司工时系数」）→ 子 DocType `Foreign Branch Time Multiplier.time_multiplier`；库中 `PL=1.0 / USNJ=1.0 / USTX=1.5`。
  **仅在 `work_order_task/.../utils/bom_batch_process.py` 复制时乘算**（`:242` 就地更新 / `:751` 新建，入口 `:811/:883/:904`）；**`utils/bom.py` 的 `on_submit` 自动路径不乘**。
  实证：`SXBZCP#KS0001-100` 与 USNJ/PL `time_in_mins=10.584`，USTX=`15.876`（=1.5×）。
  **②PP棉用量**：BOM 里唯一 `item_group='PP棉'` 行；国外成品 BOM 是单行（3 家各 261 张 active+default 全为 1 行 PP棉）。
  绍兴 `PPM1500-7D51-SILICONIZED-NEW`（10.00–11.00）→ 三家国外 `PPM1500-15D64-SILICONIZED-NEW`（10.80–15.00）；**用量 1:1 继承绍兴，251 对/0 例外**。
  **③7-9 月国外包装成品 BOM 缺口**（自发货订单行）：缺口 PL 161/181/172、USNJ 74/117/129、USTX 396/442/289（07/08/09）。
  去重 446 条中 **82% 是「绍兴发货方式=成品」（本无国外 BOM，非缺陷）**，**54 条皮壳是真缺口**；可被绍兴自动复制闸门放行的仅 **25 条**（`KS0018-SET7`/`KS0101-45`），**319 条绍兴 BOM 无 PP棉、102 条绍兴无 BOM**。
  - 产出：`out/overseas_bom_gap_jul_sep.csv`、`overseas_bom_gap_summary.csv`、`overseas_bom_gap_no_sx.csv`、`bom_presence.tsv` 等（`out/` gitignore）。全程只读 EN；未改 gsheet；未提交。

## 2026-10-15
- **新建 `docs/reference/cost-engine-spec/` bundle（成本口径单一事实源）**：13 个文件，把「Colab 老引擎 + Google Sheet + EN」的整套成本逻辑
  按**可查询的单一入口**整理：`01` 总览与术语（含**疑问→答案对照表**）、`02` 键与实体、`03` 数据源、**`04` 决策表（按 目的地×发货方式 → 皮壳/头程/目的地加工成本/绍兴侧加成；含 A/B1/B2/B3 取数对照）**、
  `05`/`colab-engine-cell-by-cell`（Colab 逐 cell、13 开关、17 处未启用）、`06`/`en-branching-and-warehouse-config`（**EN 39 个分流点 + `Tongtu Shipping Warehouse` 40 行配置**）、
  `06`/`deduction-and-sxbzcp-adjustments`（剔除额 + **Jack commit `533ecad` 2026-10-10**）、`07` Colab↔EN 替换进度、`08` 特例、`09` **问题登记册（A~E）**、`10` 术语表。
  - 关键结论：**4 个 BOM 类成本列里 2 个已 EN（皮壳/头程）、2 个仍是老逻辑（二次加工/绍兴二次加工）**；切换这两个 = B2（Δ +264,912）。
  - **剔除额**：只影响 报表 `绍兴包装成品成本`/`绍兴总成本`/`发成品尾程前成本` 与 订单同步 `cost_sxbzcp`/`sx_cost_all`/**FBA 仓 `sx_shipping_cost`**；
    **不影响** 皮壳成本、绍兴包装半成品成本、加工成本三列、头程、`pllc_cover`、**非 FBA 的 `sx_shipping_cost`** → **用户「半成品发货成本不受剔除额影响」的判断成立**（FBA 除外）。
  - **时点**：09-03 快照**尚未含**剔除额（Jack 10-10 提交），故 A/B2 用的是未扣版本。
- **EN「绍兴发货成本」逻辑核实（只读，subagent）**：组合规则在**订单同步**字段（`tongtool_cost_review` :2919-3013）：
  皮壳→`皮壳成本`；半成品→`皮壳+绍兴包装半成品成本`；成品→`绍兴总成本`。报表 `绍兴总成本`（:1496）两分支：成品且皮壳BOM自引用→皮壳，否则→皮壳+成品。
  **主线复核并纠正了自己的初判**：`绍兴总成本` 实为 **皮壳成本 + 绍兴包装成品成本**（**不含**半成品）——
  在 167 个「半成品成本>0」的行里 **149 行不含半成品**；先前「3255 行 = 三段相加」是**被「半成品=0 的行」撑出的假象**，不成立。
  故用户的「成品 → 皮壳+绍兴包装成品」**成立**（因总成本本就是皮壳+成品）。
  报表按价格表名区分 FBA（:1542）、同步按仓库分类区分（:2921），海外仓走非 FBA；**FBA 分支不理会发货方式与 `-COVER`/`-FOAM` 特例**。
- **老系统源表覆盖率审计（只读，subagent）**：7 月订单 332 键（美中 177）。**最严重：`测算 美中USTX二次加工成本` 缺 115/615 键（美中缺 43.5%，影响 1146 行）**——真缺行；
  次严重：头程 USTX 核算表缺 78 键，但其中 **77 个行在表内、只是 `品类尺寸面料编码` 列未回填**（可按 `品类尺寸编码`+面料 rematch，行级 2443/2446）。
  `绍兴二次加工成本`/`import皮壳成本`/`皮壳成本平均202409-202410-202411（用于通途订单202502）`/`头程运费合并` 对 7 月**0 缺失**（但为 2026-10-15 线上态，7 月后可能被人工补过）。
  1 个重量模板命名不一致（`ZLMB#KS0383-HLR- 140*50*24` vs `-140x50x24`）。缺口清单 `out/ustx_wage_sim/source_coverage_gaps.csv`（in_table=0 共 673 条）。
- **`default_material_request_type` 调查（只读，subagent）**：ERPNext 标准字段，挂在 **`Item`**（非 Item Group），Select 五值。
  实测分布 **Purchase 10,124(66.6%) / Manufacture 5,086(33.4%)**，全库只这两值；三个分公司的国外包装成品
  （`USTXBZCP#`/`USNJBZCP#`/`PLBZCP#`）**100% Purchase** —— **与「大部分是工单入库」的印象相反**。
  唯一活读取是 ERPNext 核心 Production Plan（+`work_order_task` 同义一行）；**无已装 app 写它**。
  与「绍兴发货方式」**正交、不冲突**（每个发货方式桶里两值都有）；**不能区分**三种绍兴发货情况。
  **2025 年起不再维护**（2024 M 4567>P 3176；2025 M 495<P 6198）→ 不能自证对错。详见
  `docs/reference/en-material-request-type-spec.md`。
- **PL「成品却带非零加工成本」16 个调查（只读，subagent）**：15 个启用项合计 **1463.17**（+停用 `KS0524-140` 158.53 = 1621.70）。
  **来源是 2025-02-21 建料批次的人工 `Item.valuation_rate` 残值**（`tabVersion` 留痕 `0.0→人民币NN`），**任何 docstatus 下都没有 BOM**；
  只有 `KS0524-140` 等于其自身 BOM 的 `total_cost`。**不是海绵那批**（横跨 16 条品线）。
  该值进 `波兰加工成本-PL → destination_processing_cost → 皮壳尾程前成本 pllc_cover`，**不影响绍兴总成本**；
  ⚠️ 但 `:1582-1583` 守卫在 `destination_processing_cost==0` 时会把整行 `pllc_cover` 置 0，故**按订单加权的实际差异 ≠ 1463.17**。
  皮壳侧另有 18 个同类残值 1707.801 未逐条展开。详见 `docs/reference/en-pl-finished-processing-nonzero-spec.md`。
- **KS0524 定性（用户说明）**：三角靠枕·碎海绵填充款（PP棉→海绵那批），目前只发 FBA、国外无海绵也不操作填充 → **国外加工成本应为 0**；
  其 `USTXBZCP#` 被禁用很可能与此相关。已回填 `en-shaoxing-ship-method-taxonomy-spec.md`。
- **绍兴发货方式 分类与「成品→国外加工=0」调查（只读，subagent）**：`绍兴发货方式` 不是物料组名，而是
  Item Group 自定义字段 `custom_shipment_type_to_branch`（Select：皮壳/成品/半成品），由物料代码推 KS 号再找
  `custom_model_id=KS` 的物料组读取（`bom_cost_list_v2.py:621/723/1383`）。401 个 KS 物料组：成品165/皮壳156/半成品62/空18。
  - **「成品 → 国外加工成本应为 0」在代码里未实现**；但**美中侧事实已满足**：sheet 上 `成品` **639 行、`美中加工成本, USTX` 非 0 行数 = 0**
    （`皮壳` 2760/2853 非 0、`半成品` 166/167 非 0）→ **现有 B2/B3 对成品行没有高估**。只有 **PL** 有 16 个成品非零（1621.70），是漏网。
  - **36 张「绍兴源 BOM 无 PP棉行」＝ 34 成品 + 2 皮壳**，行内容只有海绵/碎海绵 + 纸箱/袋类/扣胚等（6 张是单行自引用 = 自采形态）。
  - **无「国外加工成品 BOM」的任何证据**（只有「国外分公司BOM复制」，前缀全是「包装成品」）。
  - **三种绍兴发货情况（直接采购 / 不用加工 / 仍需加工后发成品）当前不可区分** —— 只有一个 `发货方式` 字段，「成品」是单一桶，缺「是否自采购/是否需二次加工」标记。
- **新增 B3 新工资情景**：`ustx-compare` 增加第 4 口径 B3 —— B2 基础上把美中「二次加工成本」
  按**新工资率 167.8→105** 调整（只动 `operating_cost`；`hour_rate = labour + manage`，167.8+34.24=202.04）。
  按「**9/3 快照数值**」匹配当时的 BOM（该物料可有多张 BOM，必须按 `total_cost` 值匹配，不能取当前默认，否则混入其它变量）。
  CLI 新增 `--wage-boms`（默认 `out/ustx_wage_sim/ustx_boms_all.csv`）；命中 3962/4379 行。
  **7 月美中**：A 526,225 → B2 791,137 → **B3 717,678**（ΔB2 +264,912 / ΔB3 **+191,453**）——
  工资率一项影响约 **7.3 万/月**。
- **踩坑**：首版把每个 sheet 行的 Δ **累加**到重量模板（同模板多行 → 被乘 N 倍，B3 变成 −192 万的负巨值）。
  改为「同模板 Δ 必须唯一，冲突判歧义不猜」后正常。
- **EN 美中 USTX 加工成本工资率链路逆向（只读）**：定位 `美中加工成本, USTX` 列来源 —— USTXBZCP# 物料
  「is_active=1 且 is_default=1」BOM 的 `total_cost`（无则回退 `Item.valuation_rate`）；
  `total_cost = raw + operating + scrap`（309 张 BOM 0 例外），**只有 `operating_cost` 随工资率变**。
- **167.8 定位**：存于 `Workstation` 记录 `美中USTX包装` 的 `hour_rate_labour`（同记录 `hour_rate_manage=34.24`，
  净 `hour_rate=202.04`）；**不是** 标准 `Workstation.hour_rate`，**也不是** 自定义 DocType `Hour Rate`（生产库 0 行）。
- **复制 BOM 机制**：`BOM.on_submit → auto_copy_bom_on_submit` → `utils/bom.copy_bom_with_new_item`（整张 BOM 复制，
  改价目表 + PP 棉筛选 + 工序工站/工费率改写后重算 `operating_cost`）。
- **167.8→105 复算**：净工费率 202.04→139.24；309 张 BOM，304 张受影响；`sum_delta=−7,217.3057`（等权逐 BOM）、
  仅 active+default 的 `sum_delta=−5,884.464667`。产出 `out/ustx_wage_sim/{ustx_bom_ops.csv, summary.json, build_sim.py}`。
- **文档**：`docs/reference/en-ustx-bom-wage-rate-spec.md`（完整规格 + 未证实项）。

## 2026-10-14
- **美中 USTX 三方案对比**：新增 `tongtool_order_cost/ustx_cost_compare.py` + CLI `ustx-compare`（纯离线）——
  A 现状(2CJG-SX) / B1 测算表 / B2 EN-import 重建 三口径逐行对比 + 仓库×品类×绍兴发货方式归因 + fail-closed 闸门。
  7 月美中 4,379 行：A 合计 526,225 → ΔB1 +226,629 / ΔB2 +264,912（￥加权）。
- **只读快照双冻结**：`audit_sources.SourceSpec.render_option ∈ {values, formulas}`，同一 worksheet 可分别冻结显示值与公式；
  `snapshot --with-finance` 注册 USTX 成本源（绍兴二次加工 / 测算美中USTX / import皮壳成本 / importBOMCostList）。
- **口径教训**：`测算 美中USTX二次加工成本` 的月度值是**手填、无公式** → B1(人工) 与 B2(import 重建) 在 57 个共有键上无一相等，
  **差异即结论**，不设「必须相等」阻断闸门；`import皮壳成本` 同键不同重量模板的冲突键不进索引、对应行排除（不猜值）。
- **文档**：`docs/reference/monthly-profitability-audit.md` 增 USTX 对比章节；学习正文见
  `docs/solutions/architecture-patterns/ustx-cost-caliber-comparison.md`。
- **头程口径核实（b）**：新增 `build_head_freight_index` —— 从 `EN产品BOM成本列表20260202`
  （`importBOMCostList` 的**超集**，前 25 列值完全一致）按 `绍兴发货方式` 取头程
  （半成品→半成品头程、成品→成品头程、皮壳→皮壳头程，缺则皮壳兜底，键=重量模板）。
  **结论：订单表 A 的头程本就等于该值（Colab 的 EN 覆盖层）→ Δ=0**，
  用户设想的「半成品用半成品重量」已在 A 生效。命中 4328/4379 行。
  唯一分歧点是「按皮壳重量」勾选项 —— 启用后头程再变 **−16,517**（7月，￥加权），已作为敏感度写入产出。
- **财务口径说明（c）**：新增 `docs/reference/ustx-cost-caliber-note.md` —— 给财务/业务的口径变更说明
  （A/B1/B2 差额表 + 分歧归因 + 4 项待确认：加工费口径 / 半成品包装成本 / 头程重量基准 / 工资 167.8→105）。
- **最终差额**：美中四项合计 A 526,225 → B2 791,137（ΔB2 **+264,912**，+50%）；
  主由二次加工 +225,982、绍兴二次加工 +38,930；皮壳/头程 Δ=0。

## 2026-09-18
- **月度链路 runbook**：新增 `docs/reference/monthly-tail-cost-pipeline.md`（通途导出→清表头→EN 列表入口→键值合并→GSheet in-place；含覆盖率口径与「缺尾清单」整理）。
- **口径结论**：`needs=1` 分母下，202606 通途实收尾程覆盖 **99.6%**（李惠预估补 21、0 遗漏）；202607 首轮 **75.0%** → 09-18 再导后 **87.3%**，EN 历史预估补 833，**仍缺 25**。
- **缺尾清单**（给运营/物流商核对账单）：筛选 `needs=1 且 来源∈{历史预估,通途运费}`；主战场 GLS 波兰（737 行/714 包裹）与 US-FedEx（91）；排序 `发货方式→邮寄方式→发货日期→发货时间→包裹号`，冻结首行。

## 2026-09-11
- **新增脚本**: `scripts/upload_monthly_order_sheet.py` — 月度成品 xlsx → 固定 gsheet 月度 ws（`通途订单YYYYMM` / `YYYY年M月订单`）。
  patch 模式：`duplicate_sheet`（留原索引，FBA 左侧）→ 旧 ws 归档 `弃用… <日期>` → **只覆盖变化列**（默认 `物流商运费`）→ 回读校验；
  不做 `clear()` 整表写（单请求体积上限 ~10MB，且 clear 后有空窗丢数据风险）。参考 `docs/reference/gsheet-monthly-sheet-upload.md`；Skill `gsheet-monthly-order`。
- **实践**: 202607 已按该约定上表（旧 ws → `弃用2026年7月订单 20260911`），`物流商运费` 更新为 EN 预估尾程合并值（合计 711,513.38）。
- **调研**: 新增 `docs/research/2026-09-11-gsheet-write-efficiency.md`（官方限制/配额出处 + 各写法对比）；据此脚本新增 `--in-place`（仅覆盖指定列、不复制/不归档），并对 `2026年7月订单` 实跑原地覆盖（9604 格、2 次写请求、回读一致）。
- **整表替换**: 脚本新增 `--replace-sheet`（Drive 转换 xlsx→临时 Google 表格 + `sheets.copyTo` 一次拷入 → 改名/定索引 → 删临时表；依赖新增 `google-api-python-client`）。已在临时试跑表格端到端验证通过。

## 2026-08-14
- **Google Sheet**: 本地 service account（`secrets/gsheets-service-account.json`，gitignore）+ `gsheets.py` / `remap_gsheet_sku.py`；从 Colab notebook cell 0 bootstrap。
- **SKU 改名**: 井维护新名，订单表替换旧名；`lookup_tongtool_sku.py` 用 ERP2 goodsQuery 校验。已处理 `通途订单202606-特殊规则` 与 `通途订单202606` 各 3 张 FBA 相关表。
- **文档**: research 六月尾程缺口、lessons（gray60 / Foam97）、Skill `tongtool-order-cost`。

## 2026-08-13
- **FBA 尾程**: 正数/0 仍跳过（账期已含）；参考值 < 0 时写入 FBA `运费` 作为账期差异冲减。同步更新 AGENT_HANDOFF 验证要点与 README 示例规则表（20260813）。

## 2026-08-12
- **新增模块**: 本地 1.7.0 特殊规则引擎 + 多 Sheet 审计工作簿，用于 AMZBAINAUS 六月异议穿透核对。

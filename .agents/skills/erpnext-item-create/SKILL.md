---
name: erpnext-item-create
description: >
  EN (ERPNext) 物料/变体创建。从底层值表 → 物料属性 → 模板物料 → 变体 → 配套物料(皮壳#/内胆#/重量模板#/包装#)
  的完整创建链条，含 REST API 创建、BOM 复制、客户物料号登记。
  当用户提到"物料创建"、"新建物料"、"item create"、"创建变体"、"配套物料"、"皮壳#"、
  "内胆#"、"重量模板#"、"新建多规格物料"、"物料属性"等时触发。
  不要用于采购成本(item-cost)、商品重尺(item-weight)、库存(stock-init)、图片上传(en-image-upload)。
compatibility: >
  需要 requests。通过 ERPNext REST API (erpnext.vilavi.cn) 操作，凭证在 EN_API/.env
  (PROD_ERP_API_KEY / PROD_ERP_API_SECRET)。
metadata:
  module: en_item_create
  app: key_test
  updated: 2026-08-10
---

# EN 物料/变体创建

ERPNext 物料创建完整链条：底层值表 → 物料属性 → 模板物料 → 变体 → 配套物料 → BOM → 成本列表。

## 快速启动

```bash
cd EN_API
uv run python -c "..."   # 参考 docs/solutions/conventions/erpnext-item-variant-creation-convention.md
```

## 四层结构速查

```
底层值表 (Item Attribute Value All Fabric/Color, FAB-*/CLR-*)
   └─ 物料属性 (custom_select_doctype 引用; 面料/颜色=1, 尺寸=0)
        └─ 模板物料 (has_variants=1) → 变体 (variant_of=模板)
```

## 创建链条（7 步）

1. **校验属性值** — `GET /api/resource/Item Attribute/{属性名}`，缺值先 PUT 追加 `item_attribute_values`
2. **创建面料变体** — `POST /api/resource/Item`（`variant_of`=面料模板，复制同面料其他颜色 `valuation_rate`）
3. **创建皮壳 item** — `PK#{SPU}-{面料abbr}-{尺寸}-{颜色abbr}`，`item_group=皮壳#{物料组}`
4. **创建皮壳 BOM** — 复制同尺寸变体 BOM，换面料，**operations 必须带 workstation**
5. **创建成品 BOM** — 套 `皮壳#` + `内胆#`
6. **创建成品 Item** — `variant_of`=产品模板 + `customer_items`（客户物料号）
7. **BOM 成本列表新增行** — 复制同尺寸变体行

创建 BOM 后需 PUT `{"docstatus": 1}` 提交。

## 配套物料属性规律

| 配套物料 | 属性组合 |
|---------|---------|
| 产品 | 面料+尺寸+颜色 |
| 皮壳# | 面料+尺寸+颜色（同产品）|
| 内胆# | 尺寸+内胆#面料+内胆#颜色 |
| 绍兴包装皮壳#/成品#/半成品# | 尺寸 |
| 波兰PL/美东USNJ/美中USTX包装成品# | 尺寸 |
| 重量模板# | 面料+尺寸（无颜色）|

> 不一定每个 SPU 都用全部 9 类。各 SPU 属性组合可能不同，需先查模板 attributes。

## 硬约束

### ⚠️ 属性集完整性（最高优先，创建前必查）

**产品有颜色，变体必须含颜色属性。** 绝大多数产品族属性集 = 面料+尺寸+颜色。

- 建变体前，先查目标产品族模板的 `attributes`：若产品规格含颜色但模板缺颜色属性，**必须先补颜色属性**（`POST /api/resource/Item Attribute`，引用 All Color，值带 abbr）再建变体
- **反例（教训）**：KS0013 宽边正方形枕头历史只有 面料+尺寸，建方形枕套（咖啡色）时直接建了无颜色变体 `KS0013-HLR-80` —— 错误。正确：先补 `宽边正方形枕头颜色`，再建 `KS0013-HLR-80-COFFEE`
- **极少数特例**：某些产品族确实无颜色维度（如特定款式的重量模板、包装件）；须以**产品实际规格**判断，而非机械套用
- 适用于 **EN 和 赛狐**（两边多属性体系几乎一致：属性簇→属性值→SPU下SKU组合）

### 其他约束

- **皮壳/配套 SKU 必须是模板变体**：`PK#…` 必须 `variant_of=PK#{SPU}` 且带与成品相同的 `attributes`。禁止 POST 成独立物料（2026-08-07 `PK#KS0001-CMM-153-PURPLE` 反例）。**不要 PUT `variant_of`**（set-once，`CannotChangeConstantError`）；无库存时取消 BOM → 删 Item → 按变体重建。脚本 `missing_products/fix_missing_cover_variants.py`；审计见 `docs/solutions/conventions/erpnext-product-cover-variant-pairing.md`
- **一键创建配套物料及变体**：复制成品模板**已有变体**，不是属性值笛卡尔积。cover-only 皮壳不要据此去补成品
- **item_code 必须用 abbr**（不用中文属性值）：`{模板}-{面料abbr}-{尺寸abbr}-{颜色abbr}`。颜色段用 `LIGHTGREY1` 不用 `浅灰1号`。REST 不能改 item_code，需 SSH `frappe.rename_doc`
- 属性值必须先存在，否则创建变体报错
- **加属性值必须带 abbr**（ERPNext Server Script 校验 `abbr.lower()`，不带报 500）
- 客户码全局唯一（一个客户物料号只能挂一个物料；移动时先移除旧的）
- **三方主线登记目标**：完整通途 SKU（含 `-Cover`/`-Foam`）必须登记到 `KS` 产品成品变体；`PK#`/`HM1510` 不能替代。三方审计与补齐使用 `.agents/skills/missing-products/SKILL.md`
- BOM operations 必须带 `workstation`/`workstation_type`，否则 417
- `stock_uom`：面料用 `米`，成品/皮壳/内胆用 `个`（不是 `Nos`）
- URL 含中文/`#` 需 URL 编码
- 生产服务器 SSH 不可达（IP 白名单），改从 REST API 操作（2026-10-08 实测更正：`~/.ssh/config` 别名 `阿里云-FZH-ERPNext-frappe` 可直连；不通时再回退 REST）
- **别给布局类字段勾 `in_list_view`**（Section Break/Column Break/Tab Break/HTML/Table/Table MultiSelect/Button/Image/Fold/Heading；子表只豁免 Button/HTML）：勾上之后该 doctype 的**任何**元数据写入（Custom Field / Property Setter / DocType / Customize Form）都会被 `check_in_list_view` 挡下报 `'In List View' not allowed for type ... in row N`——包括别人登录时跑的 `on_session_creation` 钩子，表现成全站「登录即弹窗」。检测/修复（含为什么不能走正常保存）见 `docs/solutions/integration-issues/layout-field-in-list-view-breaks-metadata-writes.md`
- 一键生成按钮：模板物料页「一键创建配套物料及变体」→ `key_test.add_item_semi.create_supporting_items_and_variants`（角色 Item Supporting Material Manager/System Manager）—— **该函数不自动加颜色属性值，需手动补**；复制已有成品变体，不是属性笛卡尔积

## 赛狐侧（属性管理）

- 赛狐多属性体系与 EN 一致：属性簇 → 属性值 → SPU 下 SKU 组合
- **赛狐 OpenAPI 无「创建属性簇/属性值」端点**，需在赛狐 UI 用 **Excel 导入**新增属性
- 属性建好后，可通过 API 调 `POST /api/commodity/pageList.json` 创建 SKU

## 详细文档

参见 `docs/solutions/conventions/erpnext-item-variant-creation-convention.md`（含 API payload 示例、命名规律、已知坑）。

- 销售订单「配套物料」按钮（按尺寸给皮壳 `PK#` 行补内胆 `ND#`；BOM 成本价；幂等；明确保存回执）：`docs/solutions/workflow-issues/en-sales-order-companion-button-to-app.md`

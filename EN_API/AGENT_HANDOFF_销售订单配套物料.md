# EN_API — 销售订单「配套物料」按钮（手交）

> 人读背景与产品口径见 `docs/solutions/workflow-issues/en-sales-order-companion-button-to-app.md`。

## 一句话
销售订单子表按钮「为所有行增加配套物料」现由 **app** 提供（`key_test/public/js/sales_order.js` 末尾追加块），旧 DB Client Script「销售订单 子表 items 所有行 增加配套物料20241030」已 **enabled=0**。按尺寸为每个皮壳(`PK#`)行在其正下方补一个内胆(`ND#`)，**BOM 成本价**、幂等、交期跟随、缺配套告警、异常不保存、明确保存回执。

## 关键事实
- 匹配：`key_test.item_utils.get_supporting_item` 按 `item_group(半成品子树)` + 「尺寸」属性 → `内胆#<组>`（可 `custom_replaced_by_other_item_group` 换组）；不读客户码；同尺寸通常只有一个白内胆（`…-CYF-WHITE`）。
- 价格：`Item.valuation_rate`（= BOM total_cost，见 `key_test/bom_cost_synchronizer.py`）。
- 旧缺陷：异步未完成就 `save()` + `clear_cache()` 重载 → 丢行；无幂等。
- 上传 Excel：`read_excel_file` 不自动加内胆；保持“上传 Excel → 点配套按钮”两步。

## 部署位置
- 测试机 app 文件：`/home/frappe/frappe-bench/apps/key_test/key_test/public/js/sales_order.js`（追加块，标记 `APP-COMPANION-SALES-ORDER-V3`）。
- 生产：仓库 `keyapi/key_test` 的 **main**（`git pull main`）；旧 DB 脚本在生产已 enabled=0。

## 产物（本仓库）
- `EN_API/so_item_special_mark/improved_companion_button.js`（v3.5 源码）
- `SAVE_CALLBACK_NOTE.md`、`REVIEW_companion_v2/v2_response/v3/v3_2.md`（评审）
- `EVAL_upload_excel_in_app.md`（上传 Excel 迁 app 评估 + 2026-12-04 实测：117 行→116 PK + 1 未登记 `TT0031186K0063918`；错误/空结果已改为“先校验再清表”）

## 坑
- 测试库若缺对应 BOM，UI 保存会被拦“找不到行…物料清单号…”；需先同步 BOM。
- 改 app JS 后要 `clear-cache`+刷新；停 DB 脚本是数据改动（单独 SQL）。
- 别把 ai-chat/demand PoC 并入 main（仅测试）。

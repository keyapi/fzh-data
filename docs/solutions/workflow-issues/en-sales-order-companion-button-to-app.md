---
okf: v0.1
type: Reference
title: EN 销售订单「配套物料」按钮：从 DB Client Script 迁入 app 的正确实现与坑
date: 2026-12-04
category: workflow-issues
module: en_api
problem_type: workflow_issue
component: tooling
severity: high
applies_when:
  - "修改 EN 销售订单子表『为所有行增加配套物料』按钮，或类似的『批量给子表补行』客户端脚本"
  - "排查销售订单里皮壳(PK#)与配套内胆(ND#)数量对不上（如 300 皮壳只有 250 内胆）"
  - "把 ERPNext 的 DB Client Script 迁进 key_test app 的 public/js 并停用旧脚本"
tags: [erpnext, sales-order, key_test, client-script, companion-material, bom-cost, idempotent]
---

# EN 销售订单「配套物料」按钮：从 DB Client Script 迁入 app 的正确实现与坑

## Context

销售订单(SO)里皮壳行 `item_code` 形如 `PK#<SPU>-<面料>-<尺寸>-<颜色>`；对应配套内胆 `ND#<SPU>-<尺寸>-CYF-WHITE` 需通过子表自定义按钮「为所有行增加配套物料」补齐。旧实现是生产库中一条 **DB Client Script**（后经手，enabled=1），由同事早年手写；一次近期大单（约 233 行 / 117 皮壳）出现“皮壳 300、配套内胆只有 250”，定位到该脚本。

## Guidance

### 1. 匹配规则（key_test.item_utils.get_supporting_item）
取皮壳 `item_group`（须属「半成品」后代）→ 目标组 `内胆#<组去前缀>`（可经 `Item Group.custom_replaced_by_other_item_group` 换组，如 `内胆#三角靠枕无扣→内胆#三角靠枕`）→ 在该组找 **启用、非模板、且「尺寸」属性值相同** 的 Item。**不读客户码**。内胆与颜色/面料无关、只看尺寸，所以同尺寸通常只有 1 个白色春亚纺内胆（`…-CYF-WHITE`）；“多候选”只在某尺寸组里出现两个同尺寸内胆时才发生（实测某大单 117 皮壳 **0 条多候选**）。

### 2. 旧脚本缺陷（250/300 的根因）
循环里对每行发异步 `get_supporting_item` / `get_value(Item)` / `add_child`，**不等回调完成就 `frm.save()`，随后 `clear_cache()` 重载页面** → 未保存的配套行被重载丢弃（内存里加上了、落库时没有）。且**无幂等**（重复点会重复加）、**缺配套静默跳过**（后端返回空对象，前端当 truthy、循环 0 次）。重负载下更易只存下部分。

### 3. 正确实现（v3.5）
- **等全部异步**：把 `frappe.call` 包成 Promise，`Promise.all` 解析完再操作。**请求异常**(网络/报错) → 不保存并列出失败行；**查无配套**仅告警、不阻断（有的皮壳本就不需要内胆，或内胆已被禁用）。
- **逐行插入**：每个 `PK#` 行正下方插入其内胆（源码按 idx 倒序处理并下移后续行，最后按 idx 排序），便于人工比对。
- **幂等**：按“目标合计(皮壳 qty×系数) − 已有合计”只补差额；重复点不重复；已多于目标只告警不删。
- **交期跟随**：内胆 `delivery_date` = 对应皮壳行交期（生产确有皮壳行交期≠表头的情况）。
- **价格 = BOM 成本**：不取售价表，用 `Item.valuation_rate`。依据 `key_test/bom_cost_synchronizer.sync_bom_cost_to_item` 里 `item_doc.valuation_rate = doc.total_cost`，即“物料成本价”= BOM 总成本。零/缺值成本要**显式告警**（仍按 0 写入但提示人工核对）。
- **明确保存回执**：不靠脏状态猜。用 `frm.save('Save', cb, null, on_error)` 并临时拦截 `frappe.desk.form.save.savedocs` 的 error/callback/jqXHR.fail。**Frappe 的 417 错误回调传的是“已解析的响应体”而非 XHR**——取真实原因要读 `_server_messages`/`exception`，不能只看 `r.status`（否则把“服务器拒绝”误判为“未确认”）。`__unsaved` 轮询只做兜底；`finally` 必解冻；区分“校验拦截(没发出 savedocs)”与“服务器失败”。

### 4. 迁入 app
追加到**已注册**的 `key_test/public/js/sales_order.js`（`hooks.py` 的 `doctype_js` 已注册 → 无需改 hooks/重启），JS 改后 `bench clear-cache` + 浏览器刷新即可；同时 **停用旧 DB Client Script**（enabled=0），否则出现双按钮。上传 Excel 那条路也已在 app JS 且其 DB 脚本停用，保持“先上传 Excel → 再点配套按钮”两步走，**不要改成导入时自动加内胆**。

## Why This Matters
配套缺失 → 内胆少生产 → 成品短交付；价格口径错 → 订单成本/金额错；静默丢行在数百行单上极难发现。旧实现恰好在重负载时不可靠。

## When to Apply
- 改该按钮或任何“循环异步 + 批量给子表 add_child + save”的客户端脚本（先确保 await 全部、幂等、明确保存回执）。
- SO 内胆数量对不上时优先查此脚本时序与 BOM 成本同步。
- 测试/生产主数据需对齐：至少 Items + 对应 BOM（测试库缺 BOM 会让 UI 保存被服务端校验拦下）。

## Examples
- 幂等核心：`need[code] = max(0, expectedTotal[code] - existingTotal[code])`，按皮壳行逐个补达目标。
- 明确回执：拦截 `savedocs` 的 error，从 `_server_messages` 取“找不到行…物料清单号…”类真实原因。
- 实测（测试站复刻生产真实大单）：104 皮壳 → 208 行 / 内胆 6503 件、约 12s、落库成功、二次点击幂等；模拟生产 250（6 皮壳+5 内胆）→ 点一次只补 1 行 50 → 300。生产冒烟（临时草稿单，验证后删除）同样通过。

## Related
- 配套物料属性与创建：`.agents/skills/erpnext-item-create/SKILL.md`、`docs/solutions/conventions/erpnext-product-cover-variant-pairing.md`
- 本模块产物与评审：`EN_API/so_item_special_mark/`（`improved_companion_button.js`、`SAVE_CALLBACK_NOTE.md`、`REVIEW_companion_v2…v3_2.md`）
- 交接：`EN_API/AGENT_HANDOFF_销售订单配套物料.md`
- Orca worker 派发与 key_test 发布分支：`docs/solutions/developer-experience/orca-worker-dispatch-and-keytest-branch-drift.md`

---
type: Research
title: 销售订单上传 Excel 迁入 app 的只读评估
date: 2026-12-04
---

# 结论

上传 Excel 的主体逻辑已经进 app，测试和生产的旧 DB Client Script 均为 `enabled=0`，但不能认为迁移已完整验收：错误返回会导致前端清空已有明细后发生 JavaScript 错误，且尚未做本次端到端验证。保持“上传 Excel，再手动点击配套按钮”两步，不在上传时自动加内胆。

## 现场证据及范围

- 只读检查日期 2026-12-04；站点目录均为 `sites/erpnext.vilavi.cn`，测试通过 `sh-erpnext-test-frappe`，生产通过 `阿里云-FZH-ERPNext-frappe`。没有改服务器或订单。
- 两站 `hooks.py:54` 均映射 `Sales Order` 到 `public/js/sales_order.js`；文件均有上传按钮、`read_excel_file` 和无扣校验。生产 app 是 `main`，HEAD `f28cd80cbbea07c15f498ee2b5ec70d180623c21`，相关三个文件无本地修改。
- 测试 app 当前是 `feature/ai-chat-spike`，HEAD `eef0adf7306244797d077cd57f6dbc5c1ee74158`，`sales_order.js` 有未提交修改；本地 `main` 的文件开头也有上传逻辑。故测试现场不能称为 main 工作树，且 hooks 在运行进程实际生效与浏览器缓存未在本次验证。
- 两站精确记录「销售订单 子表 items 上传Excel  客户物料编号 转为 物料编号」均 `enabled=0`；两站 DB 正文换行归一后的 SHA-256 相同：`26f69559dc6d3527e1aa185aac328583450adba50a593a09a12c9c4ba1d89e50`。逐行比较 app 上传块与 DB 正文：除注释、空白以外，实质差异为 app 增加 `customer` / `customer_name`；比较中 app 文件含后续其他功能，旧稿末尾的历史注释不影响执行。仓库 README 为历史部署记录，不能替代现场状态。

## 等价性与缺口

| 项目 | 现场 app / 旧 DB 对照 |
| --- | --- |
| 按钮与调用 | 两者均在草稿显示按钮，读取 `custom_attach_file_customer_item_code`，调用 `key_test.item_utils.read_excel_file`。 |
| 客户参数 / FBA | 旧 DB 仅传 `file_url`；app 还传 `customer`、`customer_name`。两站后端签名接收这三个参数；客户或客户名称含 FBA 才允许碎海绵前缀。app 的增加是必要改进。 |
| `custom_fba_sku`、`type_of_manufacturing` | 两者均从返回行写入；后端分别读取可选 `FBA SKU`、`生产类型`（不存在时才回退 `生产方式`），自制/委外/物料需求映射为 In House/Subcontract/Material Request。两列同时存在而前者为空时不会回退。 |
| 碎海绵 | 后端按 `Item Customer Detail.ref_code` 取 `special_mark`，FBA 且值为碎海绵且命中 Item 时，description 和通途名称加前缀；截短重试命中也加，未命中占位不加。旧 DB 未传客户上下文，按其现存正文调用时 FBA 条件无法成立。 |
| 清表和加行 | 两者均在 `response.message` 为真后先 `clear_table('items')` 再逐行加；逐行传客户码、物料、名称、单位、成本价、数量、标签、描述、交期、FBA SKU、生产方式和通途名称。重复客户码不会去重；原有行被替换。 |
| 无扣 | 两者均在加行后异步取目标及后代物料组，检查通途名称与系统名称的“无扣”是否一致并提示、标橙；属于提醒，不阻止保存。需实测子表 `item_group` 已正确填充。 |
| 错误 / 空结果 | 两者均只检查 truthy：后端读取循环内异常返回 `{error: ...}` 并记录 `File Read Error`，该对象 truthy，前端先清表，再因没有 `forEach` 抛错；空数组也 truthy，会清表并提示成功。无单独网络错误处理。`get_absolute_path` 在 try 之前，路径错误可直接 RPC 异常。 |
| 两步走 | 上传后端只查客户码及可选 `PK#` 皮壳，返回每条 Excel 行对应的一条命中或占位，不调用增加内胆功能。配套按钮需另行人工点击。 |

后端先按客户码查 Item Customer Detail 的 parent；`是否皮壳=皮壳` 时在其前加 `PK#`，未找到 Item 尝试去掉编码最后一个 `-` 段再查；仍无结果保留空物料占位及原因。客户码未登记时，皮壳分支可能拼出 `PK#None`，最终仍保留“没找到皮壳物料”占位；匹配本身不是按订单客户过滤，重复客户码应先人工核对。`rate` 来自 Item 的 `valuation_rate`。

## 收尾方案（未执行）

1. 不需再复制旧脚本主体；在 app 上传回调中先验证响应，只有非空数组才清表并写入。错误对象、空数组、RPC 失败都保留原 items，提示后端原因；不加配套调用。示意：

```js
callback: function (r) {
    const rows = r && r.message;
    if (!Array.isArray(rows)) {
        frappe.msgprint({title: __('Excel 读取失败'), indicator: 'red',
            message: frappe.utils.escape_html(String((rows && rows.error) || __('请查看服务器错误')))});
        return;
    }
    if (!rows.length) { frappe.msgprint(__('Excel 没有数据行，原明细未更改')); return; }
    // 保留现有 clear_table、逐行映射、refresh_field 和无扣校验。
},
error: function () { frappe.msgprint(__('Excel 请求失败，原明细未更改，请查看错误详情')); }
```

实施时核实当前 Frappe 版本的转义 API；转义错误文本避免把服务端错误当 HTML。对于写行途中异常造成部分明细，还应先验证每个返回元素为对象，再考虑备份并恢复原表。验证通过后遵循 app 仓库正常分支、部署和缓存刷新流程；本次未部署。
2. 现有两站旧脚本已为 0，保持停用即可，无需再次写入。部署时回读该记录及 `getdoctype` 的 `__js` / `__custom_js`，确认 app 生效且旧脚本没有参与；若将来发现 enabled=1，再按变更流程停用并回读。
3. 将错误对象、空表、网络异常和正常行作为验收案例；保留上传与配套的独立操作。额外核查无扣校验执行时 `item_group` 的异步填充，若为空则先可靠取值再校验。

## 测试站端到端步骤（方案，尚未执行）

1. 在测试站选测试客户、草稿订单和已知测试物料，先记录原明细；不要使用生产站下单。准备一个已登记的客户码，其 parent 有对应 `PK#` Item，且有已知 `special_mark=碎海绵`；另外准备一个未登记客户码。用测试站只读查询确认数据，不猜测真实编码。FBA 客户名或客户编号包含 `FBA`，再准备普通客户作对照。
2. Excel 第一行列名必须精确为 `通途SKU`、`数量`、`标签组合`、`出货日期`；可选 `是否皮壳`、`FBA SKU`、`生产类型`（或 `生产方式`）、`物料名称`。用 Excel 新建 `.xlsx`：第 2 行填写已登记码、数量 2、标签（可空）、有效日期、是否皮壳填 `皮壳`、FBA SKU 自定测试值、生产类型 `自制`、物料名称填测试名称；第 3 行填未登记码、数量 1、有效日期、皮壳留空。保存后上传到订单附件字段，再点击表头上传按钮。
3. 预期原明细被替换为 2 行：第 1 行为对应 `PK#`、数量 2、FBA SKU 原值、生产方式 `In House`，日期、标签、名称与后端返回一致；FBA 且该客户码标碎海绵时 description 和通途名称均以 `碎海绵 ` 开头。第 2 行保留客户码及数量但 item_code 为空，description 为“通途SKU未登记或者登记错误”，不加碎海绵。普通客户重复测试时两字段不加碎海绵。实际 Item 缺失或截短命中需按现场数据调整预期，不把占位当成功匹配。
4. 在目标物料组选择名称是否含“无扣”不一致的样本，确认提示及行高亮；另测一致和非目标组不提示。上传后先统计物料及行数，确认没有新增 ND# 内胆；再独立点击配套按钮，核对其处理结果。上传本身不会自动保存，是否保存以表单状态为准；配套按钮的保存行为另行观察。
5. 用缺 `数量` 的文件、空数据文件及失效附件分别测试。浏览器开发者工具 Network 查看 `read_excel_file` 响应 `message.error`、HTTP 状态及 Console；测试站 Error Log 查看 `File Read Error`。当前版本的错误对象会先清表并报 `forEach` 错，空数组会清表并报成功；只在可丢弃草稿测试，修复后应看到清晰错误且原表保留。路径解析异常可能不进入 `File Read Error`，以 RPC 错误和服务日志为准。
6. 验证页面实际加载 app `__js`、旧脚本不在 `__custom_js`，必要时按部署流程清服务端和浏览器 DocType 缓存后复验；测试环境不执行这些变更，除非后续安排实施。


## 实测（2026-12-04，生产，用某客户原始大 Excel）

- 对生产该 Excel 调 `read_excel_file`：**117 行 → 116 行解析为 `PK#…`，1 行未登记**：客户码 `TT0031186K0063918`（皮壳、qty 50，占位描述“没找到皮壳物料”）。
- 在临时草稿单上实测“上传 Excel”按钮：结果一致（116 PK + 1 占位），提示“已成功添加项目到子表”，**未自动加内胆**（两步走保持）；临时单已删除。
- 结论：该客户码未在 `Item Customer Detail.ref_code` 登记（或登记错误/被禁用），按惯例登记到对应 SKU 后重传即可命中；占位行不会清空其它行、也不加内胆。

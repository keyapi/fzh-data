---
type: Research
title: 自建 EN 内嵌 AI 聊天（复用 FAC SPA + 公司 DeepSeek）— spike 方案与独立评审
description: 不订阅 FAC Cloud 的前提下，复用 FAC 聊天前端、换成自己的路由与 DeepSeek + FAC 工具；含源码接缝、A/B/C/D 取舍、Codex 独立评审、分阶段 PoC 与验收标准
tags: [fac, erpnext, mcp, deepseek, chat, self-host, agpl, spike]
timestamp: 2026-12-03
---

# 自建 EN 内嵌 AI 聊天 — spike 方案

> 2026-12-03。前置结论见 [FAC MCP 部署与使用指南](../fac-mcp-setup.md) 与
> [FAC Chat /copilot 404 记录](../solutions/integration-issues/fac-chat-copilot-404-node-build.md)。
> 本文只记录方案与验证计划，**不改 FAC app**；PoC 仅限测试站。

## 1. 目标与边界

- 目标：在 ERPNext 里提供一个自托管聊天入口（不再用付费的 FAC Cloud），**尽量复用 FAC 的 Vue SPA**（会话列表、流式消息、工具卡片），后端换成公司 new-api 网关的 DeepSeek + FAC 工具。
- 不改 `frappe_assistant_core` 源码；扩展放自有 app（`key_test`），保证 FAC 可正常升级。
- 首期只做**只读**查询；写操作、附件、RAG、计费/订阅类功能不做。
- 前端在本地/CI 用 Node ≥ 22.12 构建，产物静态投放；**不在服务器装 Node、不跑 bench build**。
- PoC 只在测试站（`ensh.vilavi.cn`）验证，生产不动。

## 2. 已确认的源码接缝

| 层 | 位置 | 事实 |
|---|---|---|
| 前端 SPA | `frappe_assistant_core/chat/frontend`（Vue3 + Vite） | 调本站 `/api/method/frappe_assistant_core.chat.api.*`；流事件在 `src/composables/useStreaming.js` 消费 |
| 站点中继 | `chat/api/chat/relay.py` | 用 `client.stream_chat(...)` 拉 AR 的 SSE，再经 Socket.IO 发给 SPA；`_normalize_ar_event` 在 `relay.py:553` |
| 云端客户端 | `chat/fac_cloud_client.py:88-134` | `get_fac_cloud_client()` 要求 `FAC Chat Settings.registration_status == "Registered"` 且有可解密的 `tenant_id` / `tenant_secret` |
| 用户注册/工具绑定 | `chat/api/auth.py:601-707` | 向 AR 注册用户，并把本站 MCP endpoint + per-user OAuth token 注册给 AR |
| 工具执行 | `mcp/server.py`（`tools/list`/`tools/call`） | 工具实际在**站点侧**执行；AR 通过上述 MCP endpoint 回调 |
| 会话持久化 | `chat/doctype/fac_chat_conversation`、`fac_chat_message` | 可在不改 FAC 的前提下由自有 app 按权限读写（PoC 可复用） |

结论：**A 方案（只把 `fac_cloud_url` 指到本地服务）不是“换个地址”**——AR 的注册、租户密钥、邮箱验证、用户/席位、模型列表、计费等多组接口都在调用链里（Codex 也独立确认这一点）。

## 3. 方案对比（含 Codex 独立评审）

由 Orca 启动的 Codex worker（只读）复核源码后给出结论；人日为含前端构建、鉴权、测试的 PoC 粗估：

| 方案 | 做法 | 工量 | 判断 |
|---|---|---|---|
| **B（推荐）** | 在 `key_test` 新增自有鉴权与聊天端点；分叉/复制 FAC SPA，去掉云端专属页，指到新端点 | **8–15 人日** | 隔离好、FAC 可升级；复用 UI 与流式体验 |
| A | 自建 AR 兼容服务，`site_config.fac_cloud_url` 指过去，FAC 全链路原样复用 | 15–30 | 需模拟注册/租户密钥/邮箱验证/用户席位/模型/计费与 HMAC-SSE；接口面大 |
| C | 只复用 SPA 的 UI 组件，重写最小后端 | 15–25 | 复用度低于 B，工作量反而更高 |
| D | Open WebUI/LibreChat + FAC MCP | 最快 | 不是 EN 内嵌体验，仅作备选 |

**选定 B**。理由：鉴权直接用 Frappe 会话/CSRF（不用伪造 AR 的租户与 OAuth 生命周期），工具仍走 FAC 现有权限体系，升级 FAC 不冲突。

## 4. B 方案的架构要点

```
浏览器 /ai-chat（key_test 自有路由）
  └─ 复用 FAC SPA（构建产物，去云端专属功能）
      └─ POST /api/method/key_test.ai_chat.send   （Frappe 会话 + CSRF）
          ├─ 读历史（FAC Chat Conversation/Message 或自有表）
          ├─ 调 DeepSeek（api.vilavi.cn，OpenAI 兼容，tool calling）
          ├─ 工具循环：FAC MCP tools/list → tools/call（以当前用户身份）
          └─ Socket.IO 发事件：stream_start / stream_chunk / tool_call_start /
             tool_call_result / stream_complete / stream_error / stream_aborted
```

- **事件最小集**（对齐 `relay.py` 与 `useStreaming.js`）：`start(message_id, model_id)`、`chunk(content)`、`tool_start(tool_id, tool_name, input)`、`tool_result(tool_id, tool_name, result, status, duration_ms)`、`complete(full_response, model, tokens_used)`、`error(error, error_code)`；停止需 `stream_aborted`；Socket 载荷带 `session_id`、`message_id`。`sources`、`heartbeat` 可按需补。
- **工具调用**：优先以当前用户 OAuth 调本站 FAC MCP 的 `tools/list` / `tools/call`，把 `inputSchema` 转成 OpenAI function schema，流式累积参数、按 `tool_call_id` 回填结果；设工具数量、超时与轮次上限。**不要直接 import 工具注册表绕过用户上下文与确认**（`mcp/server.py:155-170, 230-238, 322-378`）。
- **只读优先**：首期只放开查询/报表类工具；写操作、确认流（HITL）、附件、计费全部隐藏或拒绝。
- **前端**：从 FAC `chat/frontend` 分叉，保留聊天/会话/流式组件，移除 onboarding、订阅、计费、Raven 等云专属页；API 基址指向 `key_test`；本地 Node 22 构建后拷贝静态资源到 `key_test/public`。
- **持久化**：PoC 复用 `FAC Chat Conversation/Message`（按当前用户权限读写），减少新表；若 FAC 升级改 schema，再迁移到 key_test 自有 doctype。

## 5. 风险与最小验证实验（测试站当天可做）

| # | 风险 | 最小实验 | 通过标准 |
|---|---|---|---|
| 1 | SPA 与后端的隐性耦合（构建、启动 API、CSRF/Socket） | 隔离环境构建 SPA，挂到测试站一个空路由，喂一条假流 | 页面能渲染并显示一条流式假消息 |
| 2 | 权限边界（工具越权） | 用两个权限不同的测试用户调同一只读工具（如 `list_documents`） | 各自只看到自己可见的数据；越权请求被拒 |
| 3 | 流/工具循环（断线、取消、恢复） | 接公司网关 DeepSeek 跑一轮真实工具调用，中途取消并重载历史 | 工具结果正确、取消无挂起状态、历史可重载 |

## 6. 分阶段 PoC（建议）

1. **Slice 0（0.5–1 天）**：分叉 SPA、本地构建、`/ai-chat` 静态壳 + 假流。
2. **Slice 1（1–2 天）**：`key_test.ai_chat` 会话/发送端点，DeepSeek 纯文本流式，Socket 事件。
3. **Slice 2（1–2 天）**：只读工具循环（MCP tools/list + tools/call），双用户权限测试。
4. **Slice 3（1–2 天）**：历史重载、取消/中断、错误展示；补最小测试。
5. 后续再评估写操作、附件、确认流与 RAG。

**第一阶段通过标准**：测试站两个用户数据隔离；只读查询真实返回；流式显示正常；刷新可重载历史；异常/停止不留下挂起状态。

## 7. 许可证（AGPL-3.0）

- FAC 为 AGPL-3.0。第 13 条：**通过网络与修改版交互的用户**有权获得对应源码；内部员工也是“用户”，不需要向公众开放，但要能拿到修改后的源码。
- 分叉/拷贝前端与后端代码时要保留版权与许可声明；浏览器分发的静态资源可能还涉及第 4–6 条（源码提供方式），上线前单独核对。
- A 方案（不改代码、只换远端）在许可上更轻，但“独立服务是否构成衍生作品”需具体法律判断；B 方案按 AGPL 履约更直接。

## 8. 待决策

- 是否批准按 B 方案在**测试站**做 Slice 0–1（约 1–3 天）？
- PoC 期间是否需要保留 FAC 原有 `/copilot`（当前 404）不动：是，完全独立路由。

> 参考：[AGPL-3.0 全文](https://www.gnu.org/licenses/agpl-3.0.html)、
> [FAC 上游](https://github.com/buildswithpaul/Frappe_Assistant_Core)。

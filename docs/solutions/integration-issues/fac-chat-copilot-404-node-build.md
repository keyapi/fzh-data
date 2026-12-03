---
okf: v0.1
type: Reference
title: FAC Chat 横幅点开关后 /copilot 404 —— Node 版本不足 + FAC Cloud 付费边界
date: 2026-12-03
category: integration-issues
module: EN_API
problem_type: integration_issue
component: erpnext_integration
severity: medium
root_cause: missing_build_artifact
resolution_type: documentation_update
applies_when:
  - "ERPNext 安装或升级 frappe_assistant_core 后，Desk 出现 FAC Chat 横幅"
  - "点 Switch on FAC Chat 后 /copilot 显示页面不存在"
  - "评估 FAC 能否用自带 DeepSeek / OpenAI Key 做 EN 内聊天"
symptoms:
  - "Desk 横幅 FAC Chat is installed；点击 Switch on FAC Chat 后 /copilot 返回 404（未找到）"
  - "FAC Admin 页面的 Open chat 同样 404"
  - "Desk 页面右下角没有出现 FAC 浮动聊天窗"
tags: [fac, erpnext, mcp, copilot, node, saas, build, oauth]
---

# FAC Chat 横幅点开关后 /copilot 404 —— Node 版本不足 + FAC Cloud 付费边界

## 一句话

FAC 3.x 的 EN 内网页聊天（`/copilot` + Desk 浮动窗）是 **FAC Cloud 付费 SaaS**；它还需要在服务器上本地构建前端，而两台 EN 服务器只有 Node 18.19（要求 ≥ 22.12），构建产物从未生成。免费路径是 FAC MCP，不是这个聊天 UI。

---

## 症状

- 测试 `ensh.vilavi.cn`、生产 `erpnext.vilavi.cn` 安装 FAC（`frappe_assistant_core` 3.4.1）后，Desk 顶部出现横幅：
  > FAC Chat is installed — ask questions about your ERPNext data in plain words.
- 点横幅里的 **Switch on FAC Chat**，页面跳到 `/copilot`，显示"未找到 / 404"。
- FAC Admin（`/app/fac-admin`）里的 **Open chat** 同样 404。
- Desk 右下角没有出现 FAC 浮动聊天窗。

## 环境（2026-12-03 实测）

| 项目 | 测试 | 生产 |
|------|------|------|
| FAC 版本 | 3.4.1（commit `635f7d30`） | 同左 |
| `Assistant Core Settings.enable_fac_chat` | 1 | 1 |
| `FAC Chat Settings.registration_status` | 空（未注册订阅） | 空 |
| 服务器 Node | v18.19.0（`/usr/local/lib/nodejs/v18.19.0`，不在 PATH） | 同左 |

## 根因链

1. 横幅脚本 `frappe_assistant_core/public/js/chat_banner.js` 点击后：
   - `POST .../chat.api.toggle_chat {enabled:1}`（把 gate 置 1）
   - `window.location.href = "/copilot"`
2. `/copilot` 的路由规则存在（`hooks.py` 的 `website_route_rules`），`www/copilot.py` 在 gate 关闭时才会主动 404；本次 gate=1 仍 404，说明问题不在开关。
3. 真正原因：**SPA 构建产物缺失**——
   - `frappe_assistant_core/www/copilot.html`
   - `frappe_assistant_core/public/chat/spa/`
   - `frappe_assistant_core/public/chat/widget-app/`（浮动窗依赖 `.vite/manifest.json`，缺失时 `extend_bootinfo` 静默跳过）
4. 构建产物为何缺失：FAC Chat UI 必须在本机用 Vite 构建，要求 **Node ≥ 22.12**（上游 README 明确）；服务器只有 Node 18.19，`bench build` 的 UI 构建步骤没有成功产出。

## 附加约束：FAC Chat 不能自带 LLM

上游 README（3.4.1）明确：

- FAC Chat（Desk 浮动窗 + `/copilot`）**仅由 FAC Cloud 驱动**，需要订阅；
- **"There is no BYO-LLM path for FAC Chat"**——不能替换成公司的 DeepSeek / OpenAI Key；
- Raven 里的 FAC Bot 也走 FAC Cloud（`integrations/raven/bot.py`），不是免费路径。

因此：**即使把 UI 构建成功，不订阅仍然无法聊天**，首次打开会进入 FAC Cloud 的注册/订阅流程。

## 诊断命令（只读，可复现）

```bash
# 1) 产物是否存在（两台都应为“缺失”）
ls -la /home/frappe/frappe-bench/apps/frappe_assistant_core/frappe_assistant_core/www/copilot.html
ls -la /home/frappe/frappe-bench/apps/frappe_assistant_core/frappe_assistant_core/public/chat/spa
ls -la /home/frappe/frappe-bench/apps/frappe_assistant_core/frappe_assistant_core/public/chat/widget-app

# 2) 服务器 Node 版本（2026-12 实测为 18.19.0，要求 ≥ 22.12）
/usr/local/lib/nodejs/*/bin/node -v

# 3) gate 与订阅状态
cd /home/frappe/frappe-bench
bench --site erpnext.vilavi.cn execute frappe.db.get_single_value --args '["Assistant Core Settings","enable_fac_chat"]'
bench --site erpnext.vilavi.cn execute frappe.db.get_single_value --args '["FAC Chat Settings","registration_status"]'

# 4) 路由状态（匿名访问，gate 开启时应 302→登录；构建缺失时 404）
curl -s -o /dev/null -w '%{http_code}\n' https://ensh.vilavi.cn/copilot
```

## 决策与处置（本项目）

- **不订阅 FAC Cloud**，也不在服务器安装 Node / 跑 `bench build`（构建完仍会停在付费墙）。
- 保持 `enable_fac_chat = 1`（横幅不再出现；FAC Admin 的 Open chat 仍 404，已在文档注明不要点）。
- **不改 FAC app 源码**。若将来要扩展/覆盖 FAC 的逻辑（例如把聊天后端换成自己的 DeepSeek），在**自有 app**（如 `key_test`）里用 Frappe hooks 实现（`override_whitelisted_methods`、`override_doctype_class`、自定义路由等），保持 FAC app 可正常升级。EN 的 ChatGPT 连接器（2026-09/2026-12）就是通过外接 MCP 配置实现的，没有改 FAC 源码。
- 免费替代：FAC MCP + 外部 LLM 客户端（ChatGPT 连接器 / Claude Desktop / Claude Code / Cursor）。它主要面向**非技术同事和只能接 MCP 的客户端**（如 ChatGPT 网页版，不能直调 REST）；技术人员/脚本仍可按需走 REST（MCP 工具覆盖面可能小于 API）。服务器不跑模型，无推理算力开销。

## 如果将来真的要启用 FAC Chat

1. 测试/生产安装 Node ≥ 22.12（不要用系统自带的 18.19）。
2. `cd /home/frappe/frappe-bench && sudo -u frappe bench build --app frappe_assistant_core`
3. `sudo -u frappe bench --site erpnext.vilavi.cn clear-cache`（静态资源与 boot，通常无需 `bench restart`）
4. 验证匿名 `/copilot` 302 → 登录；登录后进入聊天并按提示完成 FAC Cloud 订阅。

## 预防

- 安装/升级 FAC 后，先检查三个构建产物是否存在，再决定是否相信 Desk 横幅。
- 看到 "FAC Chat is installed" 不等于可用：先分清 **FAC MCP（免费）** 与 **FAC Chat（付费）**。
- 文档里不要写"仅测试环境可用"之类会随部署变化失效的绝对表述；以 `docs/fac-mcp-setup.md` 的现状表为准。

## 相关

- [FAC MCP 部署与使用指南](../../fac-mcp-setup.md)
- [FAC 开发实战笔记 Lesson 73](../../fac-dev-notes.md)
- [上游 README（Node 22.12 与 FAC Chat 边界）](https://github.com/buildswithpaul/Frappe_Assistant_Core)

---
okf: v0.1
type: Guide
title: FAC MCP 部署与使用指南（测试 + 生产）
description: EN 两台服务器的 FAC MCP 接入（OAuth）、客户端配置、健康检查；FAC Chat 网页聊天是付费 SaaS，与免费 MCP 分开
tags: [fac, mcp, erpnext, oauth, chatgpt, claude, cursor]
timestamp: 2026-12-03
---

# FAC MCP 部署与使用指南（测试 + 生产）

> 面向：B 类技术开发同事
> 3P 模式的通用事实（配置路径、`mcp-remote` 桥接、重启要求、`~/.mcp-auth` 排错）已收敛到
> [docs/mcp-setup.md](mcp-setup.md)。本文档只保留 FAC 特有内容。

> **先分清两件事**：
> - **FAC MCP（免费）**：把 ERPNext 的 CRUD/报表/工作流暴露给**外部 LLM 客户端**（ChatGPT / Claude / Cursor / Codex）。服务器不跑模型。
> - **FAC Chat（EN 内网页聊天，付费）**：Desk 浮动窗 + `/copilot` 整页聊天，由 FAC Cloud 订阅驱动，**不支持自带 LLM Key**。本项目不采用，详见下文专节。

---

## 一句话

FAC（Frappe Assistant Core）把 ERPNext 的 CRUD/报表/工作流暴露为 MCP 工具，让外部 LLM 客户端直接查询和操作 ERPNext。连接需要 OAuth 2.0；本地客户端一般用 `mcp-remote` 桥接。

**测试和生产都已安装 FAC 3.4.1（2026-12 实测）**，两个环境都能走 MCP 或 REST。

---

## 环境与端点

| 环境 | 域名 | FAC 版本 | MCP 端点 |
|------|------|---------|---------|
| 测试 | `ensh.vilavi.cn` | 3.4.1 | `https://ensh.vilavi.cn/api/method/frappe_assistant_core.api.fac_endpoint.handle_mcp` |
| 生产 | `erpnext.vilavi.cn` | 3.4.1 | `https://erpnext.vilavi.cn/api/method/frappe_assistant_core.api.fac_endpoint.handle_mcp` |

两台的 OAuth 元数据（`/.well-known/oauth-authorization-server`）均返回 200；未授权的 MCP 调用返回 401，属正常。

> 生产和测试的权限都跟随**登录的 ERPNext 账号**——FAC 不额外放大权限。

### MCP 还是 REST？

- **非技术同事 / 只能接 MCP 的客户端**（ChatGPT 网页版、Claude Desktop 等）→ 用 FAC MCP：不用理解 API 参数与鉴权细节，自然语言即可。
- **技术人员 / 脚本与批处理 / 需要完整字段控制或 MCP 未覆盖的操作** → 用 REST API。
- MCP 的工具集（24 个）**可能不如 REST 完整**；两端都保留 REST，不存在“上了 MCP 就不能用 API”。

---

## 客户端接入速查

| 客户端 | 怎么接 |
|--------|--------|
| **Claude Code** | `.mcp.json` 写 `{"mcpServers":{"fac":{"url":"<MCP 端点>"}}}`；或 `claude mcp add --transport http fac <MCP 端点>`。首次连接按提示在浏览器完成 OAuth。 |
| **Claude Desktop（3P 模式）** | 用 `mcp-remote` 桥接，见下方步骤。 |
| **ChatGPT（自定义连接器）** | 设置 → 应用和连接器 → 高级设置 → 新建连接器，URL 填 MCP 端点，认证选 OAuth。详见 [ChatGPT 接 FAC 指南](../chatgpt/docs/reference/fac-mcp-oauth-connect.md)。 |
| **Cursor** | `~/.cursor/mcp.json` 加远程 MCP 条目（`url` 指向 MCP 端点），首次按提示登录授权。 |

> 模型可以是任意支持工具调用的 LLM（Anthropic / OpenAI / DeepSeek 等）。FAC 服务器**不运行模型**，没有推理算力开销；唯一新增负载是用户提问时产生的数据库查询。

---

## 前置条件（Claude Desktop 3P）

- [ ] 测试或生产站有你的 ERPNext 账号
- [ ] 本机 Node.js ≥ 20（`node --version`，供 `mcp-remote` 使用）
- [ ] Claude Desktop **3P 模式**（Microsoft Store 版，`deploymentMode: "3p"`）
- [ ] 知道 3P 配置文件路径（见下一步）

---

## 第一步：找到配置文件

3P 模式配置文件路径：

```
%APPDATA%\..\Local\Packages\Claude_*\LocalCache\Roaming\Claude-3p\claude_desktop_config.json
```

> `Claude_*` 是一串随机字符（如 `Claude_pzs8sxrjxfjjc`），你的机器上不同。

用任意文本编辑器打开它。

---

## 第二步：添加 FAC 配置

在 `mcpServers` 中添加 `fac` 条目（保留已有的配置不动）：

```json
{
  "mcpServers": {
    "fac": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "https://ensh.vilavi.cn/api/method/frappe_assistant_core.api.fac_endpoint.handle_mcp",
        "--transport", "http-first"
      ]
    }
  }
}
```

> ⚠️ **关键**：URL 必须在 `--transport` **前面**。写反了会报 `Invalid URL`。
> 生产环境把 URL 换成 `https://erpnext.vilavi.cn/api/method/frappe_assistant_core.api.fac_endpoint.handle_mcp`。要同时接两台，用两个不同名字（如 `fac-test` / `fac-prod`），并给其中一个设置独立的 `MCP_REMOTE_CONFIG_DIR` 避免凭证串台。

如果你已经有 Playwright 或其他 MCP，加在一起即可。

---

## 第三步：重启 Claude Desktop

- **不是关窗口**，是系统托盘右键 → **Quit**（彻底退出）
- 重新打开 Claude Desktop
- Settings → Developer → 看到 `fac` 显示蓝色 ✓ 即成功

---

## 第四步：首次 OAuth 授权

重启后 `mcp-remote` 会**自动弹出浏览器**，跳转到对应站点的登录页：

1. 在浏览器中输入你的 ERPNext 账号密码
2. 点击 **授权**（Authorize）
3. 页面会自动关闭（回调到 `localhost:5535`）
4. Token 缓存到 `~/.mcp-auth/`，以后不再弹

> 如果弹窗后没点授权就关了：删掉 `~/.mcp-auth` 目录，重启 Claude Desktop 再试。

---

## 第五步：验证

**新开一个对话**（当前对话不会热加载 MCP 工具），输入：

> 帮我查一下系统里有哪些 DocType

或者：

> 列出我的待审批文档

如果能返回 ERPNext 数据，说明部署成功。

---

## FAC Chat：EN 内网页聊天（付费，不采用）

FAC 3.x 有两套完全不同的使用方式，不要混为一谈：

| 方式 | 免费？ | LLM 来源 | 聊天发生在哪 |
|------|--------|----------|-------------|
| **FAC MCP** | ✅ 免费 | 你自己的 LLM 客户端/API | 外部客户端（ChatGPT / Claude / Cursor / Codex） |
| **FAC Chat** | ❌ 需 FAC Cloud 订阅 | 仅 FAC Cloud 托管 | EN 内部：Desk 浮动窗 + `/copilot` |

官方 README 明确写着：**"There is no BYO-LLM path for FAC Chat"**。Raven 里的 FAC Bot 同样由 FAC Cloud 驱动，不是免费路径。

### 当前状态（2026-12-03）

- 两台都已安装 FAC 3.4.1，`Assistant Core Settings.enable_fac_chat` 均为 `1`（点过 Desk 横幅的 "Switch on FAC Chat"）。
- 但 **FAC Chat UI 从未构建成功**，以下产物缺失：
  - `frappe_assistant_core/www/copilot.html`
  - `frappe_assistant_core/public/chat/spa/`
  - `frappe_assistant_core/public/chat/widget-app/`（Desk 浮动窗也依赖它，所以一直没出现）
- 根因：FAC Chat UI 必须在服务器上本地构建，要求 **Node ≥ 22.12**；两台服务器只有 Node `v18.19.0`（`/usr/local/lib/nodejs/v18.19.0`，且不在 PATH）。
- 因此 `/copilot` 返回 404（`www/copilot.py` 找不到页面模板），FAC Admin 里的 "Open chat" 同样 404。

### 当前操作建议

- **不订阅就忽略** Desk 横幅和 FAC Admin 的 "Open chat"，不要点。
- **不要**为了这个功能在服务器安装 Node 或跑 `bench build`——它最终还需要 FAC Cloud 付费订阅，构建完也只会停在注册/订阅页。
- 免费替代：用 FAC MCP，在 ChatGPT / Claude / Cursor / Codex 里自然语言提问。

### 如果将来真的要订阅

1. 测试/生产安装 Node ≥ 22.12（不要用系统里的 18.19）。
2. `cd /home/frappe/frappe-bench && sudo -u frappe bench build --app frappe_assistant_core`
3. `sudo -u frappe bench --site erpnext.vilavi.cn clear-cache`（静态资源与 boot 信息，**通常不需要 `bench restart`**）
4. 验证：匿名访问 `/copilot` 应 302 跳登录；登录后能进入聊天并完成 FAC Cloud 注册/订阅。

> 完整排查记录见
> [docs/solutions/integration-issues/fac-chat-copilot-404-node-build.md](solutions/integration-issues/fac-chat-copilot-404-node-build.md)。

---

## 健康检查（只读）

```bash
# OAuth 元数据：应为 200
curl -s -o /dev/null -w '%{http_code}\n' https://ensh.vilavi.cn/.well-known/oauth-authorization-server
curl -s -o /dev/null -w '%{http_code}\n' https://erpnext.vilavi.cn/.well-known/oauth-authorization-server

# MCP 端点未授权：应为 401（正常，不是故障）
curl -s -o /dev/null -w '%{http_code}\n' -X POST \
  https://ensh.vilavi.cn/api/method/frappe_assistant_core.api.fac_endpoint.handle_mcp \
  -H 'Content-Type: application/json' -d '{}'
```

---

## 故障排除

| 症状 | 原因 | 解决 |
|------|------|------|
| `fac` 不出现 / `not a valid MCP server` | endpoint 需要 OAuth 2.0，裸 `url` 不带授权流程 | 本地客户端用 `mcp-remote` 桥接（负责 DCR + PKCE + token 缓存）；Claude Code 等支持远程 OAuth 的客户端可直接用 `url` |
| `Server disconnected` | OAuth 未完成 / 参数顺序错 | ① 清理 `~/.mcp-auth` ② 检查 URL 在 `--transport` 前 |
| `Invalid URL` / `Fatal error` | `--transport` 放在 URL 前面了 | URL 放最前面，`--transport http-first` 放最后 |
| `EADDRINUSE` 端口冲突 | 上次进程没杀干净 | `taskkill /F /IM node.exe` 然后删 `~/.mcp-auth` |
| fac 蓝色但工具不出现 | 当前对话创建时 FAC 还没连上 | **开新对话**，MCP 工具只在对话创建时加载 |
| 浏览器没弹出 | `mcp-remote` 未能打开浏览器 | 手动访问授权 URL（从日志中找 `Please authorize this client by visiting:` 开头的链接） |
| token 过期（1 小时后） | access_token 有效期 3600s | `mcp-remote` 会自动用 refresh_token 续期，无需手动处理 |
| 点 "Switch on FAC Chat" 后 404 | FAC Chat UI 未构建（Node < 22.12）且需 FAC Cloud 订阅 | 不使用 FAC Chat；走 FAC MCP，见上文专节 |

### 关于「3P 模式不支持 `url` 字段」的更正（2026-09-17）

该断言未被验证。更可能的真实原因是 FAC endpoint 需要 OAuth 2.0，而裸 `url` 不携带授权流程。对需要 OAuth 的 endpoint（fac、Notion）而言，`mcp-remote` 是必需且长期验证的路径；Claude Code 等原生支持远程 OAuth 的客户端不受此限。

---

## 原理简述

```
LLM 客户端（Claude Desktop / ChatGPT / Claude Code / Cursor）
    │
    ├─ 本地桥接（如 mcp-remote）
    │   ├─ 首次：OAuth PKCE 流程（DCR → 浏览器登录 → 授权）
    │   └─ 后续：用缓存 token 连接
    │
    └─ POST JSON-RPC 到 FAC endpoint
        └─ https://<站点>/api/method/frappe_assistant_core.api.fac_endpoint.handle_mcp
```

`mcp-remote` 充当 stdio ↔ Streamable HTTP 的翻译层，同时管理 OAuth token 生命周期。

---

## 当前状态

| 环境 | FAC 版本 | FAC MCP | FAC Chat（网页） |
|------|---------|---------|------------------|
| 测试站 `ensh.vilavi.cn` | 3.4.1 | ✅ 可用 | ❌ 未构建 UI，且需付费订阅 |
| 生产站 `erpnext.vilavi.cn` | 3.4.1 | ✅ 可用 | ❌ 未构建 UI，且需付费订阅 |

- 普通用户（A 类）只要有自己的 ERPNext 账号即可使用 MCP；权限与 Desk 一致。
- 需要把 MCP 接进 ChatGPT 的同事，按 [ChatGPT 接 FAC 指南](../chatgpt/docs/reference/fac-mcp-oauth-connect.md) 操作。

---

## 相关链接

- [MCP 选型与安装指南](mcp-setup.md) — 各宿主通用配置
- [ChatGPT 连接器接 FAC MCP](../chatgpt/docs/reference/fac-mcp-oauth-connect.md) — ChatGPT 无本地进程，`mcp-remote` / `~/.mcp-auth` 排错不适用
- [FAC Chat /copilot 404 排查记录](solutions/integration-issues/fac-chat-copilot-404-node-build.md)
- [Frappe Assistant Core GitHub](https://github.com/buildswithpaul/Frappe_Assistant_Core)
- [mcp-remote GitHub](https://github.com/geelen/mcp-remote)
- [MCP Streamable HTTP 规范](https://spec.modelcontextprotocol.io/specification/2025-06-18/basic/transports/#streamable-http)

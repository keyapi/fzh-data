---
okf: v0.1
type: Reference
title: ChatGPT 网页端接入赛狐 MCP — 无鉴权连接器 + nginx 注入 X-MCP-Key
description: ChatGPT 网页端连接器不支持自定义请求头时的中转方案：api.vilavi.cn 上的 nginx 反向代理注入赛狐子账号 key，ChatGPT 选「无需身份验证」；含部署、验证与安全边界
tags: [sellfox, mcp, chatgpt, nginx, relay]
timestamp: 2026-12-02
---

# ChatGPT 网页端接入赛狐 MCP

## 结论

ChatGPT 网页端（Agent Builder 自定义 MCP 服务器）当前只提供三种身份验证：

| 选项 | 能否接赛狐 MCP |
|---|---|
| OAuth | ❌ 赛狐不提供兼容的 OAuth 授权服务 |
| **无需身份验证** | ✅ **配合中转使用**（本方案） |
| OAuth 或无需身份验证 | ❌ 同样不会加自定义头 |

赛狐 MCP 要求静态请求头 `X-MCP-Key`。因此用 **nginx 反向代理**做一层：
ChatGPT 以「无需身份验证」连接中转 URL，nginx 注入 `X-MCP-Key` 转发到 `api-mcp.sellfox.com/mcp`。

> 2026-09-21 曾实测 ChatGPT 支持「访问令牌 → Authorization: Bearer」；但当前账号界面已无此入口。
> 以后若入口恢复，服务端接受 `Authorization` 时可直接连，无需中转。

## 部署位置

上海测试机（`8.133.254.66`，`sh-erpnext-test`），与 `api.vilavi.cn` / `ensh.vilavi.cn` / NAS MCP 同机：

- nginx 片段：`/etc/nginx/snippets/sellfox-mcp.conf`（`chmod 600 root:root`，含 key，**不入 git**）
- 在 `/etc/nginx/conf.d/new-api.conf` 的 `server_name api.vilavi.cn;` 后 `include` 该片段
- 与 NAS MCP 的 `/nas/mcp` 同一套 SSE 处理（`proxy_buffering off`、长超时）
- 模板见 [`deploy/nginx-chatgpt-relay.conf.example`](../../deploy/nginx-chatgpt-relay.conf.example)

ChatGPT 连接器 URL 形如：

```
https://api.vilavi.cn/sellfox-mcp/<PATH_TOKEN>/mcp
```

`<PATH_TOKEN>` 是 32 位随机 hex（`secrets.token_hex(16)`），作为能力凭据；未知路径直接 404。

## 鉴权与权限

- 中转使用**独立子账号**（如 `fzh.ai`）的 MCP key，而不是个人主账号的读写 key。
- 该子账号按角色受限：实测**利润报表返回「功能权限不足」**，店铺/订单/库存/SP 广告可读。
- 建议在赛狐「角色管理」确认它是**查询**角色；若需要利润数据，再单独授权。
- 写工具在空参数干探测里仍是 `INVALID_PARAMS`（schema 先于业务权限校验），
  **不能据此推断写权限**；中转本身不做写拦截，安全性依赖「查询角色 + 随机路径」。

## 验证（可复现）

```bash
# 不带任何鉴权，走公网中转
URL=https://api.vilavi.cn/sellfox-mcp/<PATH_TOKEN>/mcp
curl -sS "$URL" -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"t","version":"1"}}}'
# → 200，"serverInfo":{"name":"sellfox-api",...}
```

或直接用模块脚本（走中转需自建请求，脚本默认直连）。

## ChatGPT 侧配置

1. 插件/连接器 → 添加自定义 MCP 服务器
2. 名称：`Sellfox-MCP`
3. 服务器 URL：`https://api.vilavi.cn/sellfox-mcp/<PATH_TOKEN>/mcp`
4. 身份验证：**无需身份验证**
5. 保存后用只读问题验证：「列出我在赛狐授权的店铺」

## 排错

| 现象 | 原因 / 处理 |
|---|---|
| 404 | URL 少了 `/mcp` 或 token 不对（未知路径返回 404） |
| 405/403 | 用了 GET/PUT 等非预期方法；中转只放行 GET/POST/DELETE/OPTIONS |
| `功能权限不足` | 子账号角色没有该域权限（如利润/财务） |
| `CONTRACT_VERSION_MISMATCH` | 契约版本会轮换；ChatGPT 应按 discover → describe → execute 取最新版本，不要复用旧版本 |
| 连接超时 | 上游 SSE 被缓冲；确认 `proxy_buffering off` 与长超时 |

## key 轮换

在赛狐「MCP管理」重置子账号 key 后：

1. 更新 `/etc/nginx/snippets/sellfox-mcp.conf` 里的 `X-MCP-Key`
2. `nginx -t && systemctl reload nginx`
3. ChatGPT 连接器无需改动（URL 不变）

## 相关

- [official-mcp.md](official-mcp.md) — 赛狐官方 MCP 协议与能力矩阵
- [deploy/nginx-chatgpt-relay.conf.example](../../deploy/nginx-chatgpt-relay.conf.example) — nginx 模板

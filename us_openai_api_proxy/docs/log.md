---
okf: v0.1
type: Log
title: 变更日志
description: US OpenAI API Proxy 模块的时序变更记录（公开脱敏版）
tags: [openai, api-proxy, changelog]
---
# 变更日志

> 此日志只记录可公开复用的结论。服务器、账号、授权材料、私有地址、订阅与访问凭据均不入库。

## 2026-11-30

- **新增** [reference/residential-exit-ssh-socks-mss.md](reference/residential-exit-ssh-socks-mss.md)：住宅出口作可控应急链路的架构与模板（Tailscale + 上海中转 `ssh -D` SOCKS + MSS clamp）。记录两层 TCP-over-TCP 下 TLS 大包被黑洞的定位方法（小请求正常、握手 `exit 35/000`）、MSS 1200 与目标机 Tailscale MTU 1200 的修复、以及 OpenClash 以隔离 select 组手动接入、不改共享默认路由的原则。真实主机/IP/端口/账号均用占位符。
- **排障** 同篇补充「Tailscale 与阿里云内网 DNS 的 `100.64.0.0/10` 冲突」：Tailscale 的 `ts-input` 链会丢弃非 `tailscale0` 接口上源地址属于 100.64/10 的包，而阿里云 DNS（100.100.2.136/138）与元数据（100.100.100.200）正在该段内 → 解析超时但公网 DNS/直连 IP 正常。已用「幂等 nft accept + oneshot service + tailscaled ExecStartPost + 15 分钟 timer」持久化修复，并记录判断证据与验证方法。

## 2026-10-27

- 处理办公室 WiFi 访问某境外 Windows Server RDP 不通：OpenClash 将目标匹配到默认代理出口，远端仅放行办公室直连 IP。按 Lesson 12 在自定义规则中加入目标 `IP-CIDR /32 → DIRECT`，备份后重启 OpenClash；RDP 协商恢复、HTTP 200、普通代理出口不变。
- 可复用排查与验证步骤见 [office-lan-access.md](office-lan-access.md#openclash-单目标直连业务系统路由例外) 与 [仓库解决方案](../../docs/solutions/best-practices/openclash-per-target-direct-rule.md)。实际目标 IP 只保留在受控路由器配置，不写入仓库。

## 2026-09-20

- **修复（链接）**：`office-lan-access.md` 指向 `NAS_API/docs/reference/nas-multi-domain-access.md` 的链接多退一级（`../../../` → `../../`）。

## 2026-09-08 (v0.15)

- 处理 CLIProxyAPI `503 auth_unavailable`：确认 systemd active 与基础健康检查不等于目标模型有可用上游授权。
- CLIProxyAPI 升级至 v7.2.152，使用浏览器 OAuth 刷新授权，隔离确认失效的认证记录后重启服务。
- 恢复验收改为向配置的实际监听地址请求目标模型；真实 completion 正常返回才标记恢复。
- 更新 README、operations、handoff、lesson 与 skill；移除公开文档中的账号历史和具体网络、认证操作细节。

## 2026-08-25 (v0.14)

- 更新办公室代理订阅与策略组映射，保留受控应急出口作为 fallback。
- 处理 DNS 分流导致的外网解析异常，并以覆写机制保证订阅更新后可重复应用。
- 增加 AI 服务按可用出口选择的操作说明；验证应以实际服务连续可用为准。
- 记录个别业务系统的路由例外应先经验证，并在变更前取得明确授权。

## 2026-08-03 (v0.8)

- 更新上游模型可用性和内部定价说明。
- 记录专用生图模型与聊天端点的协议边界。
- 明确工作区策略会影响模型可用性，切换或刷新认证前须先确认授权范围。

## 2026-07-27 (v0.13)

- 处理服务器重启后的 DNS 故障：禁用不需要的 DNS 接管，并持久化系统上游解析器。
- 验证受控应急出口恢复可用。

## 2026-07-01 至 2026-07-03 (v0.11–v0.12)

- 代理订阅故障期间，验证经受控跳板的 SSH SOCKS 应急链路可用。
- 为办公室 OpenClash 增加可重复注入的应急 fallback；修正 fallback 优先级，确保主线路恢复后不会持续占用应急出口。

## 2026-06-18 至 2026-06-25 (v0.1–v0.10)

- 初始搭建 CLIProxyAPI、受控内网访问、systemd 管理与健康检查。
- 完成 LAN 网关、国内节点与容器网络的部署排障记录。
- 建立模块 OKF 文档、Agent handoff 和敏感信息分层规则。

## 后续规划

- 在取得授权后评估独立备份出口与健康检查告警。
- 持续收敛公开文档中的运维细节，真实配置只保留在受控环境。

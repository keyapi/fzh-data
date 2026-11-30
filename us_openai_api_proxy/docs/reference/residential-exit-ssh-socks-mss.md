---
okf: v0.1
type: Reference
title: 住宅出口作可控应急链路：Tailscale + SSH SOCKS + MSS clamp
description: 用一台境外住宅 Windows 主机作为备用出口的架构、systemd 模板、MTU/TCP-over-TCP 排错与验证方法（主机/IP/账号全部占位符）
tags: [tailscale, ssh, socks5, mss, mtu, egress, openclash, emergency]
---

# 住宅出口作可控应急链路：Tailscale + SSH SOCKS + MSS clamp

> **适用**：需要一条与商用机场独立、出口 IP 为境外住宅宽带的备用出国链路；日常仍以机场/主出口为主。
> **边界**：本文只写架构与命令模板。真实主机、Tailscale 地址、SSH 密钥、账号与端口一律用占位符；共享路由器改动需先征得同意。

---

## 1. 拓扑

```text
北京办公客户端
  └─ Clash（本地/OpenClash，可选）
       └─ 上海中转服务器（Tailscale 100.x）      ← 运行 ssh -D，提供 SOCKS
            └─ Tailscale（加密隧道）
                 └─ 境外住宅 Windows 主机（Tailscale 100.x）
                      └─ 当地住宅宽带 → Internet
```

- 出口身份是**境外住宅宽带 IP**，不是机房/机场；
- 上海中转的作用是把「办公网 → 境外」拆成两段较稳的连接，并作为 SOCKS 服务端；
- 链路本质是 **SOCKS over SSH over Tailscale**，即双层 TCP-over-TCP，MTU/重传行为要专门处理。

## 2. 部署模板

### 2.1 上海中转：systemd 常驻 `ssh -D`

```ini
# /etc/systemd/system/<unit>.service
[Unit]
Description=SSH dynamic SOCKS to residential exit
After=network-online.target tailscaled.service
Wants=network-online.target

[Service]
ExecStart=/usr/bin/ssh -N -D <bind-ip>:<socks-port> \
  -i <ssh-key-path> \
  -o ExitOnForwardFailure=yes \
  -o ServerAliveInterval=30 \
  -o ServerAliveCountMax=3 \
  -o StrictHostKeyChecking=accept-new \
  -o UserKnownHostsFile=<known-hosts-path> \
  <user>@<residential-host-tailscale-ip>
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload && systemctl enable --now <unit>
journalctl -u <unit> -n 50 --no-pager   # 确认无 ExitOnForwardFailure 退出
```

### 2.2 MSS clamp（关键）

双层封装后有效 MTU 变小；TLS Server Hello（约 1.2 KB）这类大包会被黑洞，表现为**小请求正常、HTTPS 握手/大响应偶发 `SSL_ERROR_SYSCALL` / 000**。

```bash
# 在中转机上，对去往住宅主机的 SYN 包下压 MSS
iptables -t mangle -A POSTROUTING -o tailscale0 -p tcp \
  --tcp-flags SYN,RST SYN -d <residential-host-tailscale-ip> \
  -j TCPMSS --set-mss 1200
# 持久化：netfilter-persistent save（或发行版对应机制）
```

Windows 侧同步降低 Tailscale 接口 MTU，避免入向大包：

```powershell
netsh interface ipv4 set subinterface "Tailscale" mtu=1200 store=persistent
```

### 2.3 客户端取用

- 本地 Clash/其他客户端把该 SOCKS 作为**独立节点**（不要做成全局默认）；
- OpenClash 侧建议建一个 **select 策略组**只含该节点，默认不给任何规则命中；需要时手动选中，或只把少量目标（如 AI 出口）指过去。
- 同一台机器上不要再叠加第二层 Clash/系统代理，否则就是三层 TCP-over-TCP，稳定性会明显变差。

## 3. 验证方法

| 目的 | 命令/判据 |
|---|---|
| 出口 IP / 国家 | `curl -x socks5h://<bind-ip>:<socks-port> https://ipinfo.io/json` |
| Google 地区判定 | `curl -x ... -D - -o /dev/null https://www.google.com/`：出现 `google.com.hk`/`hkredirect` 即被 Google 认作港/中；200 为干净 |
| **MTU 黑洞** | 请求 TLS 重、响应大的站点（如登录/支付/控制台页）；小请求 200 但握手 `exit 35/000` 即典型 MTU 症状 |
| 路径与延迟 | 分别测「客户端→中转→住宅」与「客户端→住宅（Tailscale 直连/DERP）」；DERP 中继与直连的延迟差可能很大，按实测选路径 |

## 4. 失败模式与取舍

- **DERP vs 直连**：Tailscale 打洞失败会走 DERP 中继，延迟可能翻倍；不要假设「加一层中转一定更快」，必须实测。
- **TCP-over-TCP 重传放大**：丢包时内层重传会被外层再放大；MSS clamp + 低 MTU 是必要缓解，不是可选优化。
- **共享路由器风险**：办公 OpenClash 为全员共用，新增节点/规则应做成**隔离组 + 手动选择**，不要默认改写 `MATCH`。
- **住宅出口的可用性**：住宅宽带可能动态 IP、上行小、会重启；不要把它设成唯一出口，保留商用线路兜底。
- **隐私/安全**：住宅出口会把流量落到一台个人/办公室电脑；只用专用账号、最小权限、用完可停用；不要把该机凭据写进仓库。

## 5. 变更记录

- 2026-11-23 ~ 11-30：完成「上海中转 `ssh -D` → 境外住宅 Windows」链路；定位并修复 TLS 偶断（MSS 1200 + 目标机 Tailscale MTU 1200）；OpenClash 以隔离 select 组接入，未改共享默认路由。

## 6. 附带踩坑：Tailscale 与阿里云内网 DNS 的 `100.64.0.0/10` 冲突

**现象**：阿里云 ECS 上装了 Tailscale 后，某天开始 `git push` / `apt` / `curl` 全部报 `Temporary failure in name resolution`；但公网 DNS（如 `223.5.5.5`）直接 `dig` 正常、GitHub 用 IP+SNI 也能通。`systemd-resolved` 日志反复刷 `Using degraded feature set UDP instead of TCP ... 100.100.2.136`。

**根因**：Tailscale 会创建 nftables 链 `ip filter ts-input`，其中有一条：

```text
iifname != "tailscale0" ip saddr 100.64.0.0/10 ... drop
```

它用来丢弃非 Tailscale 接口上源地址属于 CGNAT 段的伪造包。但阿里云的内网 DNS（`100.100.2.136`、`100.100.2.138`）、apt 镜像（`100.100.2.148`、`100.100.2.158`）和元数据服务（`100.100.100.200`）**正好落在 `100.64.0.0/10` 内**：请求能发出去，回包从 eth0 进来时被这条规则丢掉。所以 iptables 上看不到任何拦截，DNS 却完全不可用；生产机若没装 Tailscale 则不受影响。

**判断证据**：

- `dig @100.100.2.136 baidu.com` 超时、`ping 100.100.2.136` 100% 丢包；
- `dig @223.5.5.5 baidu.com` 正常；
- `nft -a list chain ip filter ts-input` 中上述 drop 规则计数器持续增长（示例：15 万包 / 11 MB）；
- 在 drop 前插入 accept 后，`dig`/`getent`/`curl` 立即恢复；
- **同子网其他 ECS 正常 ≠ VPC/安全组故障**：Tailscale 规则只存在于装了并运行 Tailscale 的那台实例上；同网关、同 DNS 配置的邻机不受影响，不能据此排除本机 nftables。

**修复**（只放行需要的阿里云内网地址，不整段放行 100.64/10）：

```bash
# 100.100.2.0/24 同时覆盖内网 DNS(.136/.138) 与 apt 镜像(.148/.158)
for ip in 100.100.2.0/24 100.100.100.200/32; do
  nft list chain ip filter ts-input | grep -q "ip saddr $ip accept" || \
    nft insert rule ip filter ts-input iifname != "tailscale0" ip saddr "$ip" accept
done
systemctl restart systemd-resolved && resolvectl flush-caches
```

**持久化**：Tailscale 重建规则时会丢掉手工插入的 accept。用三层兜底：

1. 脚本 `/usr/local/sbin/fix-tailscale-aliyun-dns.sh`（幂等插入上述规则，等待 `ts-input` 链出现）；
2. `tailscale-aliyun-dns-allow.service`（oneshot，`After=tailscaled.service`）+ `tailscaled.service.d/ExecStartPost` 调用该脚本；
3. 同服务加 15 分钟 systemd timer，防止 `tailscale up` 等操作重建链。

修复后验证：`getent hosts github.com` <1ms、`curl https://github.com` 能完成 DNS 与 TLS 连接（HTTP 状态可能是 **200 或 403**；403 是 GitHub 对裸 curl 的反爬，不代表网络故障）、`dig @100.100.2.136` NOERROR、元数据 `100.100.100.200` 可访问。**注意：这类冲突与「阿里云封号/封网」无关，先查 Tailscale 的 nftables 规则再怀疑运营商。**

### 6.1 为什么升级/重启后才出现？是不是之前自己好了？

- 这条 `ts-input` DROP 不是 1.104 新增：上游 [tailscale/tailscale#21249](https://github.com/tailscale/tailscale/issues/21249) 在 **1.102.4** 就已复现，属于 Tailscale 长期行为。
- 本机时间线：2026-06-22 安装 1.98.4（dpkg 报错）；**2026-11-27 17:58:31** `apt-get install --only-upgrade tailscale` 升到 1.104.7；tailscaled 当前进程启动时间 **17:58:39**——升级重启 tailscaled 时重建了 netfilter 规则。
- 保留日志只到 11/28，无法证明升级前 tailscaled 是否在运行、规则是否已生效；**更可能是规则早就存在、但当时 tailscaled 未运行/未启用 netfilter**，而不是「坏过又自己修好」。本机没有发现任何历史手工修复痕迹。
- 结论：升级本身不是引入规则，而是**重启/重建规则把长期潜伏的冲突激活了**。
- 反证：同一台 Vultr 主机（Tailscale 1.104.5）也有完全相同的 `ts-input` DROP 规则，但其 DNS（`108.61.10.10`/`1.1.1.1`）与 metadata（`169.254.169.254`）都不在 `100.64.0.0/10`，drop 计数只有约 20 包、无任何影响——说明问题在 **CIDR 重叠**，不是「升级 Tailscale 本身」。

### 6.2 如何避免复发

1. **保留定向 ACCEPT + 持久化**：oneshot service + `tailscaled.service.d` 的 `ExecStartPost` + 15 分钟 timer（已安装）。
2. **apt 钩子兜底**：`/etc/apt/apt.conf.d/99-tailscale-aliyun-dns` 在每次 dpkg 操作后调用修复脚本（已安装，脚本在 tailscaled 未运行时立即退出，不拖慢 apt）。
3. **升级后 smoke test**：`dig @100.100.2.136 baidu.com`、`getent hosts github.com`、`curl -I https://github.com`；失败则跑修复脚本并检查 `nft -a list chain ip filter ts-input`。
4. **可选官方开关**：tailnet policy 给该节点加 `disable-linux-cgnat-drop-rule`（上游维护者提供的 opt-out）；或 `--netfilter-mode=off`（仅当该机不承担 subnet router / exit node；会降低防伪造能力，需评估）。
5. **不要只把 DNS 换公网**：阿里云 apt 镜像 `100.100.2.148/158` 也在同一网段，同样会被 drop；换公网只是掩盖症状。
6. **升级策略**：Tailscale 升级目前是手动 apt，不在 unattended-upgrades；保持「手动升级 + 升级后 smoke test」，或用 `apt-mark hold tailscale` 固定版本（安全更新需权衡）。

---
okf: v0.1
type: Reference
title: Google 按「具体 IP」判地区 —— 日本节点仍跳 google.com.hk 的定界与换节点
date: 2026-11-23
category: integration-issues
module: office-network-openclash
problem_type: integration_issue
component: network
severity: low
applies_when:
  - "访问 google.com 被 302 到 google.com.hk，但 ipinfo 显示出口在日本/美国"
  - "Google One / AI Pro 提示 not available in your area，要区分线路还是账号"
  - "OpenClash / Clash Verge 选节点，想判断哪个节点 Google 认作目标国"
tags: [openclash, clash-verge, geoip, google, google-one, proxy, eons, hkredirect]
related_components: [us_openai_api_proxy, openwrt]
---

# Google 按「具体 IP」判地区 —— 日本节点仍跳 google.com.hk

## Context
2026-11-23：办公室 FZH-5G 的 OpenClash「自动选择=日本04」出口 `64.118.149.178`（ipinfo 显示 Tokyo/JP、Cloudflare colo=NRT，确实从日本出），但 `www.google.com` 仍 302 到 `google.com.hk?...pref=hkredirect`；换 Accept-Language、加 `gl=us&hl=en` 都不解决。同时 one.google.com 提示「not available in your area」，需要判断是线路还是账号资格。

要区分两件事：**搜索跳 .hk 是线路/节点 IP 问题；Google One 买不了是账号付款国家问题**。

## 实测（直连光猫 + 本地 Clash Verge v1.19.29，逐节点切换；下表为 2026-11-23 某一时刻快照）
判据：经代理 `curl -D - -o NUL https://www.google.com/`，看是否 `302 ... google.com.hk / hkredirect`。**不看 ipinfo**。

| 节点 | 出口 IP | ipinfo 国家 | ASN | Google 判定 |
|---|---|---|---|---|
| 日本1 | 64.118.148.223 | JP | AS138997 Eons Data | HK（跳 .hk）|
| 日本2 | 147.79.59.16 | JP | AS51847 Nearoute | HK |
| 日本3 | 64.118.148.222 | JP | AS138997 | HK |
| 日本4 | 64.118.149.178 | JP | AS138997 | HK（办公室自动选择当前落点）|
| 日本5 | 104.28.243.105 | JP | AS13335 Cloudflare | HK |
| 日本6/7/8 | 64.118.148.221 | JP | AS138997 | **干净（200，不跳）** |
| 美国1 | 64.118.152.53 | US | AS138997 | HK |
| 美国2 | 64.118.152.45 | US | AS138997 | HK |
| 美国3/4 | 5.34.217.8 / .26 | US | AS38136 Akari | **干净（200，不跳）** |

> ⚠️ **节点名 ≠ 固定出口 IP（必须按 IP 复测）**：上表只是 2026-11-23 某一时刻的快照。BoostNet 这类机场节点会**共用/轮换一小组出口 IP**——同一个「日本07」上周可能出口 `.178`（Google 判港），这周出口 `.221`（Google 认干净）；曾有记录称「日本04 不跳 .hk」，同样只对当时的出口 IP 成立。所以**别把某个节点名当永久干净**，每次按**当前出口 IP** 复测（`curl ipinfo.io/json` + `curl google.com` 看 hkredirect）。

## 根因
不是「整个运营商被判香港」。**同一个 AS138997 的 `.221` Google 认作干净，`.178/.222/.223/.53/.45` 才判香港** —— 是**具体 IP** 在 Google 自家 GeoIP 库里的归属不同，与第三方库也常不一致（本例 ifconfig.co 甚至把该段误报 US/WINDSTREAM）。所以「IP 查是东京」不能证明 Google 也认为是东京。

AS138997（Eons Data Communications）注册在香港，这解释了这批 IP 容易被判 HK；但同段仍有干净 IP。

## Guidance
1. **判地区用 Google 自己的反应，别用 ipinfo**：`curl -D - -o NUL https://www.google.com/`，出现 `google.com.hk`/`hkredirect` 即「Google 认为你在港/中」，200 无跳转即「干净」。
2. **选节点要按当前出口 IP 实测，别记节点名**：节点名→出口 IP 会轮换（见上「节点名 ≠ 固定 IP」）。同一时刻，出口 `.221` 干净、`.178/.222/.223` 判港；选到哪个就现测哪个，不要背节点名。
3. **本地隔离测试**：办公室 FZH-5G 经 OpenClash，叠加本地 Clash Verge 会二次代理；实测境外 TLS `SSL_ERROR_SYSCALL`（exit 35），国内正常。要在 **直连光猫** 的网络上用本地 Clash Verge 测。
4. **Google One 资格另说**：买不买得到看账号/付款资料国家，换节点无效（见 Constraints）。

### Clash Verge 无 TCP 控制器时怎么切节点
Clash Verge 默认 `external-controller: ''`，走 named pipe `\\.\pipe\verge-mihomo`。可用 Python `open(r"\\.\pipe\verge-mihomo","r+b")` 直接发 HTTP：`GET /proxies`、`PUT /proxies/{组}` body `{"name":"<节点>"}`；响应可能 chunked，需自行解 chunk。

### Clash Verge 添加自定义代理：`Merge.yaml` 的 `append-proxies` 不生效

- **现象**：在 Profile 的 Merge 模板里写 `append-proxies`，生成的 `clash-verge.yaml` 虽可见该键，但运行配置的 `proxies:` / 策略组里**没有**这些节点，GLOBAL 里也选不到。
- **原因**：Merge 只做深合并，Clash Verge 不认识 `append-proxies` 这个自定义键。
- **正确做法**：用全局增强脚本 `Script.js` 的 `main(config, profileName)`，在返回前显式 `push` 到 `config.proxies`，并把节点名插入目标策略组成员列表：

```js
function main(config) {
  config.proxies = config.proxies || [];
  var add = [{ name: 'MY-EXIT', type: 'socks5', server: '<host>', port: 1080, udp: false }];
  var have = {};
  config.proxies.forEach(function (p) { if (p && p.name) have[p.name] = true; });
  add.forEach(function (p) { if (!have[p.name]) config.proxies.push(p); });
  (config['proxy-groups'] || []).forEach(function (g) {
    if (g && g.name === '<目标组>' && Array.isArray(g.proxies)) {
      add.forEach(function (p) { if (g.proxies.indexOf(p.name) === -1) g.proxies.unshift(p.name); });
    }
  });
  return config;
}
```

- **验证**：重载配置后 `GET /proxies` 能看到节点，GLOBAL / 目标组可选。

## Why This Matters
- .hk 只是表象；根因是「节点 IP 在 Google 眼里是香港」，换节点而不是改语言/清 cookie 才有效。
- 同一机场不同 IP 结论相反 ⇒ 不能一句「机场线路被判港」概括，必须逐 IP 验。
- 把「线路」和「账号资格」分开，避免在换节点上白花时间却仍买不了。

## Constraints
- **Google One / AI Pro 购买资格 = 账号国家 + 付款资料国家**，不是 IP。大陆不支持；改区需当地地址 + **当地发行**的付款方式（中国卡填美国地址大概率国家校验失败），Play 改区有冷却期。换任何节点都不会让中国区账号变成可购买。
- 促销价格与资格以 one.google.com 当天页面为准。
- 办公室路由器共用；改 OpenClash 节点影响全体同事，需先征得同意。

## Related
- [../best-practices/openclash-per-target-direct-rule.md](../best-practices/openclash-per-target-direct-rule.md) — OpenClash 目标级规则与排查。
- `docs/solutions/architecture-patterns/office-dual-wan-direct-ssid.md` — FZH-5G vs 直连 SSID 拓扑（在分支 `claude/brave-mcclintock-cdaa8c`，当前分支无此文件）。
- `docs/research/2026-09-21-jev-typesafe-research.md`（分支 `claude/brave-mcclintock-cdaa8c`）— 早先记录 `64.118.148.221` = 东京 AS138997。
- `us_openai_api_proxy/docs/operations.md` — AI 出口按国家分组（香港出口 ChatGPT 打不开）。

## 本次记录
- 2026-11-23：直连光猫 + 本地 Clash Verge 逐 12 节点实测；当天快照里干净的是出口 `.221`（日本6/7/8）与 Akari `5.34.217.x`（美国3/4），办公室自动选择当时落在脏 IP `64.118.149.178`。未改共用 OpenClash。调研中确认该记录原先只存在于另一分支、主分支无——本篇补上。
- 2026-11-23（FZH-5G 复测）：办公室 `自动选择=日本07` 当天出口 `64.118.148.221`、google.com 200 不跳；但用户反馈上周同一「日本07」仍跳 .hk —— 印证「节点名→出口 IP 会变」，判定须按当前 IP 复测。

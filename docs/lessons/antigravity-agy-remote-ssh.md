---
okf: v0.1
type: Lesson
title: Antigravity agy 远程 SSH 操作 — 实测、机理与可行方案
description: 在 Windows 11（<win-host>）上通过 SSH 驱动 Antigravity CLI agy 的实测记录：直接 SSH 会卡 OAuth 的原因、交互式计划任务桥的落地做法、文件版 token 与内置 Remote Control / ConversationService 的边界
tags: [antigravity, agy, ssh, windows, credential-manager, scheduled-task, remote-control]
timestamp: 2026-11-30
---

# Antigravity agy 远程 SSH 操作 — 实测、机理与可行方案

> **机器**：一台 Windows 11 远程机（`<win-host>`），用户 `<user>`，经 Tailscale `<tailscale-ip>` 访问
> **agy 版本**：AntigravityCLI `1.5.20`，安装路径 `C:\Users\<user>\AppData\Local\Microsoft\WinGet\Links\agy.exe`
> **账号**：一个已登录的 Antigravity 免费档账号（Gemini 4 Hydrogen）
> **原始调研**：agy 自己在对话里产出的记录在 <win-host> `C:\AI\ssh_agy_remote_control_notes.md`；本文在其实测基础上补充了 SSH 侧的验证与纠正。

---

## 一、结论（TL;DR）

1. **SSH 通道本身没问题**：`sshd` 服务 `Running`，22 端口在 `0.0.0.0` / `::` 监听；客户端用 `~/.ssh/<ssh-key>` 可直连 `<user>@<tailscale-ip>`。
2. **SSH 里直接 `agy -p` 不能"自动登录"**：agy 的登录凭据存在 **Windows 凭据管理器**（`LegacyGeneric:target=gemini:antigravity`，Local machine persistence）。交互式桌面会话能读，Windows OpenSSH 的非交互登录会话读不到（`cmdkey /list` 显示 `* NONE *`）；读不到 keyring 就回落到文件 `%USERPROFILE%\.gemini\antigravity-cli\antigravity-oauth-token`，而该文件**不存在** → agy 直接进入 OAuth 登录、60 秒超时失败。
3. **已验证的会话桥（保留为备用）**：SSH 触发一个 **`LogonType=Interactive` 的隐藏计划任务**，让 agy 跑在用户桌面会话里（能读凭据、自动登录），结果写文件再由 SSH 读回。实测返回 `SSH-OK`、中文提问返回主机名 `<win-host>`，`exit=0`。
4. **已彻底摆脱"桌面必须登录"（2026-11-30 实测）**：从交互会话的 Windows 凭据管理器**导出** `gemini:antigravity` 的 JSON blob（`{token:{access_token,refresh_token,...},auth_method,id_token_email,writer_id}`），原样写到 `%USERPROFILE%\.gemini\antigravity-cli\antigravity-oauth-token`；之后 **SSH 直跑 `agy -p` / `agy models` 均成功**（无需重新 OAuth、无需桌面登录）。这是当前**首选路径**。
5. **内置的两条"远程控制"路线不是一回事**：`/remote-control` / `agy remote-control start` 是给**浏览器控制正在跑的会话**用的；`ConversationService` 本地 HTTP API 只能 `CreateConversation`（带初始 prompt）等管理类操作，**没有"向已有会话追加消息"的方法**。

---

## 二、实测环境与关键事实

| 项目 | 实测结果 |
|---|---|
| `sshd` 服务 | `Running`，StartType `Automatic`（修复后；见第七节） |
| 22 端口监听 | `0.0.0.0:22`、`[::]:22` 在监听 |
| SSH 认证 | 公钥 `<ssh-key>`，登录后 `whoami` = `<domain>\<user>` |
| agy 进程 | 运行在交互桌面会话中 |
| agy 本地监听 | `127.0.0.1:64860`、`127.0.0.1:64861`（language server） |
| `agy remote-control status` | `Daemon status: not registered` |
| 交互桌面 cmdkey | 有 `LegacyGeneric:target=gemini:antigravity` |
| SSH 会话 cmdkey | `Currently stored credentials: * NONE *` |
| token 文件 | 修复前**不存在**；2026-11-30 由 keyring 导出后存在（641 B，见第四节） |

### SSH 直连失败的原始报错（节选）

```text
Authentication required. Please visit the URL to log in:
  https://accounts.google.com/o/oauth2/auth?...redirect_uri=https%3A%2F%2Fantigravity.google%2Foauth-callback...
Waiting for authentication (timeout 60s)...
Or, paste the authorization code here and press Enter:
Error: authentication timed out.
exit=1
```

> 说明：agy 是**先做认证检查、后读 prompt**；认证没过就不会进入模型调用。不是 prompt/flag 的问题。

---

## 三、方案 A：交互式计划任务桥（备用路径）

原理：计划任务的 principal 用 `LogonType=Interactive`，任务在用户已登录的桌面会话中运行，和手动开 PowerShell 完全同权限/同凭据环境；agy 因此能读到 `gemini:antigravity` 凭据并自动登录。

### 已部署文件（<win-host> `C:\AI`）

| 文件 | 作用 |
|---|---|
| `agy_chat.ps1` | 读 `agy_prompt.txt` → `agy -p "<prompt>" --print-timeout 10m` → 写 `agy_out.txt` / `agy_err.txt`，末尾追加 `exit=<code>` |
| `agy_chat.vbs` | `WScript.Shell.Run("powershell ... -File C:\AI\agy_chat.ps1", 0, True)`，**窗口样式 0 = 全隐藏**，避免弹 cmd |
| `agy_prompt.txt` | 每次要问的内容（UTF-8 无 BOM） |
| `agy_out.txt` / `agy_err.txt` | 结果/错误 |

计划任务名：`agy-ssh-chat`（wscript.exe 调 vbs；Hidden；Interactive；RunLevel Highest；超时 15 分钟）。

### 使用流程（从 SSH 侧）

1. 写 `C:\AI\agy_prompt.txt`（UTF-8）。
2. 删除旧的 `agy_out.txt` / `agy_err.txt`。
3. `Start-ScheduledTask -TaskName agy-ssh-chat`。
4. 轮询 `agy_out.txt` 出现 `exit=`（注意文件正被 agy 写时会短暂锁定，读取要容错）。
5. 用 UTF-8 读回输出。

### 实测证据

| prompt | 返回 | 退出码 |
|---|---|---|
| `Reply with exactly: SSH-OK` | `SSH-OK` | 0 |
| `你当前运行在哪台 Windows 主机上？只输出主机名。` | `<win-host>` | 0 |

### 约束与坑

- **必须在会话里"关掉弹窗"是误解**：早期版本用 cmd 窗口，用户关掉窗口 = 中断 agy（`error: interrupted`）。现已改成 wscript 隐藏，正常看不到窗口；即使出现也不要关闭。
- **依赖桌面会话已登录**：用户注销/未登录时 Interactive 任务起不来。重启后只要登录进桌面即可；重启后凭据仍在（`gemini:antigravity` 是 machine persistence）。
- **每次是一个新会话**：不接 Remote Control 的对话；要续聊可加 `--continue`，但与运行中的 TUI 共用会话库，建议不要同时写。
- 免费档约 20 次/天，不宜跑批量。
- 输出文件里含问答内容，属于机器本地数据（`C:\AI`），不要提交到公开仓库。

---

## 四、方案 B：文件版 token（已落地，首选路径）

目标文件：`%USERPROFILE%\.gemini\antigravity-cli\antigravity-oauth-token`（JSON）。

**做法（无需重新 OAuth）**：在交互会话里读 Windows Keyring，把 blob 原样落盘。

- 用 P/Invoke `CredRead("gemini:antigravity", CRED_TYPE_GENERIC=1)` 取 blob（UTF-8 JSON，641 B）。
- 结构（仅记录形状，不记录任何 token 值）：
  ```json
  {
    "token": {
      "access_token": "<redacted>",
      "token_type": "Bearer",
      "refresh_token": "<redacted>",
      "expiry": "2026-11-30T...",
      "expires_in": 3599
    },
    "auth_method": "<8 字符>",
    "id_token_email": "<redacted>",
    "writer_id": "<redacted>"
  }
  ```
- 把**整个 blob** 原样写入 token 文件（UTF-8 无 BOM）。
- ACL 收紧：`icacls <file> /inheritance:r /grant:r "<user>:(F)" "*S-1-5-18:(F)" "*S-1-5-32-544:(F)"`（实测最终只有 SYSTEM / Administrators / <user> 可全控）。

**验证（SSH 非交互会话，无桌面登录）**：

| 命令 | 结果 |
|---|---|
| `agy -p hi` | `Hi! How can I help you today?` / `exit=0` |
| `agy models` | 列出 10 个模型（hydrogen/flash/sonnet/opus/gpt-oss）/ `exit=0` |

**未验证/观察项**：access token 过期后，agy 是否会用 refresh_token 自动续期并写回文件。若失效，重跑一次交互导出（`C:\AI\agy_export_token.ps1`，经隐藏任务在桌面会话执行），或按官方 OAuth 粘贴 code 重新登录。

**安全**：token 文件含 refresh token → 不复制到仓库/聊天；导出用的候选文件已删除，仅保留 profile 下这一份（已 ACL）。备份脚本 `C:\AI\agy_export_token.ps1` / `agy_export.vbs` 不含密钥，可保留复用。

---

## 五、方案 C / D：内置的两条"远程"路线及边界

### C. Remote Control（浏览器控制正在跑的会话）

- 会话内执行 `/remote-control` 会生成 `https://antigravity.google.com/r/<session>-v2?p=<token>`，在另一设备浏览器打开即可继续该对话（要求同一 Google 账号 + 能访问 Google）。
- 常驻守护：`agy remote-control start`（`--name` 设实例名、`--session` 仅登录会话有效），`status` / `stop` 管理。本机实测 daemon `not registered`，per-session 方式可用。
- 适合"人在外面用浏览器接管"，不适合脚本/无浏览器自动化，因此不作为脚本自动化的主路径。

### D. ConversationService 本地 HTTP API（可编程管理会话）

来源：agy 内置 skill `conversations`（`%USERPROFILE%\.gemini\antigravity-cli\builtin\skills\conversations\SKILL.md`）。

- 地址：`http://$ANTIGRAVITY_LS_ADDRESS/product.v1.ConversationService/<Method>`。
- 头：`Content-Type: application/json`、`Connect-Protocol-Version: 1`、`x-antigravity-csrf-token: $ANTIGRAVITY_CSRF_TOKEN`。
- 方法：`CreateConversation`（可带初始 `prompt`）、`ListConversations`、`GetConversation`、`UpdateConversation`（重命名/归档/置顶/标签）、`DeleteConversation`。
- **限制**：没有"向已有会话追加一条消息"的文档化方法；`CreateConversation` 只能带初始 prompt。因此它适合"程序化开新会话/整理会话"，**不能替代**向正在运行的 TUI 会话发消息。
- `ANTIGRAVITY_LS_ADDRESS` / `ANTIGRAVITY_CSRF_TOKEN` 只在 **agy 的 agent 子 shell** 里可见；从外部 SSH 进程拿不到。本机实际监听为 `127.0.0.1:64860/64861`。

---

## 六、对 agy 原始调研的纠正

| agy 原文断言 | 实测结论 |
|---|---|
| 「`netstat` 无输出，22 端口未监听」 | **错**。实测 `0.0.0.0:22` / `[::]:22` 在监听，本文就是经 22 端口 SSH 进来写的 |
| 「SSH 里 `agy --resume <id> -p "..."` 就能发 prompt」 | **导出 token 文件前不成立**（先卡认证）；导出后 SSH 直跑 `agy -p` 已实测成功 |
| 「`agy remote-control status` → daemon not registered」 | **对** |
| 「避免同一会话同时从本地 UI 和 SSH 写」 | **对**（会话库并发风险） |
| 「Get-Service / Get-WindowsCapability 需提权」 | 对沙箱上下文成立；正常 SSH 管理员会话可直接查（本文即如此） |

---

## 七、事故记录：OpenSSH 半安装 → 重启后 sshd 服务消失（2026-11-30）

- **前置状态**：`Get-WindowsCapability` 显示 `OpenSSH.Server = InstallPending`；`sc.exe config sshd start= auto` 报 `1072: 服务已被标记为删除`；服务当时仍在跑。
- **处理**：`DISM /online /add-capability /capabilityname:OpenSSH.Server~~~~0.0.1.0 /norestart` 成功（exit 0），但 `CBS_RebootPending=True`，必须重启。
- **重启后**：组件变为 `Installed`，但 `Get-Service sshd` 报「找不到服务」——旧服务在重启时被真正删除，Capability 安装**没有**重建服务。首版开机自愈只重跑 DISM（已 Installed，空转），SSH 失联约 10 分钟。
- **恢复**：`C:\Windows\System32\OpenSSH\` 下**没有** `install-sshd.ps1`（该版本未附带），改用：
  ```powershell
  sc.exe create sshd binPath= "C:\Windows\System32\OpenSSH\sshd.exe" start= auto DisplayName= "OpenSSH SSH Server"
  sc.exe description sshd "OpenSSH SSH Server"
  Set-Service sshd -StartupType Automatic
  Start-Service sshd
  ```
  随后 `Get-Service sshd` = `Running/Automatic`、22 端口 `0.0.0.0/::` 在听；防火墙规则 `OpenSSH SSH Server (sshd)`（Inbound/Allow）已存在。
- **自愈任务升级**：`sshd-boot-ensure`（SYSTEM / AtStartup）现在按序执行：服务缺失 → 尝试 `install-sshd.ps1`（存在时）→ `sc create`；随后 `Set-Service Automatic`、补防火墙、`Start-Service`，循环 10 分钟，日志 `C:\AI\sshd_boot_ensure.log`。手工触发一次已验证日志为 `sshd running`。
- **教训**：**「组件 Installed」≠「服务存在」**。Windows 服务被标记删除后，重启会真的删除它；Capability 安装不会自动重建服务，必须显式注册。
- **另一个坑**：<win-host> `AutoAdminLogon=0`，重启后停在登录界面。SSH/sshd 不依赖桌面登录；但 `agy` 的交互式任务桥依赖桌面会话，需先用 RustDesk 登录 `<user>` 才能恢复。

## 八、来源

- 官方 headless 文档（"Headless mode uses your cached credentials / authenticate once with an interactive agy session first"）：<https://antigravity.google/docs/cli/headless>
- Google 官方论坛同类问题（已登录仍报 Authentication Required）：<https://discuss.ai.google.dev/t/authentication-required-error-while-aleready-authenticated-on-mac/116483/28>
- 社区整理的凭据存储（keyring service `gemini` / account `antigravity`；文件回退 `~/.gemini/antigravity-cli/antigravity-oauth-token`；`AGY_HOME`/`AGY_TOKEN_FILE`）：<https://github.com/agentproto/ts/blob/318b1e23a48dc8541183cbe803149236cb40e095/adapters/antigravity/SECRETS.md>
- agy direct-worker 说明（认证方式与 profile 隔离）：<https://docs.aiwg.io/pages/providers--antigravity-direct.html>
- 中文社区排查帖：<https://linux.do/t/topic/1719743/9>
- 原始机器记录：<win-host> `C:\AI\ssh_agy_remote_control_notes.md`（agy 于 2026-11-29 21:24 生成）

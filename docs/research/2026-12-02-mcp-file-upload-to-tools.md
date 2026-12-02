---
okf: v0.1
type: Reference
title: MCP「聊天上传文件→工具处理」现状调研（2026-12）
description: MCP 文件上传标准（File Uploads WG / SEP-2356 / SEP-2631）、ChatGPT 专有 openai/fileParams 契约与坑、各家客户端可移植性，以及 FAC + ChatGPT 网页版做 Cost Review 上传 Excel 的可行路线
tags: [mcp, file-upload, chatgpt, fac, openai-file-params, sep-2356, sep-2631, research]
timestamp: 2026-12-02
---

# MCP「聊天上传文件 → 工具处理」现状调研（2026-12）

> **缘起**：要把 EN「Tongtool Cost Review」的两个上传按钮（上传通途订单Excel / 上传通途库存Excel）搬到 **ChatGPT 网页版** 里用，用户期望"在聊天框直接传 Excel → 处理 → 拿回 Excel"，而不是先去 EN 上传。
> **一句话结论（2026-12-02 已用 PoC 坐实）**：MCP 层面文件输入仍在标准化（File Uploads WG / SEP-2356 / SEP-2631），**不是可移植能力**；但 **ChatGPT 网页版有一条专有且已验证可用的路径** `_meta["openai/fileParams"]`——用户在聊天框上传文件，ChatGPT 把**文件引用**（`download_url`+`file_id`+`file_name`）传给工具，工具在服务器端 `download_url` 把字节拉下来。**FAC 本体不实现这条**（issue #180 deferred），所以「FAC + ChatGPT」现状走不通；**但自建一个极简 MCP 已验证端到端可用**（见第 7 节实证）。

---

## 1. MCP 标准现状

- **File Uploads Working Group** 已成立：Lead **Den Delimarsky（Anthropic）**，成员含 **Nick Cooper（OpenAI）**、Olivier Chafik（Anthropic）。Charter 2026-04-23；2026-10-21 把「文件下载」纳入次要范围。
- 目标是：在 tool input schema / elicitation schema 上**声明式**地标记"文件输入"，由 host 弹原生文件选择器并把内容传给 server；同时规定 wire 编码。**下载方向**（server→client 的大文件/需鉴权文件）是次要目标；**小文件 server→client 已由 Resources / `BlobResourceContents` 覆盖**（这正是报表能"返回 Excel"的基础）。
- 两个提案：
  - **SEP-2356（Draft，工作组锚定它）**：Tool 增加 `inputFiles`、elicit 增加 `requestedFiles`，可带 `accept`/`maxSize`。支持 `fileInputs` 能力的客户端把用户选的文件编码成 **RFC 2397 base64 data URI 内联**在参数里：`data:<mediatype>;name=<filename>;base64,<data>`。schema 仍是 `{type:string, format:uri}`，**不支持`的客户端只当普通字符串**（向后兼容）。**面向小/中文件**。
  - **SEP-2631（File Objects and Transfer，by caseychow-oai）**：**先授权上传、再在工具参数里传 `mcp-file://` URI**（预签名 URL 带外上传，字节不进 JSON-RPC）。方法名 `files/authorizeUpload`/`authorizeDownload`（**尚未定名**）。有资料称其 2026-10 被关闭、改由工作组的**实验性扩展**承接（复用其 file URI/digest 但会有 breaking change）。
- **状态判断**：**均未进入正式 spec**。官方口径"当前不要把文件输入当作普遍支持"。**大文件（如几 MB 的 Excel）基础路线（SEP-2631 带外）仍是实验性**。

## 2. ChatGPT 专有路径（MCP Apps / 自定义连接器）

ChatGPT 在通用 MCP Apps 之上加了自己的文件扩展（**host-specific，非共享方法，必须特性探测**）：

- **工具级文件参数 `_meta["openai/fileParams"]`**：列出"顶层工具入参里哪些是文件"。声明的字段是 **object**：`download_url`、`file_id`，可选 `mime_type`、`file_name`（**snake_case**），前两个必填：

  ```json
  {
    "name": "analyze_invoice",
    "inputSchema": {
      "type": "object",
      "properties": {
        "file": {
          "type": "object",
          "properties": {
            "download_url": {"type": "string"},
            "file_id": {"type": "string"},
            "mime_type": {"type": "string"},
            "file_name": {"type": "string"}
          },
          "required": ["download_url", "file_id"],
          "additionalProperties": false
        }
      },
      "required": ["file"]
    },
    "_meta": {"openai/fileParams": ["file"]}
  }
  ```

  运行时 ChatGPT **注入文件对象**（含这些字段）；工具**在服务器端 fetch `download_url`**（**临时 bearer URL**，勿记录/回传/当永久地址）；`file_id` 是持久句柄，可经 `getFileDownloadUrl` 换新临时 URL。
- **Widget 侧 API**：`window.openai.uploadFile(file,{library?})` → fileId；`selectFiles()`；`getFileDownloadUrl({fileId})` —— 均为 ChatGPT 扩展，必须能力探测 + 保留 fallback（签名上传链接/浏览器上传页）。
- **已知坑 / 限制**（真实经验）：
  - **2026-10 回归**：自定义 MCP 连接器读文件返回 `{}`（Gitea/Nextcloud/Linear 等）；**workaround：JSON 字段名不要叫 `content`，改成 `text`/`file_content`**。
  - **模型到底传对象还是字符串 file_id 有冲突报告**：有说 Actions 层把文件参数归一成 `string | null`（模型只传 file_id）。→ **必须实测确认**。
  - **仅网页版可用**；官方 MCP 支持档位 Business/Enterprise/Edu（Pro 只读/fetch），Plus 实战可行但非官方承诺。

## 3. 其他客户端（可移植性）

- **Claude Desktop / Cursor**：**无**"用户附件直接进工具"的原生通道；常见做法是 clipboard / filesystem MCP server（读剪贴板或磁盘文件）。ChatGPT 的文件助手是 host 扩展，**不能假定 Claude 也有**。
- 结论：想做跨 host，得用"签名上传链接 + 服务端落地"这类**与 host 无关**的方案，或 capability-check + fallback。

## 4. 对本项目的判定（FAC + ChatGPT 网页版，Cost Review 上传 Excel）

- **FAC 工具只认 `file_url`/`file_id`（文件必须已在 EN 上）**；FAC 的 MCP 层（协议 `2025-06-18`）**不产出 `_meta["openai/fileParams"]`**，也没有把聊天上传的二进制接进来的工具。
- FAC 仓库 **issue #180**（closed）维护者原话：MCP 不能传文件，base64 会爆 token/截断即坏，**deferred**。FAC 的 `attach_chat_file`(#289)/会话附件(#288) 是 **FACO 内部聊天**的，不是外部 MCP。
- ⇒ **现状：ChatGPT 网页版「聊天上传 .xlsx → FAC 工具处理」不可行**。
- **返回 Excel 方向**没问题：小文件用 Resources/File（报表 `format=excel` 已实测可用）；注意上面 `content`→`text` 的坑。

### 落地路线（三选一）
- **A. 自建极小 MCP（推荐先 PoC）**：专门给 Cost Review 用，工具声明 `_meta["openai/fileParams"]`，收文件引用→服务器端 `download_url` 取字节→调 EN REST `process_order_excel_for_costs`（base64 进出）→把结果 Excel 存 EN File→回 `file_url`。**不动 FAC**，风险可控。
- **B. 扩展 FAC**：让自定义工具能在 `tools/list` 里带 `_meta["openai/fileParams"]` 并处理文件引用。要改 FAC（上游/打补丁）。
- **C. 走 FACO（EN 内聊天）**：原生 file_id/附件，今天可用；但入口在 EN，不是 ChatGPT。

## 5. PoC 方案（先验证，再定型）

目的：**用一次实验坐实"ChatGPT 连接器到底传不传文件引用"**（这是所有路线的前提）。
1. 搭一个**极简远程 MCP**（HTTP/SSE，OAuth 或 Bearer），只有一个工具 `probe_file_upload`，其 inputSchema 按上面的 `_meta["openai/fileParams"]` 声明 `file` 参数。
2. 工具执行时：把收到的参数原样写日志（是对象还是字符串 file_id？是否含 `download_url`？），并尝试服务器端 `GET download_url`（记录 status/字节数/前若干字节），返回一个小结（字段名用 `text`/`file_content` 规避 `{}` 回归）。
3. 在 **ChatGPT 网页版**（开发者模式）加该 connector，上传一个真实 `.xlsx`，观察日志与返回。
4. 判定：
   - 若收到可用 `download_url` 且能下载 → **走 A（自建 MCP）**，把 Cost Review 两个按钮包成工具。
   - 若只给 file_id 且 `getFileDownloadUrl` 在服务端不可用 → 需在连接器/Apps 层补，或回 C/REST。

## 6. 原始来源

- MCP File Uploads Working Group Charter — https://modelcontextprotocol.io/community/working-groups/file-uploads
- SEP-2356 Declarative File Inputs（Draft）— https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2356
- SEP-2631 File Objects and Transfer — https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2631
- mcp-upload（SEP-2631 ticket/URI 参考实现，"文件不进 MCP"）— https://pypi.org/project/mcp-upload/1.1.1/
- ChatGPT 文件处理（`openai/fileParams`、widget API、端口化提醒）— https://sunpeak.ai/blogs/file-uploads-mcp-apps/
- ChatGPT 文件处理实测（uploads/downloads/跨 host）— https://sunpeak.ai/blogs/testing-file-handling-mcp-apps/
- OpenAI 社区：chat 生成文件发给 MCP — https://community.openai.com/t/how-to-send-file-generated-in-chat-to-mcp-server/1365335
- OpenAI 社区：工具文件入参（被归一成 file id 的报告）— https://community.openai.com/t/file-input-parameters-to-tools/1371839
- OpenAI 社区：MCP 读文件返回 `{}` 的回归与 `content`→`text` workaround — https://community.openai.com/t/chatgpt-mcp-file-reads-return-empty-objects-across-gitea-and-nextcloud-integrations/1406893
- FAC issue #180（维护者 deferred：MCP 不能传文件）— https://github.com/buildswithpaul/Frappe_Assistant_Core/issues/180
- FAC PR #289 `attach_chat_file`（FACO 聊天附件，非外部 MCP）— https://github.com/buildswithpaul/Frappe_Assistant_Core/pull/289

## 7. PoC 实证（2026-12-02，已跑通）

为验证"ChatGPT 聊天上传文件 → MCP 工具拿字节"，在**测试 VPS**（`api.vilavi.cn`）自建了一个极简 MCP（`/mcp-probe`，单工具 `probe_file_upload`，声明 `_meta["openai/fileParams"]=["file"]`，无副作用只记日志），在 **ChatGPT 网页版**加为连接器（现只支持 `OAuth` / `无需身份验证`，PoC 用"无需身份验证"）上传真实通途订单 Excel，结果：

- ChatGPT **把 `file` 传成对象**（实测 `received_type=dict`，`file_keys=["download_url","file_id","file_name"]`，`mime_type` 为 null）。
- `file_id` 形如 `sediment://file_...`（ChatGPT 内联文件句柄）；`download_url` 形如 `https://oaisdmntprwestus.blob.core.windows.net/files/.../raw?...`（**Azure Blob**，带 SAS 时效）。
- 服务器端 `download_url` 下载：**HTTP 200，3,273,418 字节**，`sha256=f63dfa10…`，首 4 字节 `504b0304`，`file` 判定 **Microsoft Excel 2007+**。

**结论**：`openai/fileParams` + 服务器端下载**端到端可行**（自建 MCP 路线 A 成立）。两个工程注意点：① ChatGPT 现只接受 **OAuth / 无鉴权**（Bearer 令牌入口已取消，生产写入工具必须走 **OAuth**）；② `download_url` 是外部 Azure Blob（带时效 SAS），SSRF 防护应"拒绝私网 IP"而非按域名白名单（PoC 曾因白名单少了 `*.blob.core.windows.net` 被拦）。

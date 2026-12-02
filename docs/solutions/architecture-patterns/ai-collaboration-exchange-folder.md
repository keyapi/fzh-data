---
okf: v0.1
type: Reference
title: 多 AI 共用 Drive 的协作交换区协议
date: 2026-12-02
category: architecture-patterns
module: google_drive_permissions
problem_type: architecture_pattern
component: tooling
severity: medium
applies_when:
  - "两个 AI（网页版与本地）需要交换草案、评审或事实更正，用户不想当传声筒"
  - "多个 Agent 可能同时读写同一批 Drive 文件"
  - "需要区分「协作产物」与「权威知识」"
tags: [multi-agent, google-drive, collaboration, single-writer, concurrency]
---

# 多 AI 共用 Drive 的协作交换区协议

## Context

一个网页版智能体负责整理规则草案，本地 Claude 负责核验与事实更正。两者看不到
彼此的对话上下文，用户被迫来回粘贴长回复，效果很差（模型会把面向人的口语回复
当成事实来源）。

解决方案是在共享 Drive 里开一个**固定结构的协作交换区**，双方直接读写文件。

## Guidance

**1. 交换区必须显式声明为非权威。**

`00_README.md` 写明：本区不构成决策，不得作为"已批准/已实施"的证据，也不当知识库。
任何进入交换区的内容，权威性仍在正式规则文件里。

**2. 固定文件名 + 稳定 ID，原地更新。**

不要产生 `final` / `latest` / `v2` 副本。典型五件套：

- `00_README.md` — 协议本身
- `10_<规则>-current-draft.md` — 当前草案（原地更新）
- `20_DECISIONS.md` — 决策台账，只有明确批准才能改状态
- `30_<外部方>-NOTES.md` — 外部方写评审与事实更正
- `40_<本方>-review-current.md` — 本方写审阅说明

**3. 一个文件一个写者。**

并发覆盖没有任何提示。必须按文件分工：`30_` 只由外部方写，`40_` 只由本方写，
`10_` 只由被指定的那一方写。这条要写进 README，不靠自觉。

**4. 写前读基线，不一致就放弃。**

每次写入前取目标文件当前 `md5Checksum`，与本次读取时的基线比对；不一致就**不写**，
改为在自己的文件里记 `CONFLICT`。

**5. 写入用追加，每次带批次号和基线。**

建议格式：

```
## 日期 批次 N · 主题
- Writer / Base md5 / Type(FACT|PROPOSAL|FINDING|CONFLICT)
- Summary / Requested change / Decision impact
- Write-back validation
```

**6. 写后回读，逐字节比对。**

只记录"已更新"不算验证，必须 `get_media` 回读并比对字节。

## Why This Matters

- 聊天转述会丢失约束条件，模型容易把口语结论当成既定事实；
- Drive 是覆盖写，没有冲突合并，双方同时追加会静默丢一方内容；
- 交换区和知识库混用，会让"草案"被当成"现行规则"检索出来。

## When to Apply

- 任何"两个模型接力完成一件事"的场景；
- 用户开始说"我把你的回答贴给它"的时候——这是该建交换区的信号。

## Examples

写前基线校验：

```python
meta = files.get(fileId=NOTES, fields="md5Checksum").execute()
if meta["md5Checksum"] != base_md5_from_my_read:
    raise Conflict("对方已改动，停止覆盖")
```

## Prevention

1. 交换区建好后，双方都先读 README，再动手。
2. 每次写前重新取 md5，不缓存上一次的。
3. 不把长期记忆/聊天历史当知识存放地——这一点必须写进交换区协议与固定指令。
4. 定期把交换区里已成结论的内容**搬进正式规则文件**，交换区本身不承担权威职责。

## Related

- `docs/solutions/developer-experience/google-drive-file-lists-but-404.md` — 同一对象的读写异常与 ID 处理
- `docs/solutions/workflow-issues/dingtalk-group-intake-to-drive.md` — 收件箱与知识区的边界

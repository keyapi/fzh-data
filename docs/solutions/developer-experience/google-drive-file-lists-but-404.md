---
okf: v0.1
type: Reference
title: Google Drive 文件「能列出、能下载、API 读写 404」的排查
date: 2026-12-02
category: developer-experience
module: google_drive_permissions
problem_type: developer_experience
component: tooling
severity: medium
applies_when:
  - "Drive 上某个文件出现在列表里，但 get / get_media / update 返回 404"
  - "准备对共享 Drive 上的规则文件做原地覆盖，需要保证文件 ID 不变"
  - "同一服务账号对多数文件正常，只有个别文件异常"
tags: [google-drive, file-id, service-account, troubleshooting, case-sensitivity]
---

# Google Drive 文件「能列出、能下载、API 读写 404」的排查

## Context

需要原地修改共享 Drive 根目录上的规则文件 `AGENTS.md`（固定指令里硬编码了它的文件 ID，换 ID 要改智能体配置，代价高）。

现象互相矛盾：

- `files.list` 能看到它，名称、大小、修改时间正常；
- 账号本人从网页能打开、能下载；
- 但服务账号对它调用 `files.get`、`get_media`、`files.update` 全部返回
  `404 File not found`。

同一会话里，目录下另外两个文件（不同所有者）读写都正常。

## Guidance

**1. 先做对照实验，再归因。**

拿一个**同类型、同所有者**的文件做对照。本次对照中，另一个同样由服务账号拥有的
`index.md` 原地更新成功，说明"服务账号没有配额 / 机器人拥有的文件改不了"这个
假设不成立。

**2. Drive 文件 ID 区分大小写，且必须从 API 响应直接取。**

本次排查中，把 ID 从响应里凭肉眼抄进代码，替换一直匹配不到；改用
`re.findall(r"[A-Za-z0-9_-]{28,40}", text)` 按前缀提取后一次生效。不要手抄 ID，
也不要在字符串替换里手写长 ID 字面量。

**3. 修不好就换文件，不要执着于原地修。**

确认对象已不可读写（且删除权限也不在自己手里）时，正确路径是：

1. 用现有正文生成一份新文件（新 ID）；
2. 把规则文件内部的自引用 ID、以及所有引用它的文档，一起改成新 ID；
3. 请所有者删除旧文件（并提醒不要从回收站恢复）。

**4. 结论要标"未确证"。**

本次最终也没能证明根因（既不是所有权、也不完全是大小写）。对外只说现象和
绕行方案，不要把猜测写成结论。

## Why This Matters

错误归因会直接导致错误建议。本会话先后给出过两个错误结论：

- "服务账号拥有的文件永远改不了" → 会诱导用户重建整个目录树；
- "ID 里是小写 h" → 基于一次有缺陷的字节比对，实际并不成立。

两次都被对照实验或后续替换结果否掉。若用户照做，代价是重建目录、迁移文件、
重新配置智能体。

## When to Apply

- 对共享 Drive 上的**唯一权威文件**做原地更新之前；
- 出现"列表有、下载有、API 404"的组合症状时；
- 任何准备输出"这个文件不可修改 / 不可访问"结论的时候。

## Examples

把 ID 从响应里正则取出再替换，而不是手写：

```python
import re
PAT = re.compile(r"[A-Za-z0-9_-]{28,40}")
old_ids = sorted(set(PAT.findall(text)))
text = PAT.sub(new_id, text)
assert new_id in text and not any(i.startswith("1Ni6") for i in PAT.findall(text))
```

对照实验的最小形式：

```python
# 同一身份，换一个同类文件，验证读写是否正常
probe(other_same_owner_file)   # 能读写 → 不是权限/所有权问题
```

## Prevention

1. 任何"不可修改 / 不可访问"结论，必须先有一次**对照实验**。
2. 文件 ID 一律从 API 响应取值，不手抄、不在代码里手写长字面量。
3. 关键规则文件尽量由**人类账号**创建并持有，自动化只写入内容；
   同一对象避免被多个身份交替改写。
4. 改完必须回读正文并逐字节比对，而不是只看返回的 `modifiedTime`。

## Related

- `docs/solutions/architecture-patterns/ai-collaboration-exchange-folder.md` — 多 AI 共用 Drive 时的单写者与基线校验
- `google_drive_permissions/AGENT_HANDOFF.md` — 服务账号与 Drive 操作入口

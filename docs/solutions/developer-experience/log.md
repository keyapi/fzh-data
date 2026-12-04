---
okf: v0.1
type: Log
title: developer-experience — 变更日志
tags: [solutions, developer-experience, log]
---

# developer-experience 变更日志

## 2026-12-04

- **新增**: `orca-worker-dispatch-and-keytest-branch-drift.md` — Orca worker 派发常 `turn_start_unobserved`，用 `send --to dispatch:<id> --type handoff` 投递指针；auto-release 后 reopen 常失败 → 新起 worker。key_test 发布标准是 prod `git pull main`，切 main 前必须确认 main ⊇ prod 当前分支（否则丢 supply/usnj 页面）；DB 脚本停用单独 SQL、JS 改 clear-cache。

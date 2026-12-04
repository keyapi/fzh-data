---
okf: v0.1
type: Reference
title: Orca Codex worker 派发交付的坑 + key_test 发布(prod 应拉 main、切前确认超集)
date: 2026-12-04
category: developer-experience
module: en_api
problem_type: developer_experience
component: tooling
severity: medium
applies_when:
  - "用 Orca 派发 Codex/Claude worker 做评审/改代码，worker 起了但没开始干活"
  - "要把改动发到 EN 生产(key_test app)，纠结 prod 该拉哪个分支"
tags: [orca, codex, worker, orchestration, key_test, git-merge, deploy]
---

# Orca Codex worker 派发交付 + key_test 发布分支

## Context
本仓常用 Orca 把“评审/实现”派给 Codex worker。同时 EN 生产的前端/后端改动落在 `keyapi/key_test` 这个 app 仓库（测试机 `/home/frappe/frappe-bench/apps/key_test`，prod 同名目录）。这条记录两类反复踩到的坑。

## Guidance

### A. Orca worker 派发/交付
- `orca orchestration worker-start --from <coordinator_terminal> ... --spec-file <file>` 经常返回 `turn_start_unobserved`（任务投递了但 Codex 没开始、终端停在 `›` 空提示符）。**不要重发或放弃**：用
  `orca orchestration send --from <coordinator_terminal> --to dispatch:<dispatchId> --type handoff --body "请读取并严格执行 <spec文件>"`
  投递一个“指针”即可让它开跑（本身会话不在 Orca 终端里时，`--from` 必须有；可先 `orca terminal create --worktree current` 拿到自己的 handle）。
- worker 完成即 **auto-release**；再 `send` 会尝试 reopen，常报 `terminal_create create_failed`。**reopen 失败就新起一个 worker**，把上下文（要读的文件、目标）写进新 spec，别反复 retry 同一 dispatch。
- 评审 worker 在 `--worktree current`（=主检出）可 SSH 只读测试/生产，也能把评审报告写到工作区文件；让它“先实测再下结论”（例：直接对生产大单逐行调用 `get_supporting_item` 统计候选分布），比纯推理可靠。

### B. key_test 发布——prod 应拉 main
- 标准：**prod `git pull` main**。但实测出现过 prod 检出 `feature/…` 分支、**main 落后甚至缺页面**（如缺 `page/supply_planning/*`、`page/usnj_workbench_step1/*`）。**不能直接切 main**，否则生产丢功能。
- 顺序：
  1. 确认 **main ⊇ prod 当前分支**：用临时 worktree 从 `origin/main` 合入 prod 在跑的分支；
  2. 校验：目标页面文件在、`hooks.py` 仍注册相关 JS、`node --check` 通过；**若同一文件两分支各追加过相同内容（重复提交），合并后要保证只有一份**（grep 标记计数=1）；
  3. push `origin/main`；
  4. prod：`git switch main` → `git pull --ff-only origin main`（未跟踪文件按需备份/`stash -u`，别 `clean`）。
- **DB 数据改动不在 git**：如停用某 `Client Script`（enabled=0）必须单独 SQL 处理；改 `public/js` 靠 `bench clear-cache`+浏览器刷新；切分支若含 `.py` 变更需 `bench restart`（**restart 撞长任务会挂起**，慎）。
- `bench execute` 的 `--kwargs` 是 **Python 字面量**（`True` 不是 `true`）；查中文名 SQL 用 base64 管道避免 shell 反引号/引号被吃。

## Why This Matters
不按此：worker 卡住浪费轮次；prod 切 main 丢 supply/usnj 页面；漏停 DB 脚本 → 双按钮；`--kwargs` 写错/反引号被吃 → 删除/查询失败。

## When to Apply
- 用 Orca worker orchestration 做评审/实现时。
- 把 key_test（EN 生产 app）改动发生产前。

## Examples
- 派 worker：`worker-start --from <term> --agent codex --spec-file …`；若 idle → `send --to dispatch:<id> --type handoff --body "请读…"`。
- 合并校验：`git merge origin/feature/...` → `grep -c <marker> <file>`（=1）→ `node --check` → push main。
- prod：`git switch main && git pull --ff-only origin main`；`UPDATE tabClient Script SET enabled=0 WHERE name=...`；`bench clear-cache`。

## Related
- `.agents/skills/erpnext-wo-audit/SKILL.md`（EN 生产 API 与子表查询铁律）
- `docs/solutions/workflow-issues/en-sales-order-companion-button-to-app.md`（本次配套物料按钮）
- `docs/solutions/developer-experience/git-worktree-branch-upstream-tracks-main.md`

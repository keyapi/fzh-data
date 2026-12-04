---
okf: v0.1
type: Index
title: developer-experience — 文档索引
tags: [developer-experience, index]
---

# developer-experience

| 你需要... | 读这个 |
|----------|--------|
| 用 Orca 派 Codex worker（起了不干活 `turn_start_unobserved` / reopen 失败）；key_test 发生产应拉 main、切前确认 main 是超集 | [orca-worker-dispatch-and-keytest-branch-drift.md](orca-worker-dispatch-and-keytest-branch-drift.md) |
| 钉钉 aflow 导出报 `FORM_NOT_FOUND` / 日期控件超时（表单改名、选择器漂移） | [dingtalk-aflow-export-ui-drift.md](dingtalk-aflow-export-ui-drift.md) |
| Windows worktree 的 `CLAUDE.md` 是 symlink 还是 stub（开发者模式 / `core.symlinks` / `setup.ps1` 在哪儿跑） | [windows-worktree-claude-md-symlink.md](windows-worktree-claude-md-symlink.md) |
| 新分支的 upstream 被指成 `main`（裸 `git push` 会往哪推 / `branch.autoSetupMerge`） | [git-worktree-branch-upstream-tracks-main.md](git-worktree-branch-upstream-tracks-main.md) |
| WorkBuddy 接公司 new-api 自定义模型（useCustomProtocol=false + url 带 /v1） | [workbuddy-custom-model-newapi-config.md](workbuddy-custom-model-newapi-config.md) |
| 给 Cursor 安装通途 MCP（无安装提示 / `.cursor/` gitignore） | [cursor-tongtool-mcp-registration.md](cursor-tongtool-mcp-registration.md) |
| Windows Codex/Cursor：`&&`、GBK/UTF-8、env_doctor | [windows-codex-powershell-utf8.md](windows-codex-powershell-utf8.md) |
| Codex Desktop 更新后安装失败与对话恢复 | [codex-chatgpt-windows-setup-config-recovery.md](codex-chatgpt-windows-setup-config-recovery.md) |
| WSL2 Docker VHDX 磁盘优化 | [windows-wsl-docker-disk-optimization.md](windows-wsl-docker-disk-optimization.md) |
| 要改同事的 Colab notebook 代码（.ipynb 走 Drive API、cell 备份、写完怎么自证"只动了一格"、并发守卫、内嵌私钥） | [colab-notebook-drive-api-editing.md](colab-notebook-drive-api-editing.md) |
| Colab/notebook 打包报 `zip error: Nothing to do!` 或 `FileNotFoundError: Cannot find file`（`!zip` 被空格分词） | [colab-shell-out-filename-spaces.md](colab-shell-out-filename-spaces.md) |
| `gh pr edit` 报 `Projects (classic) is being deprecated` 且标题没改成（改 PR 要走 `gh api PATCH`；管道会掩盖退出码） | [gh-pr-edit-projects-classic-workaround.md](gh-pr-edit-projects-classic-workaround.md) |
| 用 gspread 插列/行把表搞乱了（`insert_cols` 把「行」当「列」） | [gspread-insert-cols-rows-as-columns.md](gspread-insert-cols-rows-as-columns.md) |
| `claude -p` 长提示词在 Windows 上失败（argv 32K 上限，必须走 stdin） | [claude-headless-long-prompt-stdin.md](claude-headless-long-prompt-stdin.md) |
| 在 worktree 里注册 Windows 计划任务，合并/删 worktree 后任务失效 | [windows-schtasks-worktree-path-trap.md](windows-schtasks-worktree-path-trap.md) |
| Claude Desktop 弹 `MCP xxx: Server disconnected`，尤其是 `npx @latest` 启动的 MCP（先读 `mcp-server-<name>.log`） | [claude-desktop-mcp-server-disconnected-npx.md](claude-desktop-mcp-server-disconnected-npx.md) |

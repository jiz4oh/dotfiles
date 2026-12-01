## Shell 与工具输出

- 大文件用内置 `read_file`（`StartLine`/`EndLine`）或落盘再切片；先通过命令 `rg` 定位，单次约 ≤200 行；勿整文件 `cat`。
- 已自动加载的 `AGENTS.md` / `GEMINI.md` / 项目规则不要再 `read_file`；浏览器快照与 Computer Use 只回结论 / 精简 AX，不把整图塞进父会话。
- 涉及 T3 Code 托管的 worktree（`isolation:"worktree"` / `t3_worktree_handoff`）按 T3 规则处理；上述 worktree 收尾规则仅针对 agent 自行在 shell 中创建的 git worktree。

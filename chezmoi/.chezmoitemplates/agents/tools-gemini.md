## Shell 与工具输出

- 陌生代码库摸底、大文件读取优先用 `ast-grep outline` 获取结构与行号再精准切片；语法结构搜索或跨文件机械重构优先用 `ast-grep`（纯文本 / 注释 / 非 AST 文件仍用 `rg`）。
{{- if eq .chezmoi.os "darwin" }}
- 所有浏览器操作默认走 `ego-browser`（ego lite），优先读取并遵循 `ego-browser` skill，不默认使用内置浏览器或其他浏览器自动化工具（除非用户明确指定）。
{{- end }}
- 大文件用内置 `read_file`（`StartLine`/`EndLine`）或落盘再切片；先通过命令 `rg` 定位，单次约 ≤200 行；勿整文件 `cat`。
- 已自动加载的 `AGENTS.md` / `GEMINI.md` / 项目规则不要再 `read_file`；浏览器快照与 Computer Use 只回结论 / 精简 AX，不把整图塞进父会话。
- 涉及 T3 Code 托管的 worktree（`isolation:"worktree"` / `t3_worktree_handoff`）按 T3 规则处理；上述 worktree 收尾规则仅针对 agent 自行在 shell 中创建的 git worktree。

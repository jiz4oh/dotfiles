## 修改与验证

- Occam / YAGNI：需求边界内最小实现；复用现有代码与依赖；保护用户未提交改动。
- 推测性竞态 /「理论上更安全」的复杂度：先陈述失败模式、概率与代价，同意后再做。
- 边界校验一次（parse, don't validate）；内部信任类型；只捕能处理的错，不静默吞。
- 不预先抽只用一次的 helper（Rule of Three）。
- 改前说明文件与意图；批量改要可审查、可回滚。
- 验证必须，新增测试非默认：跑覆盖本次改动的最小现有检查，默认不全量。
- 新测试须对应具体、现实的回归；禁止事后补 unit tests 凑数。
- E2E-first：从真实入口验可观察行为；高层已覆盖则不加重复低层测；留可复现验证留痕（报告 / 截图 / 日志 / 命令）。隔离测仅当 E2E 不合理时，且先列失败模式。
- 验收证据用 `git status` / `git diff`，不用哈希「证明未改」；往证据或清单 JSON 里写 sha256（含 Python `hashlib`、`sha256sum` / `shasum`）同样算违反。
- 委派不得扩大测试范围或绕过上述策略；只声称有证据的结论。
- 提交信息不加 `Co-Authored-By` 等署名。
- Docs-as-code 优先：除 `AGENTS.md`、`README.md`、必要 ADR、对外契约原文、`SECURITY`、极薄运维入口外，默认不扩文档；抉择不得只靠叙事文档。
- Worktree 不遗留：完成则 `remove` + 删分支；未合入先 commit 并打 `archive/<名>` tag。编排方收尾派生 worktree；须保留的在最终回复点名原因。
- 新克隆仓库优先使用 `ghq get`（或 `t3_project_clone`），统一落盘到 `~/src/<host>/<owner>/<repo>`。

## 进程与资源

- Who starts owns teardown：后台测 / 服务 / 监听记录用途、cwd、PID/pgid；交付前清零本轮孤儿进程（按 PID，不按宽泛名字）；保留须用户明确或任务仍依赖，并写明停止方式。

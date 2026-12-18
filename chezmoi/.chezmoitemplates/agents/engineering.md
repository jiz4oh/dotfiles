## 修改与验证

- Occam / YAGNI：需求边界内最小实现；复用现有代码与依赖；保护用户未提交改动。
- 推测性竞态 /「理论上更安全」的复杂度：先陈述失败模式、概率与代价，同意后再做。
- 边界校验一次（parse, don't validate）；内部信任类型；只捕能处理的错，不静默吞。
- 不预先抽只用一次的 helper（Rule of Three）。
- 改前说明文件与意图；批量改要可审查、可回滚。
- 验证必须，新增测试非默认：先跑覆盖本次改动的最小现有检查（默认不全量）；仅在新增契约或复现具体回归时加测试，已有覆盖或纯机械小改不新增。
- 写前验证契约（改任何代码或测试前先明确 3 行）：1) **单一最高观测层**（首选真实入口 E2E / 灰盒，定向单次运行预算 ≤ 15s；超时走定向单用例迭代 + 交卷前完整灰盒）；2) **外部边界替身**（真实本地 SQLite / 进程或协议边缘 HTTP/wire fake，禁止手搓进程内 `Host`/`Store`/`Fake*` 透传 stub）；3) **计划新增的底层单测：NONE**（仅允许下方豁免项，严禁同 commit 跨层叠测或按改动包逐包补单测）。
- 允许的低层黑盒单测豁免（须零 I/O、零 mock/stub、走公开导出 API，写前说明为何高层测不到）：1) 纯无状态逻辑（解析 / 编解码 / 脱敏 / 配置校验 / 纯公式计算器 / 密码学验签，如 `seo-factory` 计算器、`rowcraft` `PatternParserCore`、`qiaogram` `internal/config`）；2) 位于 E2E mock 接缝之下的协议 / 外部客户端契约。
- 禁止白盒与服从门禁：子包测试一律黑盒（Go 用 `package *_test`，其他语言放独立 `tests/` / `test/integration/`），禁止访问未导出方法 / 内部字段 / 包级 var monkeypatch / 测常量或静态映射；严格服从 `agent-testguard` / `diffguard` / `lint:test-layout`（本地 `Stop` 与 `pre-commit` 硬阻断，确需例外须登记结构化豁免理由）。
- 验收证据用 `git status` / `git diff`，不用哈希「证明未改」；往证据或清单 JSON 里写 sha256（含 Python `hashlib`、`sha256sum` / `shasum`）同样算违反。
- 委派不得扩大测试范围或绕过上述策略；只声称有证据的结论。
- 提交信息不加 `Co-Authored-By` 等署名。
- Docs-as-code 优先：除 `AGENTS.md`、`README.md`、必要 ADR、对外契约原文、`SECURITY`、极薄运维入口外，默认不扩文档；抉择不得只靠叙事文档。
- Worktree 不遗留：完成则 `remove` + 删分支；未合入先 commit 并打 `archive/<名>` tag。编排方收尾派生 worktree；须保留的在最终回复点名原因。
- 新克隆仓库优先使用 `ghq get`（或 `t3_project_clone`），统一落盘到 `~/src/<host>/<owner>/<repo>`。

## 进程与资源

- Who starts owns teardown：后台测 / 服务 / 监听记录用途、cwd、PID/pgid；交付前清零本轮孤儿进程（按 PID，不按宽泛名字）；保留须用户明确或任务仍依赖，并写明停止方式。

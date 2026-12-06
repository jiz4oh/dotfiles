---
name: repo-overhaul
description: "仅限用户手动调用（/repo-overhaul 或 $repo-overhaul），模型不要自动触发。用 T3 Code MCP 分阶段做仓库专项重构：基线量化、隐式状态机显式化（UX/DX/AX）、死代码清零、热路径性能优化与盲审门禁。"
disable-model-invocation: true
---

# 仓库专项重构（Repo Overhaul）

以当前会话作为唯一 Lead Orchestrator，通过 T3 Code MCP（`delegate_task` + `isolation:"worktree"`）推进串行门禁重构；上一阶段验收通过后才进入下一阶段。

## 调度与模型路由

先调 `orchestrator_capabilities` 核实可用 provider（当前通常为 `antigravity`、`opencode`、`codex`），全程走 T3 Code MCP，不退回 Shell 调 CLI：

- **全仓扫描 / 死代码初筛 / 基线探测**：`role-payload explore`（`opencode` / `magpie/auto/deepseek-v4.1-flash` / `low`）。
- **常规实现 / 清理 / 基准脚本**：`role-payload implementer`（继承 Coordinator，当前 `antigravity / gemini-4-neon`）。
- **高复杂度状态机建模 / 并发架构 / 热路径重写**：核实 `orchestrator_capabilities` 后，显式委派 `antigravity` 下的 `claude-opus-5-5` 或 `claude-sonnet-5-5`（`thought_level: high`）。
- **独立盲审 / 安全边界审计**：`role-payload reviewer --provider codex`（`group/gpt-6.2-sol` / `high`）；只传验收标准、基线行为和范围化 diff/commit，剥离实现者的自证笔记与辩解上下文。

通用规则：修改型委派一律 `isolation:"worktree"`；跟 `next` 等完成通知，不轮询；废弃任务用 `task_cancel`；测试遵守项目 `AGENTS.md`（覆盖改动的最小现有检查 + E2E-first，为状态流转和性能回归补真实验证，不刷凑数单测）。

## Phase 0：安全沙箱与量化基线

在修改任何业务代码前：

1. 在干净工作区新建独立工作分支（如 `refactor/state-perf-overhaul`）。
2. 委派 `explore` 探明构建、类型检查、lint、测试与 benchmark 命令，跑通一次并记录基线：
   - 构建产物体积 / 依赖体积
   - 核心热路径耗时与内存占用（若缺基准，先委派 `implementer` 补最小可复现微基准）
   - 代码行数（LOC）与静态分析告警数

完成标准：工作分支已建、现有检查全绿、基线数据已记录。

## Phase 1：隐式状态机显式化（UX / DX / AX）

1. **盘点**：委派 `explore` 扫描全仓隐式状态（散落的布尔标志组合如 `isLoading && !isError`、松散字符串状态判断、缺乏守卫条件的异步竞态、跨模块隐式时序耦合）。
2. **审定**：Lead 逐项评估，只选确实制造 bug 或理解成本的点收敛，制定三维度目标：
   - **UX**：消除不可能的中间态、UI 闪烁与竞态卡死。
   - **DX**：用可辨识联合类型（Discriminated Unions）或显式状态转移表在编译期拦截非法流转。
   - **AX**：高内聚与自解释类型签名，消除跨文件隐式副作用。
3. **实施与盲审**：委派 `implementer`（或 `claude-opus-5-5` / `claude-sonnet-5-5`）完成重构并补状态流转验证；通过后提交 commit，交给 `reviewer`（`--provider codex`）盲审。

完成标准：相关验证全绿、盲审无阻塞项、向后兼容无破坏。

## Phase 2：死代码清零、性能压榨与边界加固

1. **死代码清零**：委派 `explore` 结合静态分析 / `ast-grep` 盘点未引用导出、废弃分支、僵尸依赖、冗余封装与无效配置；逐项核实无动态/反射/配置引用后由 `implementer` 删除。
2. **热路径性能优化**：定位热路径中的 $O(N^2)$、冗余拷贝/序列化、内存泄漏、阻塞 I/O 或多余重渲染；重写瓶颈并重跑 Phase 0 基准。
3. **边界加固**：委派 `reviewer`（`--provider codex`）审计外部输入校验、权限边界与不安全调用，收敛隐式耦合；确证漏洞交给 `implementer` 修复。
4. **量化门禁**：生成「重构前 vs 重构后」实测对比表（耗时、内存、产物体积、LOC、静态告警、验证结果）。**无实测收益的所谓优化直接回滚。**

完成标准：对比表完整、所有保留优化均有实测收益、验证全绿且安全审计清零。

## 收尾与交付

输出结构化记分卡：

1. 显式化的状态机清单（改前隐式形态 → 改后显式类型/转移表）。
2. 重构前 vs 重构后的实测指标对比表与删除清单。
3. 剩余风险与后续待决策项。

如需继续审计并双盲消融裁剪仓库里的 `AGENTS.md` / `skills/`，请手动调用 `/agent-text-audit`。

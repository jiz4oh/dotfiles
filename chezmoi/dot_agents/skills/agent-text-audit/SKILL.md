---
name: agent-text-audit
description: "仅限用户手动调用（/agent-text-audit 或 $agent-text-audit），模型不要自动触发。审计仓库里面向 agent 的非结构化文本（AGENTS.md、skills、cursor rules、架构/spec 文档），能变成代码、类型、lint、测试的就转换并删掉原文，剩下的用盲测消融评估证明值得占上下文。"
disable-model-invocation: true
---

# Agent 文本审计

来源：https://x.com/poteto/status/2128595523787431957

前提：代码库里的非结构化文本大多是负债，可能拉低模型表现。能用代码表达清楚，就不要写文字。

目标：审计本仓库所有面向 agent 的非结构化文本（AGENTS.md、skills、cursor rules、架构/spec markdown），尽量替换成可执行的代码、类型、lint 和测试；再用实验证明剩下的文本确实值得占上下文窗口。

## T3 Code MCP 调度约定

在 T3 Code 中运行时，先调 `orchestrator_capabilities` 核实可用 provider，全程用 `delegate_task` 编排，不退回 Shell 调 CLI：

- **盘点**：`role-payload explore`（只读扫描与字节统计）。
- **规则落地与剪枝**：`role-payload implementer`（默认继承 Coordinator，当前 `antigravity / gemini-4-neon`；复杂 lint/类型约束可按 `orchestrator_capabilities` 显式路由 `antigravity / claude-sonnet-5-5` 或 `claude-opus-5-5`）。
- **盲审裁判**：`role-payload reviewer --provider codex`（`group/gpt-6.2-sol` / `high`）。
- 跟 `next` 等完成通知，不轮询；废弃任务用 `task_cancel`。

## 1. 盘点

委派 `explore` 列出每个文档、规则、skill 文件及其字节数，把每条陈述归为三类：

- 复述代码或类型：删除
- 可机械强制：改成 linter、编译检查、类型化 API 或测试，然后删掉原文
- 无法归约的判断：候选保留，前提是简洁

完成标准：仓库内所有面向 agent 的文本文件均已入表并完成逐条归类。

## 2. 精简并强制

先委派 `implementer` 把可强制的规则移进 CI/lint/类型/测试，并验证违规时真能报错拦截（go *red*），再删对应死文本，把根指令缩到只剩自动检查抓不到的内容。

完成标准：每条下沉规则均有可复现的拦截验证，且现有检查全绿。

## 3. 盲测消融评估

保留任何剩余指令或 skill 之前先跑：

- 从本仓库选 1–2 个有代表性的真实任务，配客观评分标准和自动化探针测试。
- 运行前预先登记剪枝规则（例如：除非大文本集的中位数比小文本集高至少 2 分，否则删掉大的那组）。
- 基于同一个干净 commit，为 A / B / C 三个条件各建 1 个仅受测文本不同的本地 commit，依次切到对应 commit 发起 3 次全新 `delegate_task(..., isolation:"worktree")`（等 `taskId` 返回确认 worktree 就绪后再切下一个条件），全部 9 次用同一被测模型与参数：
  - A：当前完整指令/skills
  - B：仅领域指令
  - C：仅最小根指令（0 个 skill/额外文档）
- **防泄漏审计**：对 9 个子线程调用 `t3_thread_read(threadId, view:"activity")` 核实哪些文件真被读取打开，统计只躺在 system prompt 里或全程无人问津的文件。
- **双盲裁决**：将 9 份产出的 `git diff` 与探针测试结果剥离分支名、Commit SHA、条件标签与执行笔记，按随机代号交给 `reviewer`（`--provider codex`）按预登记量表打分。

## 4. 报告与闭环

给出 A/B/C 共 9 次运行的得分分布与中位数对比、从未被打开的文档/skill 清单、多余文本产生正向帮助或负向干扰的具体案例；删掉所有没通过预登记剪枝规则的内容。反复出现的失败模式直接转成测试或 lint，不新增解释性长文。收尾清理临时实验分支与 worktree。

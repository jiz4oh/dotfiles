---
name: project-tracker
description: 操作 GitHub issue、specs、任务 triage 或跨项目 issue tracker（默认 https://github.com/jiz4oh/project-tracker）时使用，包括列表、搜索、创建、更新、评论、关闭与依赖管理。
---

# Issue Tracker 约定

## 默认与覆盖

- 默认使用 `https://github.com/jiz4oh/project-tracker` 集中管理各项目的 issues、specs 和任务。
- 项目级 `AGENTS.md`、`CLAUDE.md`、`GEMINI.md` 或其引用配置可覆盖 tracker、项目标签和工作流（包括改用本地文件或不使用 tracker）；操作前先读取项目约定。
- PR 仍在各自代码仓库管理，不在共享 tracker 创建。

## 项目隔离与身份识别

- 使用共享 tracker 时，以 `repo:<owner>/<repo>` 标签隔离项目。
- 优先使用项目显式声明的身份；否则从 `origin` remote 推导代码仓库，保留大小写。无法确定归属时先确认。
- 父子任务和阻塞依赖默认限定本项目；跨项目操作须由任务要求明确指定。

## 操作规范

- 使用 `gh` 操作共享 tracker 时显式指定 `--repo jiz4oh/project-tracker`；若运行环境提供原生 issue 工具，也须确认指向目标 tracker 且遵守本技能的标签隔离规则。
- 创建 issue 时添加项目标签；已获授权的创建流程可补建缺失的项目标签。
- 列表、搜索、triage 和批量操作限定当前项目标签；更新、评论或关闭前先读取并核实项目标签，归属不明时先确认。
- 修改状态时保留项目标签；默认 triage 状态为：`needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix`。
- Issue 引用使用完整 URL，多行正文使用 `--body-file`。

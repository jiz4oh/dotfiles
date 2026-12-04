---
name: agent-broker
description: 当遇到权限不足、缺少 SSH/部署密钥、准备把高危命令交给用户手动执行前，或需要执行生产部署、重启服务、数据库迁移、推送敏感分支（main/master/release/*）或 --force 强推、合并主干 PR、创建 Release 时，主动使用本 skill 通过 `agent-approve` 向 NUC Telegram Broker 申请审批或注册新白名单动作。
---

# Agent Broker 高危操作与审批边界

## 1. 先区分：哪些直接做，哪些走 Broker

- **直接执行（免审批，不要走 Broker）**：
  - 推送非保护分支：**必须显式指定远端与分支名且不带 `--force`**，例如 `git push -u origin fix/xxx`（当前环境已配置 GitHub App 自动换取 1h Token，直接推即可，**不要为普通分支注册 `git-push` 动作**）。
  - 创建/更新 PR、评论 PR、读/评 Issue、拉取 GitHub Actions/CI 日志（`gh run list` / `gh run view --log-failed`）。
  - 本地测试、编译、lint 与本地开发环境命令。
- **必须走 `~/bin/agent-approve`（TG 审批或 Broker 审计）**：
  - 推送敏感分支（`main` / `master` / `release/*` / `prod*`）、`--force` 强推、打生产 tag。
  - 合并 PR 到主干、创建 GitHub Release。
  - 生产机 SSH 部署、服务重启、数据库迁移、修改线上配置或删除远端资源。
  - 生产机只读排障（如已登记 `auto_approve: true` 的 `status`/`logs` 动作，直接放行不打扰用户）。

## 2. 遇到缺权限时的标准动作（不要直接甩给用户手动跑）

1. **先查白名单与可用主机/中转目录**：
   ```bash
   ~/bin/agent-approve list
   ```
   - `auto_approve: true` 的只读诊断动作会直接执行并记审计日志，不弹 TG。
   - `auto_approve: false` 的写操作会发 Telegram 卡片等待用户点击 Approve。
   - **`known_hosts`**：Broker 已内置好 SSH 别名、端口与私钥（如 `omarchy`）。发起 `ssh` / `scp` 类 `propose` 时**直接写主机别名（如 `ssh omarchy ...`、`scp ... omarchy:...`），不要手猜 `-i` 私钥路径、端口或 IP**。
   - **`staging_dir`**：Broker 运行在独立用户 + `PrivateTmp=yes` 下，**不要把待上传文件放 `/tmp`**；统一放到 `staging_dir`（如 `/var/lib/agent-broker-stage/<子目录>`，确保文件对同组可读 `chmod a+r`）再由 `scp` 上传。

2. **已有对应动作 → 直接申请执行**：
   ```bash
   ~/bin/agent-approve request <action> \
     --summary "<简短明确的中文变更摘要：目标、版本、影响>" \
     --param key1=val1 --param key2=val2
   ```
   - `--summary` 必须写清环境、仓库/服务和版本号，方便用户在手机 Telegram 一眼判断。

3. **一次性/临时命令（白名单缺失且不需要反复执行）→ 直接走单次审批 `exec`（不要污染白名单）**：
   ```bash
   ~/bin/agent-approve exec \
     --summary "<简短明确的中文变更/排查摘要>" \
     -- ssh omarchy docker ps -a
   ```
   - 用户在 TG 点一次 `✅ Approve Once` 即直接执行，**不写入 `actions.local.json`**；同样禁止本地 shell/解释器（`bash`/`sh`/`python*`/`node` 等）与 `ProxyCommand`。

4. **高频复用的部署/运维命令但白名单缺失 → 申请注册 `propose`**：
   ```bash
   ~/bin/agent-approve propose <action-name> \
     --description "<动作用途>" \
     --summary "<为什么需要加入常用白名单>" \
     --param-regex ref='^[A-Za-z0-9._/-]{1,64}$' \
     -- ssh omarchy /opt/app/deploy.sh '{ref}'
   ```
   - 用户批准后 Broker 写入 `actions.local.json`（不被 `chezmoi apply` 覆盖；用户在 TG 审批卡片上可自行选择每次确认或长期免审），随后调用 `agent-approve request <action-name>` 执行。

## 3. 注册与单次执行的硬性约束（Broker 端强制校验）

- **禁止壳解释器**：`argv[0]` 不能是 `sh`、`bash`、`zsh`、`python*`、`node`、`ruby`、`perl`、`sudo`、`env`、`xargs`；禁止 `-c`、`-e`、`--eval` 及 SSH `ProxyCommand`/`LocalCommand`。
- **SSH 注册模板必须固定远端脚本/命令**：`propose` 允许 `ssh omarchy /opt/app/deploy.sh {ref}`，**禁止** `ssh omarchy {cmd}`。
- **参数正则必须收紧**：`propose` 参数必须带 `^...$` 锚点，禁止 `.*`、`.+`、`;`、`|`、`&`、`` ` ``。
- **权限最小化**：Agent 无法自行申请 `auto_approve: true`，是否免审完全由用户在 TG 按钮上决定。

## 4. 拒绝与超时处理（严禁绕过）

- 返回 `rejected` 或 `expired`：**立即停止该步骤**，向用户汇报单号与原因。
- **严禁**重试轰炸 Telegram，也**严禁**尝试直接 SSH 或换其他方式绕过审批。

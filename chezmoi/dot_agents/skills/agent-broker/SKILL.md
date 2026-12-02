---
name: agent-broker
description: 通过 NUC 上的 Telegram Approval Broker (`agent-approve`) 申请并执行高危/生产操作（SSH 部署、重启服务、合并 PR、发版）或按需申请注册新的常用白名单动作。需要执行生产部署、运维命令、或越权高危动作时使用。
---

# Agent Broker 高危操作与部署审批流程

所有生产机 SSH 部署、服务重启、合并主干 PR、发版或不可逆运维动作，统一通过 `~/bin/agent-approve` 经由 NUC 上的 Telegram Broker 审批执行，**不要绕过 Broker 直接执行高危操作**。

## 1. 标准执行流程

1. **先查白名单**：
   ```bash
   ~/bin/agent-approve list
   ```
   - `auto_approve: true` 的只读诊断动作会直接执行并记审计日志，不打扰用户。
   - `auto_approve: false` 的写操作会发送 Telegram 卡片等待用户点击 Approve。

2. **已有对应动作 → 直接申请执行**：
   ```bash
   ~/bin/agent-approve request <action> \
     --summary "<简短明确的中文变更摘要：目标、版本、影响>" \
     --param key1=val1 --param key2=val2
   ```
   - `--summary` 必须写清具体环境、仓库/服务和版本号，方便用户在手机 Telegram 一眼判断。

3. **属于常用部署/运维命令但白名单缺失 → 申请注册**：
   ```bash
   ~/bin/agent-approve propose <action-name> \
     --description "<动作用途>" \
     --summary "<为什么需要加入常用白名单>" \
     --param-regex ref='^[A-Za-z0-9._/-]{1,64}$' \
     -- ssh -o BatchMode=yes deploy@prod-host /opt/app/deploy.sh '{ref}'
   ```
   - 用户在 Telegram 点 Approve 后，Broker 自动写入 `actions.local.json`（不会被 `chezmoi apply` 覆盖），随后即可用 `agent-approve request <action-name>` 执行。

## 2. 注册新动作的硬性约束（Broker 端强制校验）

- **禁止壳解释器**：`argv[0]` 不能是 `sh`、`bash`、`zsh`、`python*`、`node`、`ruby`、`perl`、`sudo`、`env`、`xargs` 等；禁止 `-c`、`-e`、`--eval` 及 SSH `ProxyCommand`/`LocalCommand`。
- **SSH 必须固定远端脚本/命令**：允许 `ssh deploy@host /opt/app/deploy.sh {ref}`，**禁止** `ssh deploy@host {cmd}` 这类自由命令占位符。
- **参数正则必须收紧**：必须带 `^...$` 锚点，禁止 `.*`、`.+`、`;`、`|`、`&`、`` ` ``。
- **权限最小化**：通过 `propose` 注册的动作默认强制 `auto_approve: false`（每次执行仍需 TG 确认）；只有人工直接编辑配置才可设为只读 `auto_approve: true`。

## 3. 拒绝与超时处理（严禁绕过）

- 若返回 `rejected` 或 `expired`：**立即停止该高危步骤**，向用户汇报被拒/超时单号与原因。
- **严禁**反复重试轰炸 Telegram，也**严禁**尝试直接 SSH 或换其他方式绕过审批。

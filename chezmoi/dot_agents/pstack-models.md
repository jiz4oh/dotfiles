# pstack model configuration. One line per role. Delete a line to fall back to the skill default.
# `inherit-parent` or `auto` as a value: the role runs on the parent chat model (omit the subagent `model` and spawn a general-purpose subagent). Alias entries in a panel list still count toward its fan-out.
# A value `<provider>:<model> <effort>`, such as `antigravity:gemini-4-neon xhigh`, targets T3 `delegate_task` (`target.providerInstanceId=<provider>`, `target.model=<model>`, `target.options={thought_level:<effort>}` for `antigravity` or `{variant:<effort>}` for `opencode`). Pass provider, model, and effort on every spawn.
# defaults: 3
# budget: large (xhigh)
feature, refactoring: antigravity:gemini-4-neon xhigh
bug-fix: antigravity:gemini-4-neon xhigh
perf-issue: antigravity:gemini-4-neon xhigh
hillclimb: antigravity:gemini-4-neon xhigh
judgment and prose: antigravity:gemini-4-neon xhigh
arena runners: opencode:magpie/auto/deepseek-v4.1-flash high, antigravity:gemini-4-neon xhigh
arena cross-judge pool: opencode:magpie/group/gpt-6.2-sol high, antigravity:claude-opus-5-5 high, opencode:magpie/auto/deepseek-v4.1-flash high, antigravity:gemini-4-neon xhigh
swarm workers: opencode:magpie/auto/deepseek-v4.1-flash high
interrogate reviewers: opencode:magpie/auto/deepseek-v4.1-flash high, antigravity:claude-opus-5-5 high, antigravity:gemini-4-neon xhigh

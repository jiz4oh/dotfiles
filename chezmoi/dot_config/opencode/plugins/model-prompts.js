// Per-model system prompt injection for OpenCode v2.
//
// Reads ../model-prompts/rules.json once at setup and appends matching prompt
// text to event.system across context/compaction/generate/title hooks so
// multi-turn and compaction requests keep an identical prompt-cache prefix.

import fs from "node:fs"
import path from "node:path"
import { fileURLToPath } from "node:url"

const SUPPORTED_HOOKS = ["context", "compaction", "generate", "title"]
const DEFAULT_HOOKS = ["context", "compaction", "generate"]

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const PROMPTS_DIR = path.resolve(__dirname, "..", "model-prompts")
const RULES_PATH = path.join(PROMPTS_DIR, "rules.json")

const toLowerSet = (list) => {
  if (!Array.isArray(list) || list.length === 0) return null
  return new Set(list.map((item) => String(item).trim().toLowerCase()).filter(Boolean))
}

const compileRegex = (pattern, ruleId, field) => {
  if (typeof pattern !== "string" || !pattern) return null
  try {
    return new RegExp(pattern, "i")
  } catch (err) {
    console.warn(`[model-prompts] rule "${ruleId}" invalid ${field}: ${err?.message ?? err}`)
    return null
  }
}

const loadRules = () => {
  let raw
  try {
    raw = JSON.parse(fs.readFileSync(RULES_PATH, "utf8"))
  } catch (err) {
    console.warn(`[model-prompts] failed to read ${RULES_PATH}: ${err?.message ?? err}`)
    return []
  }
  if (!Array.isArray(raw?.rules)) return []

  const compiled = []
  for (const entry of raw.rules) {
    const id = String(entry?.id ?? entry?.promptFile ?? "unnamed")
    if (entry?.disabled === true) continue

    const promptFile = typeof entry?.promptFile === "string" ? entry.promptFile.trim() : ""
    if (!promptFile) {
      console.warn(`[model-prompts] rule "${id}" skipped: missing promptFile`)
      continue
    }

    const fullPath = path.resolve(PROMPTS_DIR, promptFile)
    if (fullPath !== PROMPTS_DIR && !fullPath.startsWith(PROMPTS_DIR + path.sep)) {
      console.warn(`[model-prompts] rule "${id}" skipped: promptFile escapes model-prompts directory`)
      continue
    }

    let text
    try {
      text = fs.readFileSync(fullPath, "utf8").trim()
    } catch (err) {
      console.warn(`[model-prompts] rule "${id}" skipped: cannot read ${promptFile}: ${err?.message ?? err}`)
      continue
    }
    if (!text) continue

    const match = entry?.match && typeof entry.match === "object" ? entry.match : {}
    const providerIDs = toLowerSet(
      Array.isArray(match.providerID) ? match.providerID : match.providerID ? [match.providerID] : null,
    )
    const modelIds = toLowerSet(
      Array.isArray(match.modelId) ? match.modelId : match.modelId ? [match.modelId] : null,
    )
    const modelRegex = compileRegex(match.modelRegex, id, "modelRegex")
    const modelBaseRegex = compileRegex(match.modelBaseRegex, id, "modelBaseRegex")
    if (!modelIds && !modelRegex && !modelBaseRegex) {
      console.warn(`[model-prompts] rule "${id}" skipped: no valid model matcher`)
      continue
    }

    const hooks = toLowerSet(Array.isArray(entry.hooks) ? entry.hooks : DEFAULT_HOOKS)
    compiled.push({
      id,
      text,
      providerIDs,
      modelIds,
      modelRegex,
      modelBaseRegex,
      agents: toLowerSet(entry.agents),
      excludeAgents: toLowerSet(entry.excludeAgents),
      variants: toLowerSet(entry.variants),
      excludeVariants: toLowerSet(entry.excludeVariants),
      hooks,
    })
  }
  return compiled
}

const matchesRule = (rule, hook, event) => {
  if (!rule.hooks?.has(hook)) return false
  const modelId = String(event?.model?.id ?? "").trim().toLowerCase()
  if (!modelId) return false

  const providerID = String(event?.model?.providerID ?? "").trim().toLowerCase()
  if (rule.providerIDs && !rule.providerIDs.has(providerID)) return false

  const modelBase = modelId.split("/").pop() || modelId
  const idHit =
    (rule.modelIds ? rule.modelIds.has(modelId) : false) ||
    (rule.modelRegex ? rule.modelRegex.test(modelId) : false) ||
    (rule.modelBaseRegex ? rule.modelBaseRegex.test(modelBase) : false)
  if (!idHit) return false

  const variant = String(event?.model?.variant ?? "default").trim().toLowerCase()
  if (rule.variants && !rule.variants.has(variant)) return false
  if (rule.excludeVariants?.has(variant)) return false

  const agent = typeof event?.agent === "string" ? event.agent.trim().toLowerCase() : null
  if (rule.agents && (!agent || !rule.agents.has(agent))) return false
  if (agent && rule.excludeAgents?.has(agent)) return false

  return true
}

export default {
  id: "local.model-prompts",

  async setup(ctx) {
    if (!ctx?.session?.hook) return
    const rules = loadRules()
    if (rules.length === 0) return

    const activeHooks = SUPPORTED_HOOKS.filter((h) => rules.some((r) => r.hooks.has(h)))
    for (const hook of activeHooks) {
      await ctx.session.hook(hook, (event) => {
        if (!Array.isArray(event?.system)) return
        for (const rule of rules) {
          if (!matchesRule(rule, hook, event)) continue
          if (event.system.some((part) => part?.text === rule.text)) continue
          event.system.push({ type: "text", text: rule.text })
        }
      })
    }
  },
}

import { mkdirSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import { homedir } from "node:os"

// Caps large tool results before they enter the model context.
//
// OpenCode 2.0.32 fires `tool.execute.after` with
//   { tool, sessionID, agent, messageID, id, input, status: "completed",
//     result: { output?, content?, metadata? } }
// where `result.content` is a string (shell), an array of parts (read, grep…)
// or absent (then the host stringifies `result.output`). After the hook the
// host normalizes content with
//   typeof c === "string" ? [{type:"text",text:c}] : c?.length ? c : [{type:"text",text:JSON(output)}]
// and its own ToolOutput truncation (2000 lines / 51200 bytes) skips any
// result whose metadata.truncated is already set. The old version only read
// array content, so string shell output was never capped.

export const MAX_CHARS = 12_000
export const HEAD_CHARS = 8_000
export const TAIL_CHARS = 3_500
// read/grep keep more: the agent asked for that file, and slices are re-readable.
export const LIMITS = {
  shell: { max: 12_000, head: 8_000, tail: 3_500 },
  execute: { max: 12_000, head: 8_000, tail: 3_500 },
  read: { max: 20_000, head: 16_000, tail: 3_000 },
  grep: { max: 20_000, head: 16_000, tail: 3_000 },
}
export const OUTPUT_DIR = join(homedir(), ".local/share/opencode/tool-output-cap")

function stringify(value) {
  if (typeof value === "string") return value
  try {
    return JSON.stringify(value) ?? String(value)
  } catch {
    return String(value)
  }
}

/** Text the model would see for this result, mirroring the host's normalization. */
export function resultText(result) {
  if (!result) return ""
  const content = result.content
  if (typeof content === "string") return content
  if (Array.isArray(content) && content.length > 0) {
    return content
      .filter((item) => item && item.type === "text" && typeof item.text === "string")
      .map((item) => item.text)
      .join("\n")
  }
  if (result.output === undefined) return ""
  return stringify(result.output)
}

function hasNonText(content) {
  return Array.isArray(content) && content.some((item) => item && item.type !== "text")
}

function alreadyCapped(text, metadata) {
  if (metadata && metadata.truncated === true) return true
  if (typeof text !== "string") return false
  if (text.includes("full output saved to ")) return true
  if (text.includes("[tool-output-cap]")) return true
  return false
}

/** Pure helper used by the hook and by unit tests. */
export function capToolResult(event, { outputDir = OUTPUT_DIR, limits = LIMITS, write = true } = {}) {
  if (!event || event.status !== "completed" || !event.result) return { changed: false, reason: "not-completed" }
  const tool = String(event.tool ?? "")
  const limit = limits[tool]
  if (!limit) return { changed: false, reason: "tool-skip" }
  const result = event.result
  // Images or other binary parts: leave untouched rather than drop them.
  if (hasNonText(result.content)) return { changed: false, reason: "non-text" }
  const metadata = result.metadata || {}
  const text = resultText(result)
  if (!text) return { changed: false, reason: "empty" }
  if (alreadyCapped(text, metadata)) return { changed: false, reason: "already-truncated" }
  if (text.length <= limit.max) return { changed: false, reason: "under-limit" }
  const id = String(event.id ?? "unknown").replace(/[^A-Za-z0-9._-]/g, "_")
  const file = join(outputDir, `${id}.txt`)
  if (write) {
    mkdirSync(outputDir, { recursive: true })
    writeFileSync(file, text, "utf8")
  }
  const hint = tool === "read"
    ? "read a narrower range with offset/limit"
    : tool === "grep"
      ? "narrow the pattern or path"
      : "rerun with | head, rg -m, or a narrower command"
  const clipped =
    text.slice(0, limit.head) +
    `\n\n[tool-output-cap] truncated ${text.length} chars; full saved to ${file} (${hint})\n\n` +
    text.slice(-limit.tail)
  // Replace the whole result: content wins over output in the host's
  // normalization, and a fresh object avoids relying on nested mutation.
  event.result = {
    ...(result.output === undefined ? {} : { output: result.output }),
    content: [{ type: "text", text: clipped }],
    metadata: { ...metadata, truncated: true, fullOutputPath: file },
  }
  return { changed: true, file, length: text.length }
}

const Plugin = {
  id: "tool-output-cap",
  async setup(ctx) {
    await ctx?.tool?.hook?.("execute.after", (e) => {
      try {
        capToolResult(e)
      } catch {
        // Never break a tool call because capping failed.
      }
    })
  },
}

export default Plugin
export { Plugin }

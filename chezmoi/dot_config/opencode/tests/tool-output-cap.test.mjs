// node --test tests/tool-output-cap.test.mjs
import { test } from "node:test"
import assert from "node:assert/strict"
import { mkdtempSync, readFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { capToolResult, resultText } from "../plugins/tool-output-cap.js"

// Copied from the opencode 2.0.32 binary: Tool.execute builds this event,
// triggers "execute.after", then normalizes E.result.content with `mi`.
const hostEvent = (tool, result) => ({
  tool, sessionID: "ses_test", agent: "build", messageID: "msg_test", id: "call_abc123",
  input: { command: "x" }, status: "completed",
  result: {
    ...(result.output === undefined ? {} : { output: result.output }),
    content: result.content,
    ...(result.metadata === undefined ? {} : { metadata: result.metadata }),
  },
})
const hp = (e) => { if (typeof e === "string") return e; try { return JSON.stringify(e) ?? String(e) } catch { return String(e) } }
const mi = (e, r) => typeof e === "string" ? [{ type: "text", text: e }] : (e !== undefined && e.length > 0 ? [...e] : [{ type: "text", text: hp(r) }])
const modelText = (ev) => mi(ev.result.content, ev.result.output).map((p) => p.text).join("\n")

const dir = () => mkdtempSync(join(tmpdir(), "toc-"))
const big = (n) => Array.from({ length: n }, (_, i) => `line ${i} ${"x".repeat(40)}`).join("\n")

test("shell result with string content (the 2.0.32 shape that used to slip through) is capped", () => {
  const text = big(1000)
  const ev = hostEvent("shell", { content: text, metadata: { status: "completed", exit: 0 } })
  const d = dir()
  const r = capToolResult(ev, { outputDir: d })
  assert.equal(r.changed, true)
  const seen = modelText(ev)
  assert.ok(seen.length < 12_500, `model text ${seen.length}`)
  assert.match(seen, /\[tool-output-cap\] truncated \d+ chars/)
  assert.equal(ev.result.metadata.truncated, true)
  assert.equal(ev.result.metadata.exit, 0)
  assert.equal(readFileSync(r.file, "utf8"), text)
})

test("array content (read) is capped at the read limit", () => {
  const text = big(800)
  const ev = hostEvent("read", { content: [{ type: "text", text }], metadata: {} })
  const r = capToolResult(ev, { outputDir: dir() })
  assert.equal(r.changed, true)
  const seen = modelText(ev)
  assert.ok(seen.length < 20_500 && seen.length > 15_000)
  assert.match(seen, /offset\/limit/)
})

test("grep is capped; small results untouched", () => {
  const ev = hostEvent("grep", { content: [{ type: "text", text: big(900) }] })
  assert.equal(capToolResult(ev, { outputDir: dir() }).changed, true)
  const small = hostEvent("grep", { content: [{ type: "text", text: "a:1:b" }] })
  assert.equal(capToolResult(small, { write: false }).reason, "under-limit")
  assert.equal(small.result.content[0].text, "a:1:b")
})

test("output-only results are capped via the same stringification the host uses", () => {
  const output = { rows: Array.from({ length: 2000 }, (_, i) => ({ i, v: "y".repeat(20) })) }
  const ev = hostEvent("execute", { output, content: undefined })
  assert.equal(resultText(ev.result), JSON.stringify(output))
  assert.equal(capToolResult(ev, { outputDir: dir() }).changed, true)
  assert.ok(modelText(ev).length < 12_500)
})

test("results the host or another plugin already truncated are left alone", () => {
  const t = hostEvent("shell", { content: big(1000), metadata: { truncated: true } })
  assert.equal(capToolResult(t, { write: false }).reason, "already-truncated")
  const f = hostEvent("shell", { content: big(1000) + "\nfull output saved to /x" })
  assert.equal(capToolResult(f, { write: false }).reason, "already-truncated")
})

test("non-text parts (images) and other tools are not touched; errors are ignored", () => {
  const img = hostEvent("read", { content: [{ type: "text", text: big(900) }, { type: "media", data: "..." }] })
  assert.equal(capToolResult(img, { write: false }).reason, "non-text")
  const patch = hostEvent("patch", { content: big(900) })
  assert.equal(capToolResult(patch, { write: false }).reason, "tool-skip")
  assert.equal(capToolResult({ status: "error", tool: "shell" }).reason, "not-completed")
})

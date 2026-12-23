import test from "node:test"
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { createHash } from "node:crypto"
import { execFileSync } from "node:child_process"
import { compare, match, score, roi, presets, ruleCodes } from "../docs/analysis.js"
import { analyze } from "../docs/engine.js"

const read = (file) =>
  readFileSync(new URL("../docs/" + file + ".json", import.meta.url), "utf8").replaceAll("\r\n", "\n")
const [turns, g, base, llm, scenarios] = [
  "evaluation",
  "grammar",
  "original-rules",
  "qwen-run",
  "cases",
].map((k) => JSON.parse(read(k)))
const rows = compare(turns, g, base, llm)
const challenge = rows.filter((r) => r.split === "Challenge")

test("saved outputs match the exact input fixture", () => {
  assert.equal(createHash("sha256").update(read("evaluation")).digest("hex"), llm.input_sha256)
  assert.equal(rows.length, 120)
  assert.equal(challenge.length, 30)
  assert.throws(() => compare(turns, g, base, { ...llm, input_sha256: "stale" }))
})
test("every browser prediction agrees with Python", () => {
  const raw = execFileSync(
    process.env.PYTHON || "python",
    ["-c", 'from tools.compare import *; print(json.dumps([rules_for(t["text"]) for t in examples()]))'],
    { cwd: new URL("../", import.meta.url), encoding: "utf8" },
  )
  assert.deepEqual(
    turns.map((t) => ruleCodes(g, t.text)),
    JSON.parse(raw),
  )
})
test("challenge scorecard and misses", () => {
  for (const [k, h, e, m] of [
    ["rules", 21, 1, 4],
    ["old", 15, 2, 10],
    ["llm", 14, 26, 11],
  ]) {
    const s = score(challenge, k)
    assert.deepEqual([s.hits, s.extra, s.missed], [h, e, m])
    assert.equal(s.recall, h / 25)
    assert.equal(s.precision, h / (h + e))
    assert.equal(s.f1, (2 * h) / (2 * h + e + m))
  }
  assert.equal(challenge.filter((r) => r.rules.missed.some((p) => r.llm.hits.includes(p))).length, 2)
  assert.equal(
    score(
      challenge.filter((t) => !t.expected.length),
      "llm",
    ).recall,
    null,
  )
})
test("duplicates never gain credit", () => {
  const s = match(["send:pricing", "review:nda"], ["send:pricing", "send:pricing", "sign:nda"])
  assert.deepEqual(s.missed, ["review:nda"])
  assert.deepEqual(s.extra, ["send:pricing", "sign:nda"])
})
test("rephrased promises keep the deadline and evidence, conditional statements are skipped", () => {
  const c = structuredClone(scenarios[0])
  for (const words of ["I'll get you", "I’ll get you", "I will get you", "I'll pass along"]) {
    c.meeting.transcript[3].text =
      words +
      " our full security documentation pack by the end of today. I'll also send our enterprise pricing details."
    const items = analyze(g, c)
    assert.equal(items.length, 3)
    assert.equal(items[0].status, "MISSED")
    assert.equal(items[0].due, "2026-06-26")
    assert.equal(items[0].evidence, "stmt_004")
    c.messages.at(-1).attachments = ["security-pack.pdf"]
    assert.equal(analyze(g, c)[0].status, "COMPLETED")
    c.messages.at(-1).attachments = []
  }
  for (const text of [
    "If legal agrees, I'll send the contract.",
    "Could you get us the NDA?",
    "I won't send the quote.",
    "She said “I will get you the price list.”",
  ]) {
    assert.deepEqual(ruleCodes(g, text), [])
  }
})
test("rollout included once and model usage charged only to the LLM", () => {
  const r = roi(presets.team, "rules"),
    q = roi(presets.team, "llm")
  assert.equal(r.hours, 80)
  assert.equal(r.capacity, 3640)
  assert.equal(r.year, 26680)
  assert.equal(r.roi, 26680 / 17000)
  assert.equal(r.inference, 0)
  assert.equal(r.payback, 8000 / 2890)
  assert.equal(q.inference, 11.52)
  assert.ok(Math.abs(q.year - 26541.76) < 1e-6)
  assert.equal(q.breakEven, 313)
})
test("break-even volume is the minimum volume over a year", () => {
  for (const method of ["rules", "llm"])
    for (const a of Object.values(presets)) {
      const v = roi(a, method).breakEven
      assert.ok(roi({ ...a, calls: v }, method).year >= -1e-6)
      assert.ok(roi({ ...a, calls: v - 1 }, method).year < 0)
    }
})
test("zero costs, negative savings and invalid values", () => {
  assert.equal(roi({ ...presets.team, setup: 0, fixed: 0 }, "rules").roi, null)
  assert.equal(roi({ ...presets.team, share: 0 }, "llm").breakEven, null)
  assert.equal(roi({ ...presets.team, calls: 0 }, "llm").payback, null)
  assert.equal(roi({ ...presets.team, llm: 15, share: 0 }, "llm").capacity, -2600)
  for (const v of [NaN, -1, Infinity, 2.5]) assert.throws(() => roi({ ...presets.team, calls: v }, "rules"))
})

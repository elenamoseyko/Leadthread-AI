import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import test from "node:test"
import { analyze, conflicts } from "../docs/engine.js"

const read = (file) => JSON.parse(readFileSync(new URL(file, import.meta.url), "utf8"))
const grammar = read("../docs/grammar.json")
const scenarios = read("../docs/cases.json")
const expected = read("./eval_dataset.json").cases
const run = (data) => analyze(grammar, data)
const copy = (n) => structuredClone(scenarios[n])

for (const data of scenarios) {
  test(data.company + " matches the labeled outcomes", () => {
    assert.deepEqual(
      run(data).map((i) => [i.topic, i.role, i.due, i.status, i.evidence, i.proof ?? null]),
      expected[data.company],
    )
  })
}
test("IDs provide citations, never labels", () => {
  const c = copy(0)
  c.meeting.transcript.forEach((s, i) => (s.id = "new-" + i))
  assert.deepEqual(
    run(c).map((i) => i.evidence),
    ["new-3", "new-3", "new-4"],
  )
  c.meeting.transcript.forEach((s) => (s.text = ""))
  assert.deepEqual(run(c), [])
})
test("Ambiguous participants stay unresolved", () => {
  const c = copy(0)
  assert.equal(conflicts(c)[0].candidates.length, 2)
  assert.equal(conflicts(copy(1)).length, 0)
})
test("New evidence changes the result", () => {
  const c = copy(1)
  c.messages.at(-1).attachments = ["pilot_proposal.pdf"]
  assert.equal(run(c)[1].status, "COMPLETED")
  c.messages.at(-1).recipient = "other@example.org"
  assert.equal(run(c)[1].status, "MISSED")
})
test("Independent deadlines for two objects", () => {
  const c = copy(2)
  c.meeting.transcript[1].text = "I'll send a roadmap today and a contract by next Friday."
  assert.deepEqual(
    run(c).map((a) => [a.due, a.status]),
    [
      ["2026-08-03", "MISSED"],
      ["2026-08-14", "PENDING"],
    ],
  )
})
test("Requests, quotes, future plans and negation are insufficient", () => {
  const c = copy(3)
  for (const body of [
    "I haven't sent the NDA.",
    "I’ll be sending the NDA tomorrow.",
    "Can you confirm the NDA was sent?",
    "Hi\n> I sent the NDA yesterday.",
  ]) {
    c.messages[1].body = body
    assert.equal(run(c)[0].status, "MISSED", body)
  }
  c.messages[1].body = "I sent the NDA yesterday."
  assert.equal(run(c)[0].status, "COMPLETED")
  c.meeting.transcript[1].text = "Can you send the NDA? I will not send the SLA."
  assert.deepEqual(
    run(c).map((i) => i.role),
    ["buyer"],
  )
})
test("Future activity cannot supply evidence", () => {
  const c = copy(2)
  c.asOf = "2026-08-04T10:12:00Z"
  assert.deepEqual(
    run(c).map((i) => i.status),
    ["PENDING", "PENDING"],
  )
  c.asOf = "2026-08-01T10:12:00Z"
  assert.deepEqual(run(c), [])
})

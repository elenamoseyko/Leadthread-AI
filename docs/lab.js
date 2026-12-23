import { compare, score, roi, limits, presets } from "./analysis.js"

const $ = (id) => document.getElementById(id)
const esc = (value) =>
  String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
const money = (value, digits = 0) =>
  value.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })
const percent = (n) => (n === null ? "—" : (n * 100).toFixed(1) + "%")
const nfmt = (n) => n.toLocaleString("en-US", { maximumFractionDigits: 1 })
const methods = [
  ["old", "Original rules"],
  ["rules", "Current rules"],
  ["llm", "Qwen 1.5B"],
]
const topics = {
  pricing: "pricing",
  soc2: "SOC 2 report",
  security: "security pack",
  nda: "NDA",
  dpa: "DPA",
  sandbox: "trial access",
}
const phrase = (code) => {
  const [verb, topic] = code.split(":")
  return esc(verb[0].toUpperCase() + verb.slice(1) + " " + (topics[topic] || topic))
}
const phrases = (items) => (items.length ? items.map(phrase).join(" · ") : "No promise")
function download(filename, rows) {
  const encode = (v) => '"' + String(v ?? "").replaceAll('"', '""') + '"'
  const csv = rows.map((row) => row.map(encode).join(",")).join("\r\n") + "\r\n"
  const a = document.createElement("a")
  a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }))
  a.download = filename
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}
const diffs = (r) => new Set(methods.map(([key]) => [...r[key].predicted].sort().join("|"))).size > 1
const recovered = (r) => r.old.missed.filter((x) => r.rules.hits.includes(x))
const filters = {
  differences: diffs,
  missed: (r) => r.rules.missed.length,
  recovered: (r) => recovered(r).length,
  llm: (r) => r.llm.missed.length,
  extra: (r) => methods.some(([key]) => r[key].extra.length),
  all: () => true,
}
let cases = [],
  subset = [],
  ready = false
function inspect(r) {
  for (const b of $("turns").querySelectorAll("button"))
    b.setAttribute("aria-pressed", String(b.value === r.id))
  $("evidence-card").innerHTML =
    `<div class="kicker">${esc(r.account)} · ${esc(r.role)} · ${esc(r.id)} · ${esc(r.group)}</div>
    <blockquote class="quote">“${esc(r.text)}”</blockquote>
    <div class="matchline"><strong>Reference</strong><span>${phrases(r.expected)}</span></div>` +
    methods
      .map(([key, name]) => {
        const { missed, extra, predicted } = r[key]
        const message = [
          missed.length ? "Missed · " + phrases(missed) : "",
          extra.length ? "Extra · " + phrases(extra) : "",
        ]
          .filter(Boolean)
          .join("<br>")
        return `<div class="matchline"><strong>${name}</strong><span>${phrases(predicted)}
        <small class="${message ? "warning" : "success"}">${message || "Exact match"}</small></span></div>`
      })
      .join("")
}
function listTurns() {
  const rows = subset.filter(filters[$("error-set").value])
  $("sample-count").textContent = `${rows.length} of ${subset.length} selected turns`
  $("turns").innerHTML = rows
    .map(
      (r) =>
        `<button value="${esc(r.id)}"><small>${esc(r.id)} · ${esc(r.account)}</small><span>${esc(r.text)}</span></button>`,
    )
    .join("")
  $("turns").scrollTop = 0
  $("turns").hidden = !rows.length
  if (rows.length) inspect(rows[0])
  else
    $("evidence-card").innerHTML =
      '<p class="dim">No examples match these filters. Choose All selected turns to see this sample.</p>'
  $("turns").onclick = (e) => {
    const id = e.target.closest("button")?.value
    const r = rows.find((t) => t.id === id)
    if (r) inspect(r)
  }
}
function drawScores() {
  const split = $("sample-set").value,
    group = $("group-set").value
  subset = cases.filter(
    (r) => (r.split === split || split === "All") && (r.group === group || group === "All"),
  )
  const total = subset.reduce((n, r) => n + r.expected.length, 0)
  const kind = {
    Challenge: "Written after rules and prompt were fixed.",
    Development: "Used to refine the rules.",
    All: "Includes development examples.",
  }
  $("sample").textContent = `${subset.length} turns · ${total} labeled commitments. ${kind[split]}`
  $("scores").innerHTML =
    `<table><thead><tr><th>Method</th><th>Precision</th><th>Recall</th><th>F1</th><th>Matched</th><th>Missed</th><th>Extra</th></tr></thead><tbody>` +
    methods
      .map(([key, name]) => {
        const s = score(subset, key)
        return (
          `<tr class="model-${key}"><th scope="row">${name}</th>` +
          [
            ["Precision", s.precision],
            ["Recall", s.recall],
            ["F1", s.f1],
          ]
            .map(
              ([label, v]) =>
                `<td data-name="${label}">${percent(v)}<meter min="0" max="1" value="${v || 0}" aria-hidden="true"></meter></td>`,
            )
            .join("") +
          [
            ["Matched", s.hits],
            ["Missed", s.missed],
            ["Extra", s.extra],
          ]
            .map(([label, v]) => `<td data-name="${label}">${v}</td>`)
            .join("") +
          "</tr>"
        )
      })
      .join("") +
    "</tbody></table>"
  const s = score(subset, "rules"),
    q = score(subset, "llm")
  const qOnly = subset.reduce((n, r) => n + r.rules.missed.filter((x) => r.llm.hits.includes(x)).length, 0)
  const gained = subset.reduce((n, r) => n + recovered(r).length, 0)
  $("finding").textContent = total
    ? `The current rules recovered ${gained} previously missed actions. Qwen caught ${qOnly} of the ${s.missed} remaining misses and added ${q.extra} extra predictions.`
    : `None of these turns contains a commitment. Current rules proposed ${s.extra} actions and Qwen proposed ${q.extra}. Each would need a reviewer’s attention.`
  listTurns()
}
async function initComparison() {
  const read = async (name) => {
    const res = await fetch(name + ".json", { credentials: "omit" })
    if (!res.ok) throw Error(name)
    return res.text()
  }
  const [source, g, b, m] = await Promise.all(
    ["evaluation", "grammar", "original-rules", "qwen-run"].map(read),
  )
  const model = JSON.parse(m)
  const bytes = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(source.replaceAll("\r\n", "\n")),
  )
  if (
    Array.from(new Uint8Array(bytes), (b) => b.toString(16).padStart(2, "0")).join("") !==
    model.input_sha256
  )
    throw Error("Mismatched evaluation")
  cases = compare(JSON.parse(source), JSON.parse(g), JSON.parse(b), model)
  $("sample-set").onchange = $("group-set").onchange = drawScores
  $("error-set").onchange = listTurns
  $("export-eval").onclick = () => {
    const rows = [
      [
        "turn",
        "sample",
        "account",
        "speaker",
        "group",
        "utterance",
        "expected",
        "method",
        "predicted",
        "matched",
        "missed",
        "extra",
      ],
    ]
    for (const r of subset)
      for (const [key, name] of methods)
        rows.push([
          r.id,
          r.split,
          r.account,
          r.role,
          r.group,
          r.text,
          r.expected.join(" | "),
          name,
          ...["predicted", "hits", "missed", "extra"].map((k) => r[key][k].join(" | ")),
        ])
    download("leadthread-comparison.csv", rows)
  }
  $("export-eval").disabled = false
  drawScores()
}

const fields = {
  calls: "Calls per month",
  manual: "Manual minutes per call",
  rate: "Labor cost ($/hour)",
  share: "Usable time saved (%)",
  rules: "Rules review (min/call)",
  llm: "LLM review (min/call)",
  setup: "One-time rollout ($)",
  fixed: "Monthly overhead ($)",
  input: "Input tokens per call",
  output: "Output tokens per call",
  inputPrice: "Input $ per 1M tokens",
  outputPrice: "Output $ per 1M tokens",
}
function controls(keys) {
  return (
    `<div class="cost-fields">` +
    keys
      .map((key) => {
        const [min, max, step] = limits[key]
        return `<label>${fields[key]}<input type="number" id="cost-${key}" min="${min}" max="${max}" step="${step}" required></label>`
      })
      .join("") +
    "</div>"
  )
}
const usd = (v) => money(v),
  fine = (v) => money(v, 2)
const columns = [
  ["Monthly hours freed", "hours", nfmt],
  ["Usable time value / mo", "capacity", usd],
  ["Model cost / call", "tokensPerCall", (v) => money(v, 4)],
  ["Model cost / mo", "inference", fine],
  ["Ongoing cost / mo", "running", fine],
  ["Monthly net value", "net", fine],
  ["First-year cost", "cost", fine],
  ["First-year net value", "year", fine],
  ["First-year ROI", "roi", percent],
  [
    "Payback",
    "payback",
    (v) => (v === null ? "No payback" : v === 0 ? "Immediate" : v < 0.1 ? "< 0.1 mo" : nfmt(v) + " mo"),
  ],
  ["Break-even calls / mo¹", "breakEven", (v) => (v === null ? "No break-even" : nfmt(v))],
]
function projection(a, rules, llm) {
  const base = -a.setup,
    min = Math.min(0, base, rules.year, llm.year),
    max = Math.max(0, rules.year, llm.year)
  const y = (n) => 125 - (110 * (n - min)) / (max - min || 1)
  const paths = [rules, llm]
    .map(
      (
        s,
        i,
      ) => `<path d="M18 ${y(base)} L542 ${y(s.year)}" stroke="${i ? "#00756a" : "#5943d4"}" stroke-dasharray="${i ? "7 5" : "none"}" stroke-width="${i ? 2.8 : 3.6}" fill="none" />
     <circle cx="542" cy="${y(s.year)}" r="${i ? 4 : 6}" fill="${i ? "#00756a" : "#5943d4"}"/>`,
    )
    .join("")
  return `<div class="rowline"><h2>First-year net value</h2><span class="dim">After rollout and operating costs</span></div>
    <div class="roi-legend"><span class="rules-color">Rules <b>${usd(rules.year)}</b></span><span class="llm-color">LLM <b>${usd(llm.year)}</b></span></div>
    <svg viewBox="0 0 560 142" role="img" aria-label="Cumulative net value from ${usd(base)} at launch to ${usd(rules.year)} with rules and ${usd(llm.year)} with an LLM in month 12">
      <path d="M18 15V125 M149 15V125 M280 15V125 M411 15V125 M542 15V125" stroke="#e3e6f0"/>
      <path d="M18 ${y(0)}H542" stroke="#939bb2" stroke-dasharray="4 4"/>
      ${paths}
    </svg><div class="cost-ticks"><span>Launch</span><span>3 mo</span><span>6 mo</span><span>9 mo</span><span>12 mo</span></div>
    <p class="dim">The horizontal dashed line marks break-even. Both options start with ${usd(a.setup)} in rollout costs.</p>`
}
function renderValue() {
  const inputs = Object.keys(fields).map((k) => $("cost-" + k))
  const invalid = inputs.find((node) => !node.validity.valid)
  $("export-roi").disabled = !!invalid
  $("projections").hidden = !!invalid
  $("invalid-cost").hidden = !invalid
  if (invalid) {
    $("invalid-cost").textContent = fields[invalid.id.slice(5)] + " · " + invalid.validationMessage
    return
  }
  const a = Object.fromEntries(inputs.map((n) => [n.id.slice(5), n.valueAsNumber]))
  const rules = roi(a, "rules"),
    llm = roi(a, "llm")
  $("projection").innerHTML = projection(a, rules, llm)
  const gap = llm.year - rules.year
  const verdict =
    Math.abs(gap) < 0.005
      ? "Both options have the same first-year net value."
      : `${gap > 0 ? "The LLM approach" : "The rules approach"} returns ${fine(Math.abs(gap))} more value in year one.`
  const note =
    Math.max(rules.year, llm.year) < 0
      ? " Neither option covers its costs in year one."
      : a.calls && a.rate && a.share && llm.tokensPerCall > 0 && a.manual >= a.rules && a.manual >= a.llm
        ? ` To break even against rules, the LLM needs to save ${((llm.tokensPerCall * 3600) / (a.rate * (a.share / 100))).toFixed(1)} more seconds per call.`
        : ""
  $("roi-note").textContent = verdict + note
  $("value-table").innerHTML =
    `<thead><tr><th scope="col">Metric</th><th scope="col">Rules</th><th scope="col">LLM</th></tr></thead><tbody>` +
    columns
      .map(
        ([label, k, fmt]) =>
          `<tr><th scope="row">${label}</th><td>${esc(fmt(rules[k]))}</td><td>${esc(fmt(llm[k]))}</td></tr>`,
      )
      .join("") +
    "</tbody>"
  $("export-roi").onclick = () => {
    download("leadthread-roi.csv", [
      ["Assumption", "Value"],
      ...Object.entries(fields).map(([key, label]) => [label, a[key]]),
      [],
      ["Metric", "Rules", "LLM"],
      ...columns.map(([label, k]) => [
        label,
        ...[rules, llm].map((o) =>
          o[k] === null ? "N/A" : Number((o[k] * (k === "roi" ? 100 : 1)).toFixed(6)),
        ),
      ]),
      ["ROI unit", "percentage points"],
      ["Payback unit", "months"],
      ["Assumptions only", "No realized savings measured"],
    ])
  }
}
function setupROI() {
  $("roi").innerHTML =
    `<div class="heading"><div><div class="context"><span class="led"></span>Planning scenario <span class="divide">/</span> Illustrative USD</div>
     <h1>ROI calculator</h1></div>
     <div class="pick"><label>Scenario<select id="preset"><option value="pilot">Small pilot</option><option value="team">Sales team</option><option value="scale">High volume</option><option disabled value="custom">Custom inputs</option></select></label>
     <button class="secondary" id="cost-reset">Reset</button>
     <button class="primary" id="export-roi">Download CSV</button></div></div>
     <div class="cost-layout">
       <section class="panel inset assumptions"><h2>What would change for your team?</h2>
       <p class="dim">Estimate two alternatives to manual follow-up. Use the share of freed time your team could put to productive use.</p>
       <div id="costs">
       <h3>Manual baseline</h3>${controls(["calls", "manual", "rate", "share"])}
       <h3>Human review</h3><p class="dim">Include evidence checks, editing and corrections. Quality scores are separate from these estimates.</p>
       ${controls(["rules", "llm"])}
       <h3>Implementation and operations</h3>
       ${controls(["setup", "fixed"])}
       <details class="method" open><summary>LLM usage and pricing</summary>
       <p>Use aggregate tokens for one call and its follow-up. These example rates describe a hypothetical hosted model. The recorded Qwen run used a local CPU.</p>
       ${controls(["input", "output", "inputPrice", "outputPrice"])}</details></div></section>
       <div><p id="invalid-cost" class="alert" role="alert" hidden></p>
       <div id="projections"><section class="panel inset"><div id="projection"></div>
       <p class="callout" id="roi-note" role="status"></p></section>
       <section class="panel inset costs-table"><h2>Return against manual review</h2>
         <table id="value-table"></table>
         <p class="dim">¹ Minimum monthly volume to cover operating costs and rollout in year one.</p>
         <details class="method"><summary>Assumptions and formulas</summary>
         <p>Hours freed = calls × (manual minutes − assisted minutes) ÷ 60. Value = hours × loaded hourly cost × usable share. Additional work is charged at its full cost.</p>
         <p>Model cost = calls × (input tokens × input rate + output tokens × output rate) ÷ 1,000,000. Rules incur no model fees.</p>
         <p>Annual cost = rollout + 12 × (overhead + monthly model cost). Net value = 12 × monthly usable time value − annual cost. ROI = net value ÷ annual cost. Payback divides rollout by positive monthly net value.</p>
         <p>Volume stays constant. Each method uses the same rollout and overhead assumptions. These are capacity estimates. No cash savings, revenue lift or cost of customer harm has been measured.</p></details>
       </section></div></div></div>`
  function loadPreset(key) {
    $("preset").value = key
    for (const [k, v] of Object.entries(presets[key])) $("cost-" + k).value = v
    renderValue()
  }
  $("preset").onchange = (e) => loadPreset(e.target.value)
  $("costs").oninput = () => {
    $("preset").value = "custom"
    renderValue()
  }
  $("cost-reset").onclick = () => loadPreset("team")
  loadPreset("team")
}
function route() {
  const key = ["compare", "roi"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "review"
  for (const el of document.querySelectorAll(".modes a")) {
    const name = el.hash.slice(1)
    $(name).hidden = name !== key
    if (name === key) {
      el.setAttribute("aria-current", "page")
      document.title = "LeadThread AI · " + el.textContent
    } else el.removeAttribute("aria-current")
  }
  $("audit").hidden = key !== "review"
  if (key === "compare" && !ready) {
    ready = true
    initComparison().catch(() => {
      $("sample").textContent =
        "The saved predictions could not be verified. Reload the page or check the evaluation files on GitHub."
      $("export-eval").disabled = true
      $("sample-set").disabled = $("group-set").disabled = $("error-set").disabled = true
    })
  }
  if (key === "roi" && !$("costs")) setupROI()
  window.scrollTo(0, 0)
}
window.addEventListener("hashchange", route)
route()

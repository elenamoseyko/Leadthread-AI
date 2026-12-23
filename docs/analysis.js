import { extract } from "./engine.js"

// Each turn is scored separately. Language models cannot propose a live CRM action.
export function ruleCodes(grammar, text) {
  const actions = extract(grammar, {
    meeting_date: "2026-01-05T12:00:00Z",
    seller_names: ["Speaker"],
    transcript: [{ id: "turn", speaker: "Speaker", text }],
  })
  const alias = {
    check: "review",
    evaluate: "review",
    book: "schedule",
    arrange: "schedule",
    "set up": "schedule",
    draft: "prepare",
    write: "prepare",
    create: "prepare",
  }
  return [
    ...new Set(
      actions.map(({ action, topic }) => {
        const canonical = grammar.transfer.includes(action) ? "send" : alias[action] || action
        return canonical + ":" + (topic || "other")
      }),
    ),
  ]
}

export function match(expected, predicted) {
  const missed = [...expected],
    extra = [],
    hits = []
  for (const pair of predicted) {
    const i = missed.indexOf(pair)
    if (i < 0) extra.push(pair)
    else hits.push(...missed.splice(i, 1))
  }
  return { predicted, hits, extra, missed }
}

export function score(rows, system) {
  let hits = 0,
    extra = 0,
    missed = 0
  for (const r of rows) {
    hits += r[system].hits.length
    extra += r[system].extra.length
    missed += r[system].missed.length
  }
  const ratio = (n, d) => (d ? n / d : null)
  return {
    hits,
    extra,
    missed,
    precision: ratio(hits, hits + extra),
    recall: ratio(hits, hits + missed),
    f1: ratio(2 * hits, 2 * hits + extra + missed),
  }
}

export function compare(rows, grammar, original, model) {
  if (
    !rows.length ||
    new Set(rows.map((r) => r.id)).size !== rows.length ||
    original.input_sha256 !== model.input_sha256 ||
    [original, model].some((s) => Object.keys(s.outputs).length !== rows.length)
  )
    throw Error("Incompatible replays")
  return rows.map((r) => {
    const raw = model.outputs[r.id].raw
    if (!raw) throw Error("Missing prediction")
    return {
      ...r,
      old: match(r.expected, original.outputs[r.id]),
      rules: match(r.expected, ruleCodes(grammar, r.text)),
      llm: match(r.expected, raw === "NONE" ? [] : raw.split(",")),
    }
  })
}

export const presets = {
  pilot: {
    calls: 120,
    manual: 12,
    rate: 65,
    share: 50,
    rules: 7,
    llm: 6,
    setup: 3500,
    fixed: 350,
    input: 5000,
    output: 550,
    inputPrice: 2,
    outputPrice: 8,
  },
  team: {
    calls: 800,
    manual: 12,
    rate: 65,
    share: 70,
    rules: 6,
    llm: 6,
    setup: 8000,
    fixed: 750,
    input: 5000,
    output: 550,
    inputPrice: 2,
    outputPrice: 8,
  },
  scale: {
    calls: 4000,
    manual: 12,
    rate: 65,
    share: 80,
    rules: 6,
    llm: 5,
    setup: 32000,
    fixed: 4200,
    input: 7500,
    output: 800,
    inputPrice: 2,
    outputPrice: 8,
  },
}
export const limits = {
  calls: [0, 1000000, 1],
  manual: [0, 480, 0.1],
  rate: [0, 1000, 0.01],
  share: [0, 100, 1],
  rules: [0, 480, 0.1],
  llm: [0, 480, 0.1],
  setup: [0, 100000000, 0.01],
  fixed: [0, 10000000, 0.01],
  input: [0, 2000000, 1],
  output: [0, 2000000, 1],
  inputPrice: [0, 10000, 0.01],
  outputPrice: [0, 10000, 0.01],
}
export function roi(a, method) {
  if (!["rules", "llm"].includes(method)) throw Error("Unknown method")
  for (const [key, [min, max, step]] of Object.entries(limits)) {
    const n = a[key]
    if (!Number.isFinite(n) || n < min || n > max || Math.abs(n / step - Math.round(n / step)) > 0.00001)
      throw Error("Invalid field " + key)
  }
  const minutes = a.manual - a[method]
  const hours = (a.calls * minutes) / 60
  // Lost productivity counts in full. Only time saved receives a realization discount.
  const laborPerCall = (minutes / 60) * a.rate * (minutes < 0 ? 1 : a.share / 100)
  const tokensPerCall = method === "llm" ? (a.input * a.inputPrice + a.output * a.outputPrice) / 1e6 : 0
  const capacity = a.calls * laborPerCall,
    inference = a.calls * tokensPerCall
  const running = a.fixed + inference
  const net = capacity - running
  const cost = a.setup + 12 * running
  const year = 12 * net - a.setup
  const unit = laborPerCall - tokensPerCall
  const payback = net > 0 ? a.setup / net : null
  const breakEven = unit > 0 ? Math.ceil((a.setup / 12 + a.fixed) / unit) : null
  return {
    hours,
    capacity,
    tokensPerCall,
    inference,
    running,
    net,
    cost,
    year,
    roi: cost > 0 ? year / cost : null,
    payback,
    breakEven,
  }
}

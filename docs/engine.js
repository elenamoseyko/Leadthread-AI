// Read-only analysis. Both runtimes load the same vocabulary and time rules.
const days = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"]
const test = (pattern, text) => new RegExp("\\b(?:" + pattern + ")\\b", "i").test(text)
const day = (value) => new Date(value).toISOString().slice(0, 10)
const transfer = (g, verb) => g.transfer.includes(verb)
function deadline(phrase, start) {
  if (!phrase) return null
  const date = new Date(start),
    value = phrase.toLowerCase(),
    weekday = days.indexOf(value.split(" ").at(-1))
  if (/^\d{4}-\d\d-\d\d$/.test(value))
    return Number.isFinite(Date.parse(value)) && day(value) === value ? value : null
  let offset = { tomorrow: 1, "next week": 7 }[value] || parseInt(value) || 0
  if (weekday !== -1) {
    offset = (weekday - date.getUTCDay() + 7) % 7
    if (value.startsWith("next ")) offset = 7 - ((date.getUTCDay() + 6) % 7) + ((weekday + 6) % 7)
  }
  date.setUTCDate(date.getUTCDate() + offset)
  return day(date)
}
function topics(g, text) {
  const found = Object.entries(g.topics)
    .map(([key, [, pattern]]) => [key, text.search(new RegExp("\\b(?:" + pattern + ")\\b", "i"))])
    .filter(([, pos]) => pos >= 0)
    .sort((a, b) => a[1] - b[1])
    .map(([key]) => key)
  if ((found.includes("dpa") || found.includes("nda")) && !/contract/i.test(text)) {
    return found.filter((key) => key !== "contract")
  }
  return found
}

export function extract(g, meeting) {
  const verb = new RegExp("^(" + g.verbs + ")\\b\\s*(?:over\\s+)?", "i")
  const intent = new RegExp(g.commit, "i")
  const split = new RegExp("\\s*(?:,|\\band\\b|\\bthen\\b)\\s+(?=(?:" + g.verbs + ")\\b)", "i")
  const rewrites = g.rewrite.map(([pattern, replacement]) => [new RegExp(pattern, "ig"), replacement])
  const actions = []
  for (const line of meeting.transcript) {
    const role = line.role || (meeting.seller_names.includes(line.speaker) ? "seller" : "buyer")
    const seen = new Set()
    const sentences =
      line.text
        .replaceAll("’", "'")
        .replace(new RegExp(g.quoted_promise, "ig"), "")
        .match(/[^.!?;\n]+[.!?;]?/g) || []
    for (const sentence of sentences) {
      if (sentence.endsWith("?") || new RegExp(g.uncertain, "i").test(sentence)) continue
      let normalized = sentence.trim().replace(/\s+/g, " ")
      for (const [pattern, replacement] of rewrites) normalized = normalized.replace(pattern, replacement)
      for (const phrase of normalized.split(intent).slice(1)) {
        if (!verb.test(phrase)) continue
        for (const clause of phrase.split(split)) {
          const match = clause.match(verb)
          if (!match) continue
          const action = match[1].toLowerCase()
          const body = clause.slice(match[0].length)
          let obj = body.split(/\b(?:but|except|although|and not|and won't)\b/i)[0]
          if (/\b(nothing|neither|never|no|not|instead of)\b/i.test(obj)) continue
          if (transfer(g, action)) obj = obj.replace(new RegExp(g.transfer_tail, "ig"), "")
          const due = deadline(obj.match(new RegExp(g.time, "i"))?.[1], meeting.meeting_date)
          const pieces = transfer(g, action) ? obj.split(/,\s*(?:and\s+)?|\s+and\s+/i) : [obj]
          for (const piece of pieces) {
            if (!piece.replace(/[ .;,-]/g, "")) continue
            let label = piece
              .replace(new RegExp(g.time, "ig"), "")
              .split(/\s+(?:so that|once|as soon as|and let you know|if we|if you|after we)\b/i)[0]
              .trim()
              .replace(/^(?:(?:you|you all|them|over|our|your|the|a|an|my|both|full)\s+)+/i, "")
              .replace(/^[ .;,-]+|[ .;,-]+$/g, "")
            if (!label || /^(you|it|them|that|these)$/i.test(label))
              label = action === "review" ? "requested materials" : ""
            if (!label) continue
            const ownDeadline = piece.match(new RegExp(g.time, "i"))?.[1]
            const topic = topics(g, label)[0] || ""
            if (topic) label = g.topics[topic][0]
            const description = action[0].toUpperCase() + action.slice(1) + " " + label
            if (seen.has(description)) continue
            seen.add(description)
            actions.push({
              description,
              role,
              due: ownDeadline ? deadline(ownDeadline, meeting.meeting_date) : due,
              topic,
              action,
              label,
              speaker: line.speaker,
              quote: line.text,
              evidence: line.id,
            })
          }
        }
      }
    }
  }
  return actions
}
function delivery(g, item, message) {
  const matches = (text) => {
    if (item.topic) return topics(g, text.replace(/[_-]/g, " ")).includes(item.topic)
    const words = item.label.toLowerCase().match(/[a-z0-9]{3,}/g) || []
    const actual = new Set(text.toLowerCase().match(/[a-z0-9]+/g))
    return words.length && words.every((w) => actual.has(w))
  }
  const send = transfer(g, item.action)
  if (send && message.attachments?.some(matches))
    return ["COMPLETED", "A matching file is listed in the email."]
  const pattern = send ? g.delivery : g.done[item.action]
  if (!pattern) return
  const body = message.body.split(new RegExp(g.quoted, "im"), 1)[0]
  for (const clause of body.replaceAll("’", "'").split(/[.!;\n]|\bbut\b/i)) {
    if (clause.includes("?") || new RegExp(g.negative, "i").test(clause) || !matches(clause)) continue
    if (!test(pattern, clause)) continue
    if (send && /\b(attached|enclosed|attachment)\b/i.test(clause))
      return ["REVIEW", "The email mentions an attachment, but the file list has no match."]
    return ["COMPLETED", "A later message reports completion."]
  }
}
export function analyze(g, scenario) {
  const { meeting, messages, email, asOf } = scenario
  const results = Date.parse(meeting.meeting_date) > Date.parse(asOf) ? [] : extract(g, meeting)
  const inquiry = messages.find((m) => m.sender === email)
  const domain = inquiry?.recipient.split("@")[1]
  for (const item of results) {
    item.checked = []
    item.status = item.due && item.due < day(asOf) ? "MISSED" : "PENDING"
    item.reason =
      item.status === "MISSED"
        ? "The deadline passed without a matching delivery in the available emails."
        : item.due
          ? "The deadline has not passed."
          : "No deadline was stated."
    for (const msg of [...messages].sort((a, b) => Date.parse(a.timestamp) - Date.parse(b.timestamp))) {
      if (
        Date.parse(msg.timestamp) <= Date.parse(meeting.meeting_date) ||
        Date.parse(msg.timestamp) > Date.parse(asOf)
      )
        continue
      const [seller, buyer] =
        item.role === "seller" ? [msg.sender, msg.recipient] : [msg.recipient, msg.sender]
      if (seller.split("@")[1] !== domain || buyer !== email) continue
      item.checked.push(msg.id)
      const result = delivery(g, item, msg)
      if (result && item.status !== "COMPLETED") {
        ;[item.status, item.reason] = result
        item.proof = msg.id
      }
    }
  }
  return results
}
export function conflicts(scenario) {
  const conflicts = []
  for (const alias of scenario.meeting.participants) {
    if (scenario.meeting.seller_names.includes(alias)) continue
    const candidates = scenario.profiles.filter(
      (p) =>
        p.company === scenario.company &&
        [p.name, p.name.split(" ")[0]].some((n) => n.toLowerCase() === alias.toLowerCase()),
    )
    if (candidates.length && (candidates.length > 1 || alias !== scenario.lead || !alias.includes(" "))) {
      conflicts.push({ alias, candidates })
    }
  }
  return conflicts
}

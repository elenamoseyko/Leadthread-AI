import { analyze, conflicts } from "./engine.js"

const $ = (id) => document.getElementById(id)
const paths = {
  info: "M12 11v6m0-10v.2 M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0",
  code: "m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16",
  history: "M3 11a9 9 0 1 1 2 7M3 5v6h6m3-4v5l3 2",
  rotate: "M4 10a8 8 0 1 1 1 7M4 4v6h6",
  edit: "M15 5l4 4M4 20l5-1L21 7a2 2 0 0 0 0-3l-1-1a2 2 0 0 0-3 0L5 15z",
  down: "m6 9 6 6 6-6",
  next: "M4 12h16m-6-6 6 6-6 6",
  layers: "m12 3 10 5-10 5L2 8z M2 12l10 5 10-5M2 16l10 5 10-5",
  clock: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2",
  check: "m8 12 3 3 5-6M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0",
  calendar: "M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2M7 3v4m10-4v4M3 10h18M7 14h2m4 0h2",
  people:
    "M15 20v-1a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v1M12 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M16 4a4 4 0 0 1 0 8m1 3a5 5 0 0 1 5 5",
  timeline: "M5 5h.01M5 12h.01M5 19h.01M10 5h11M10 12h11M10 19h11M5 5v14",
  file: "M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9zM13 2v7h7M8 13h8m-8 4h6",
  database: "M3 6a9 3.5 0 1 0 18 0 9 3.5 0 1 0-18 0M3 6v12a9 3.5 0 0 0 18 0V6M3 12a9 3.5 0 0 0 18 0",
  mail: "M4 4h16q2 0 2 2v12q0 2-2 2H4q-2 0-2-2V6q0-2 2-2M2 6l10 7L22 6",
  shield: "M12 2 3 6v5q0 7 9 11 9-4 9-11V6zM8 12l3 3 5-6",
  close: "m6 6 12 12M6 18 18 6",
  lock: "M6 10h12q2 0 2 2v7q0 2-2 2H6q-2 0-2-2v-7q0-2 2-2M8 10V7a4 4 0 0 1 8 0v3M12 14v3",
  download: "M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4",
}
const icon = (key) =>
  `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[key]}"/></svg>`
const esc = (value) =>
  String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;")
const initials = (value) =>
  value
    .split(" ")
    .slice(0, 2)
    .map((v) => v[0])
    .join("")
const fmt = (value) =>
  new Date(value).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" })
const labels = { MISSED: "Overdue", COMPLETED: "Completed", PENDING: "Pending", REVIEW: "Verify file" }
const modal = $("modal")
let grammar, cases, current, state
const screens = new Map()
const steps = [
  ["all", "Commitments", "layers"],
  ["MISSED", "Overdue", "clock"],
  ["COMPLETED", "Completed", "check"],
  ["PENDING", "Open", "calendar"],
]
for (const el of document.querySelectorAll("[data-icon]")) {
  if (el.closest(".navtools")) {
    el.setAttribute("aria-label", el.textContent)
    el.title = el.textContent
  }
  el.insertAdjacentHTML("afterbegin", icon(el.dataset.icon))
}

function log(text) {
  state.events.push({
    time: new Date().toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }),
    text,
  })
  $("status").textContent = text
}
function initialize(data) {
  const items = analyze(grammar, data)
  const missed = items.filter((a) => a.status === "MISSED" && a.role === "seller")
  const subject = missed.map((a) => a.label).join(" and ")
  const identity = conflicts(data)
  const next =
    items.find((a) => a.status === "MISSED") || items.find((a) => a.status === "REVIEW") || items[0]
  state = {
    data,
    items,
    missed,
    identity,
    contacts: [],
    events: [],
    tab: "evidence",
    filter: "all",
    selected: next,
    crm: "Pending",
    reviewed: false,
    stage: "Discovery",
    tasks: [],
    subject: "Following up on " + subject,
    body: `Hi ${data.lead.split(" ")[0]},\n\nI’m following up on the ${subject}. Could you confirm what you’ve received so far? I’ll check on any outstanding items.\n\nBest,\n${data.seller.split(" ")[0]}`,
  }
  screens.set(current, state)
  log("Analyzed " + items.length + " commitments across the call and follow-up emails.")
  $("status").textContent = ""
}
function loadCase(i) {
  current = i
  if (screens.has(i)) state = screens.get(i)
  else initialize(structuredClone(cases[i]))
  $("status").textContent = ""
  render()
}
function showDialog(title, body, actions = "") {
  $("dialogTitle").textContent = title
  $("modalbody").innerHTML = body
  $("modalactions").innerHTML = actions
  if (!modal.open) modal.showModal()
  modal.scrollTop = 0
}
const cancel = `<button class="secondary" id="cancel">Cancel</button>`
const btn = (id, label, kind = "primary", symbol = "") =>
  `<button id="${id}" class="${kind}">${esc(label)}${symbol ? icon(symbol) : ""}</button>`
const section = (title, description) =>
  `<div class="block"><h3>${esc(title)}</h3><p>${esc(description)}</p></div>`
const empty = (title, description) =>
  `<div class="empty"><h3>${esc(title)}</h3><p>${esc(description)}</p></div>`
const byStatus = (key) =>
  state.items.filter(
    (a) => key === "all" || a.status === key || (key === "PENDING" && a.status === "REVIEW"),
  )
const locked = () => state.identity.length > 0
const avatar = (name, role) => `<span class="avatar ${role}">${esc(initials(name))}</span>${esc(name)}`
const message = (
  m,
) => `<details><summary>${icon("mail")}<span>${esc(m.subject)}</span><small>${fmt(m.timestamp)}</small>${icon("down")}</summary>
  <p>${esc(m.sender)} → ${esc(m.recipient)} · ${esc(m.id)}</p><p>${esc(m.body)}</p>
  <p>${m.attachments?.length ? "Files · " + esc(m.attachments.join(", ")) : "No files listed"}</p></details>`
function checkpoint() {
  const issue = state.identity[0]
  const box = $("checkpoint")
  box.hidden = !issue && !state.contacts.length
  box.className = issue ? "" : "ok"
  if (box.hidden) return
  const who = issue ? issue.alias : state.contacts.map((c) => c.name).join(", ")
  const title = issue ? "Confirm who joined the call" : "Identity confirmed"
  const text = issue
    ? `${issue.candidates.length} possible matches for “${who}”. Confirm the contact before approving changes.`
    : who + " · " + state.contacts.map((c) => c.title).join(", ")
  box.innerHTML =
    `<span class="tile">${icon(issue ? "people" : "check")}</span><div><h3>${title}</h3><p>${esc(text)}</p></div>` +
    (issue
      ? btn("match", "Resolve identity", "primary", "next")
      : btn("reviewContacts", "View match", "secondary"))
}
function render() {
  $("badge").textContent = initials(state.data.company)
  $("call").textContent =
    state.data.lead +
    " · " +
    fmt(state.data.meeting.meeting_date) +
    ", " +
    state.data.meeting.meeting_date.slice(0, 4)
  $("metrics").innerHTML = steps
    .map(
      ([key, text, symbol]) =>
        `<button class="metric" data-filter="${key}" aria-pressed="${state.filter === key}"><span class="tile ${key}">${icon(symbol)}</span>
    <div><strong>${byStatus(key).length}</strong><small>${text}</small></div></button>`,
    )
    .join("")
  checkpoint()
  const list = byStatus(state.filter)
  $("list").innerHTML = list.length
    ? list
        .map(
          (
            item,
          ) => `<button data-index="${state.items.indexOf(item)}" aria-pressed="${item === state.selected}" class="item">
    <span class="line"><span class="title">${esc(item.description)}</span><span class="pill ${item.status}">${labels[item.status]}</span></span>
    <span class="author">${avatar(item.speaker, item.role)}<span class="dot">·</span>${item.due ? "Due " + fmt(item.due) : "No due date"}</span></button>`,
        )
        .join("")
    : empty(
        state.items.length ? "No matches" : "No commitments found",
        state.items.length
          ? "Choose another status to see more items."
          : "Edit the call to include an explicit promise.",
      )
  $("queuefoot").innerHTML =
    icon("clock") +
    "Reviewed through " +
    fmt(state.data.asOf) +
    ", " +
    state.data.asOf.slice(0, 4) +
    " · " +
    state.data.messages.length +
    " emails"
  detail()
}
function gate() {
  return `<div class="alert">${icon("lock")}Resolve the participant’s identity to continue.</div><div class="actions">${btn("matchNow", "Resolve identity")}</div>`
}
function detail() {
  for (const tab of document.querySelectorAll("[data-tab]"))
    tab.setAttribute("aria-pressed", String(state.tab === tab.dataset.tab))
  const el = $("detail"),
    item = state.selected
  if (state.tab === "evidence") {
    if (!item) {
      el.innerHTML = empty("No selection", "Select a commitment to inspect its source.")
      return
    }
    const emails = item.checked.map((id) => state.data.messages.find((m) => m.id === id))
    el.innerHTML = `<div class="kicker">Call transcript</div><div class="quote">
      <blockquote>“${esc(item.quote)}”</blockquote><div class="author">${avatar(item.speaker, item.role)}<span class="dot">·</span>${esc(item.evidence)}</div></div>
      <p class="why"><strong>${labels[item.status]}${item.proof ? " · " + esc(item.proof) : ""}</strong>${esc(item.reason)}</p>
      ${emails.length ? emails.map(message).join("") : '<p class="muted">No later messages in this direction.</p>'}
      <div class="actions">${btn("preview", "Review CRM changes", "secondary", "next")}</div>`
    return
  }
  if (!state.missed.length) {
    const uncertain = state.items.some((item) => item.status === "REVIEW")
    el.innerHTML = empty(
      uncertain ? "Verify the attachment first" : "No overdue seller tasks",
      uncertain
        ? "Open Edit inputs and check the email file list before taking action."
        : "No CRM change or follow-up is proposed for this case.",
    )
    return
  }
  if (state.tab === "crm") {
    const done = state.crm !== "Pending"
    el.innerHTML =
      `<div class="kicker">${done ? state.crm : "Proposed"} · Demo CRM</div><h3>${esc(state.data.company)}</h3>` +
      section(
        "Opportunity stage",
        state.crm === "Rejected" ? "Discovery · unchanged" : "Discovery → Objection Handling",
      ) +
      state.missed
        .map((a) =>
          section(
            (state.crm === "Approved"
              ? "Task created · "
              : state.crm === "Rejected"
                ? "Skipped · "
                : "Create task · ") + a.description,
            a.speaker + " · " + a.evidence + " · " + a.reason,
          ),
        )
        .join("") +
      (locked()
        ? gate()
        : done
          ? `<div class="alert ok">${icon("check")}${state.crm === "Approved" ? "Changes applied to the simulated CRM." : "Rejected. The simulated CRM is unchanged."}</div>
        <div class="actions">${btn("viewDraft", "Review follow-up", "primary", "next")}</div>`
          : `<div class="actions">${btn("reject", "Reject", "secondary")}${btn("approve", "Approve changes", "primary", "check")}</div>`)
    return
  }
  const disabled = state.reviewed ? "disabled" : ""
  el.innerHTML =
    `<div class="kicker">Email draft · Local only</div><p class="muted">To ${esc(state.data.lead)} &lt;${esc(state.data.email)}&gt;</p>
    <div class="group"><label>Subject<input type="text" id="subject" maxlength="180" value="${esc(state.subject)}" ${disabled}></label>
    <label>Message<textarea maxlength="2500" id="body" ${disabled}>${esc(state.body)}</textarea></label></div>
    <p class="muted">No files attached. This demo cannot send email.</p>` +
    (locked()
      ? gate()
      : state.reviewed
        ? `<div class="alert ok">${icon("check")}Draft approved locally. Nothing was sent.</div><div class="actions">${btn("revise", "Revise", "secondary")}${btn("download", "Download .txt", "primary", "download")}</div>`
        : `<div class="actions">${btn("approveDraft", "Approve draft", "primary", "check")}</div>`)
}
function reviewIdentity() {
  const issue = state.identity[0]
  if (!issue) return
  const quote = state.data.meeting.transcript.find((l) => l.speaker === issue.alias)
  showDialog(
    "Resolve identity",
    `<p>Which profile matches <strong>${esc(issue.alias)}</strong> at ${esc(state.data.company)}?</p>
    ${quote ? '<p class="quote">“' + esc(quote.text) + "”</p>" : ""}
    <p class="muted">For this simulation, choose a profile or defer the decision. No contact is selected automatically.</p>` +
      issue.candidates
        .map(
          (p, i) =>
            `<label class="option"><input type="radio" name="candidate" value="${i}"><span><strong>${esc(p.name)}</strong><small>${esc(p.title)}</small></span></label>`,
        )
        .join(""),
    btn("defer", "Defer", "secondary") +
      '<button id="confirm" class="primary" disabled>Confirm match</button>',
  )
  $("modalbody").onchange = () => {
    $("confirm").disabled = !document.querySelector('[name="candidate"]:checked')
  }
  $("confirm").onclick = () => {
    const choice = document.querySelector('[name="candidate"]:checked')
    const profile = choice && issue.candidates[Number(choice.value)]
    if (!profile) return
    state.contacts.push(profile)
    state.identity.shift()
    log("Matched " + issue.alias + " to " + profile.name + " · " + profile.title + ".")
    modal.close()
    state.tab = state.tab === "evidence" ? "crm" : state.tab
    render()
    switchTab(state.tab)
  }
  $("defer").onclick = () => {
    modal.close()
    log("Identity deferred. Approval remains locked.")
  }
}
function showTimeline() {
  const meeting = state.data.meeting
  const rows = state.data.messages.map((m) => [m.timestamp, message(m)])
  const transcript = meeting.transcript
    .map((t) => {
      const actions = state.items.filter((a) => a.evidence === t.id).map((a) => a.description)
      const found = actions.length ? actions.join(" · ") : "No action extracted"
      return `<p><strong>${esc(t.speaker)}</strong> · ${esc(t.id)}<br>${esc(t.text)}<br><small class="accent">${esc(found)}</small></p>`
    })
    .join("")
  rows.push([
    meeting.meeting_date,
    `<div class="block"><p class="kicker">Call · ${fmt(meeting.meeting_date)}</p><h3>${esc(meeting.summary)}</h3>
    ${transcript}</div>`,
  ])
  showDialog(
    "Relationship timeline",
    rows
      .sort((a, b) => a[0].localeCompare(b[0]))
      .map((r) => r[1])
      .join(""),
  )
}
function editInputs() {
  const data = state.data
  showDialog(
    "Edit inputs",
    `<p>Try changing a deadline, removing a promise or adding delivery evidence. Reanalysis resets local approvals for this account.</p>
    <p class="muted">Use fictional text only. Your edits stay in this tab.</p>
    <div class="group"><h3>Call · ${fmt(data.meeting.meeting_date)}</h3>` +
      data.meeting.transcript
        .map(
          (t, i) =>
            `<label>${esc(t.speaker)} · ${esc(t.id)}<textarea id="line${i}" maxlength="900">${esc(t.text)}</textarea></label>`,
        )
        .join("") +
      "<h3>Follow-up emails</h3>" +
      data.messages
        .map((m, i) =>
          m.timestamp <= data.meeting.meeting_date
            ? ""
            : `<label>${esc(m.subject)} · ${fmt(m.timestamp)}<textarea id="email${i}" maxlength="1200">${esc(m.body)}</textarea></label>
      <label>File names, separated by commas<input type="text" id="files${i}" maxlength="300" value="${esc((m.attachments || []).join(", "))}"></label>`,
        )
        .join("") +
      "</div>",
    cancel + btn("rerun", "Analyze changes", "primary", "next"),
  )
  $("rerun").onclick = () => {
    const copy = structuredClone(data)
    copy.meeting.transcript.forEach((t, i) => {
      t.text = $("line" + i).value
    })
    copy.messages.forEach((m, i) => {
      if (!$("email" + i)) return
      m.body = $("email" + i).value
      m.attachments = $("files" + i)
        .value.split(",")
        .map((v) => v.trim())
        .filter(Boolean)
    })
    initialize(copy)
    log("Reanalyzed edited inputs. Earlier approvals were cleared.")
    modal.close()
    render()
  }
}
function record() {
  const { data, items, events, crm, tasks, stage, reviewed, contacts } = state
  const summary = {
    account: data.company,
    asOf: data.asOf,
    contacts,
    items,
    crm,
    tasks,
    stage,
    reviewed,
    events,
  }
  showDialog(
    "Activity log",
    `<p class="muted">${esc(data.company)} · This tab only</p>` +
      section("Simulated CRM", stage + " · " + tasks.length + " new tasks") +
      events.map((row) => section(row.time, row.text)).join(""),
    btn("export", "Download log", "secondary", "download"),
  )
  $("export").onclick = () => save("leadthread-log.json", JSON.stringify(summary, null, 2))
}
function save(filename, content) {
  const a = document.createElement("a")
  a.href = URL.createObjectURL(new Blob([content], { type: "text/plain;charset=utf-8" }))
  a.download = filename
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}
function switchTab(key) {
  state.tab = key
  detail()
  if (matchMedia("(max-width:840px)").matches)
    document.querySelector(".detail").scrollIntoView({ block: "start" })
}
const actions = {
  guide: () =>
    showDialog(
      "How it works",
      "<p>LeadThread checks what a sales team promised against its follow-up emails.</p>" +
        section(
          "1. Inspect the evidence",
          "Select a commitment and expand the emails checked for delivery. In Timeline, compare the full call with the extracted list to catch omissions.",
        ) +
        section(
          "2. Resolve identity",
          "In Aether Dynamics two people match David. Choose Defer and inspect the evidence. CRM changes and the draft stay locked until you confirm a contact.",
        ) +
        section(
          "3. Review each action",
          "Approve or reject the simulated CRM changes. Edit and approve the follow-up separately. Nothing is sent.",
        ) +
        section(
          "4. Test a different outcome",
          "Edit the source text or choose another account. Rules cover explicit English promises. Missing evidence can also mean a missing email. This is a review aid.",
        ) +
        section(
          "5. Compare quality and cost",
          "Rules vs. LLM shows predictions from a recorded model run. ROI calculator lets you price review time and model usage. Neither tool changes the account.",
        ) +
        '<p class="muted">All data is synthetic. The demo runs in this browser tab. Reload to clear all changes.</p>',
    ),
  close: () => modal.close(),
  cancel: () => modal.close(),
  inputs: editInputs,
  match: reviewIdentity,
  matchNow: reviewIdentity,
  reviewContacts: () =>
    showDialog(
      "Confirmed participants",
      state.contacts.map((c) => section(c.name, c.title + " · " + c.company)).join(""),
    ),
  preview: () => switchTab("crm"),
  viewDraft: () => switchTab("draft"),
  timeline: showTimeline,
  audit: record,
  reset: () => {
    initialize(structuredClone(cases[current]))
    render()
    log("Restored original scenario.")
  },
  approve: () => decide(true),
  reject: () => decide(false),
  approveDraft: () => {
    if (locked() || state.reviewed || !state.missed.length) return
    if (!state.subject.trim() || !state.body.trim()) {
      $("status").textContent = "Add a subject and message before approval."
      $(state.subject.trim() ? "body" : "subject").focus()
      return
    }
    state.reviewed = true
    log("Approved the local draft. No email was sent.")
    detail()
  },
  revise: () => {
    state.reviewed = false
    log("Draft reopened for review.")
    detail()
  },
  download: () => {
    if (state.reviewed && !locked())
      save("leadthread-draft.txt", `To: ${state.data.email}\nSubject: ${state.subject}\n\n${state.body}\n`)
  },
}
function decide(accept) {
  if (locked() || state.crm !== "Pending" || !state.missed.length) return
  state.crm = accept ? "Approved" : "Rejected"
  if (accept) {
    state.stage = "Objection Handling"
    state.tasks = state.missed.map((a) => ({ owner: a.speaker, task: a.description, source: a.evidence }))
  }
  log(state.crm + " the CRM changes in this simulation.")
  detail()
}
$("case").onchange = (e) => loadCase(Number(e.target.value))
$("detail").oninput = (e) => {
  if (["subject", "body"].includes(e.target.id) && !state.reviewed) state[e.target.id] = e.target.value
}
modal.onclose = () => {
  $("modalbody").onchange = null
}
document.addEventListener("click", (event) => {
  const b = event.target.closest("button")
  if (!b || b.disabled) return
  if (b.id === "guide" || b.id === "close" || b.id === "cancel") {
    actions[b.id]()
    return
  }
  if (!state) return
  const { tab, filter, index } = b.dataset
  if (tab) switchTab(tab)
  else if (filter) {
    state.filter = filter
    state.selected = byStatus(filter)[0]
    state.tab = "evidence"
    render()
  } else if (index !== undefined) {
    state.selected = state.items[Number(index)]
    state.tab = "evidence"
    render()
    switchTab("evidence")
  } else if (Object.hasOwn(actions, b.id)) actions[b.id]()
})
async function read(name) {
  const response = await fetch(name + ".json", { credentials: "omit" })
  if (!response.ok) throw Error("Missing dataset")
  return response.json()
}
async function start() {
  ;[cases, grammar] = await Promise.all([read("cases"), read("grammar")])
  $("case").replaceChildren(...cases.map((c, i) => new Option(c.company, i)))
  loadCase(0)
  for (const id of ["case", "inputs", "timeline", "reset"]) $(id).disabled = false
}
start().catch(() => {
  $("status").textContent =
    "Unable to load the demo. Reload the page or follow the local server instructions on GitHub."
})

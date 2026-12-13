const state = store.get("sessionStorage", "current");
if (!state?.sections) location.replace("/create");

const persist = () => store.set("sessionStorage", "current", state);

function showTab(name) {
  if (!["analysis", "brief", "checklist", "questions"].includes(name)) name = state.analysis ? "analysis" : "brief";
  document.querySelectorAll(".panel").forEach((p) => (p.hidden = p.id !== name));
  document.querySelectorAll(".tab[data-tab]").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  history.replaceState(null, "", `#${name}`);
  if (name === "brief") resize();
}

function cards(target, items, build) {
  $(target).replaceChildren(...(items.length ? items.map(build) : [el("p", { className: "muted", textContent: "Nothing detected." })]));
}

function renderAnalysis() {
  const a = state.analysis;
  // A reopened saved brief holds only the brief and checklist.
  if (!a) {
    document.querySelectorAll('[data-tab="analysis"], [data-tab="questions"]').forEach((t) => (t.hidden = true));
    return;
  }
  $("#stats").replaceChildren(...[["Project type", a.confirmed.length ? a.project_type : "Unknown"], ["Confirmed", a.confirmed.length], ["Unclear", a.unclear.length], ["Missing", a.missing.length]]
    .map(([k, v]) => el("div", { className: "card stat" }, el("small", { textContent: k }), el("strong", { textContent: v }))));
  $("#original").textContent = state.text;
  cards("#confirmed", a.confirmed, (c) => el("div", { className: "card item good" }, el("h3", { textContent: c.label }), el("p", { className: "quote", textContent: `“${c.evidence}”` })));
  cards("#unclear", a.unclear, (u) => el("div", { className: "card item warn" }, el("h3", { textContent: `“${u.phrase}”` }), el("p", { textContent: u.reason })));
  cards("#missing", a.missing, (m) => el("div", { className: "card item bad" }, el("h3", { textContent: m.label }), el("span", { className: `tag ${m.priority.toLowerCase()}`, textContent: `${m.priority} priority` })));
  $("#excluded-box").hidden = !a.excluded.length;
  cards("#excluded", a.excluded, (x) => el("div", { className: "card item" }, el("h3", { textContent: x.label }), el("p", { className: "quote", textContent: `“${x.evidence}”` })));
  cards("#question-list", state.questions, (q) => el("li", { className: "card row between" }, el("span", { textContent: q.question }), el("span", { className: `tag ${q.priority.toLowerCase()}`, textContent: q.priority })));
}

// ---- Brief ----
let editing = false;

function resize() {
  document.querySelectorAll("#sections textarea").forEach((t) => {
    t.style.height = "auto";
    t.style.height = `${t.scrollHeight + 4}px`;
  });
}

function setEditing(on) {
  editing = on;
  document.querySelectorAll("#sections textarea").forEach((t) => (t.readOnly = !on));
  $("#sections").classList.toggle("editing", on);
  $("#edit").textContent = on ? "Stop Editing" : "Edit";
}

function renderBrief() {
  $("#sections").replaceChildren(...state.sections.map((s, i) => {
    const area = el("textarea", { id: `s-${s.key}`, value: s.content, readOnly: true, rows: 2 });
    area.addEventListener("input", () => { s.content = area.value; persist(); resize(); });
    return el("div", { className: "card" }, el("label", { htmlFor: area.id, textContent: `${i + 1}. ${s.title}` }), area);
  }));
}

async function save() {
  const body = { sections: state.sections, checklist: state.checklist };
  try {
    if (state.id) {
      try {
        await api(`/api/briefs/${state.id}`, { method: "PUT", body });
      } catch (e) {
        if (e.status !== 404) throw e;
        state.id = null;
      }
    }
    if (!state.id) {
      state.id = (await api("/api/briefs", { body })).id;
      const saved = store.get("localStorage", "saved") || [];
      const source = state.text || state.sections[0].content;
      saved.unshift({ id: state.id, name: `${source.slice(0, 60)}… (${new Date().toLocaleDateString()})` });
      store.set("localStorage", "saved", saved);
    }
    persist();
    setEditing(false);
    toast("Changes saved");
  } catch (e) { toast(e.message); }
}

$("#edit").addEventListener("click", () => {
  setEditing(!editing);
  if (editing) $("#sections textarea").focus();
});
$("#save").addEventListener("click", save);
$("#save-checklist").addEventListener("click", save);
$("#copy").addEventListener("click", () =>
  copyText(state.sections.map((s, i) => `${i + 1}. ${s.title}\n${s.content}`).join("\n\n"), "Brief copied"));
$("#pdf").addEventListener("click", async () => {
  try {
    const file = await api("/api/export/pdf", { body: { sections: state.sections }, blob: true });
    const link = el("a", { href: URL.createObjectURL(file), download: "project-brief.pdf" });
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    toast("PDF downloaded");
  } catch (e) { toast(e.message); }
});

// ---- Checklist ----
function progress() {
  const done = state.checklist.filter((t) => t.status === "Done").length;
  const total = state.checklist.length;
  $("#bar").style.width = `${total ? (100 * done) / total : 0}%`;
  $("#progress-text").textContent = `${done} of ${total} tasks completed`;
}

function renderChecklist() {
  $("#tasks").replaceChildren(...state.checklist.map((task) => {
    const box = el("input", { type: "checkbox", checked: task.status === "Done" });
    const select = el("select", { ariaLabel: `Status of ${task.task}` }, ...["To do", "In progress", "Done"].map((s) => el("option", { textContent: s })));
    select.value = task.status;
    const row = el("li", { className: "card row between task" }, el("label", {}, box, el("span", { textContent: task.task })), select);
    const set = (status) => {
      task.status = select.value = status;
      box.checked = status === "Done";
      row.classList.toggle("done", box.checked);
      persist();
      progress();
    };
    box.addEventListener("change", () => set(box.checked ? "Done" : "To do"));
    select.addEventListener("change", () => set(select.value));
    row.classList.toggle("done", box.checked);
    return row;
  }));
  progress();
}

$("#copy-questions").addEventListener("click", () =>
  copyText(state.questions.map((q, i) => `${i + 1}. ${q.question}`).join("\n"), "Questions copied"));

document.querySelectorAll(".tab[data-tab]").forEach((t) => t.addEventListener("click", () => showTab(t.dataset.tab)));

renderAnalysis();
renderBrief();
renderChecklist();
showTab(location.hash.slice(1));
window.addEventListener("resize", resize);

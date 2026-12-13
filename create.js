const EXAMPLE = "Build a modern e-commerce website with a homepage, product pages, shopping cart and payment options. Complete the project as soon as possible.";
const input = $("#request");
const errorBox = $("#error");

function update() {
  $("#counter").textContent = `${input.value.length} / ${$("#counter").dataset.max} characters`;
  errorBox.hidden = true;
}
input.addEventListener("input", update);
$("#example").addEventListener("click", () => { input.value = EXAMPLE; update(); input.focus(); });
$("#clear").addEventListener("click", () => { input.value = ""; update(); input.focus(); });

$("#analyse").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  errorBox.hidden = true;
  button.disabled = true;
  button.textContent = "Analysing…";
  try {
    const data = await api("/api/brief", { body: { text: input.value } });
    if (!store.set("sessionStorage", "current", { ...data, text: input.value.trim() })) {
      throw new Error("Your browser is blocking storage. Please allow it for this site and try again.");
    }
    location.href = "/results";
  } catch (e) {
    errorBox.textContent = e.message;
    errorBox.hidden = false;
    button.disabled = false;
    button.textContent = "Analyse Request";
  }
});

input.value = store.get("sessionStorage", "current")?.text || "";
update();

function showSaved() {
  const saved = store.get("localStorage", "saved") || [];
  $("#saved").hidden = !saved.length;
  $("#saved-list").replaceChildren(...saved.map((item) => {
    const open = el("button", { className: "btn", textContent: "Open" });
    const remove = el("button", { className: "btn", textContent: "Delete" });
    const forget = () => {
      store.set("localStorage", "saved", saved.filter((s) => s.id !== item.id));
      showSaved();
    };
    open.addEventListener("click", async () => {
      try {
        const data = await api(`/api/briefs/${item.id}`, { method: "GET" });
        store.set("sessionStorage", "current", { ...data, id: item.id });
        location.href = "/results#brief";
      } catch (e) {
        toast(e.message);
        if (e.status === 404) forget();
      }
    });
    remove.addEventListener("click", async () => {
      if (!confirm("Delete this saved brief permanently?")) return;
      try {
        await api(`/api/briefs/${item.id}`, { method: "DELETE" });
        forget();
        toast("Brief deleted");
      } catch (e) { toast(e.message); }
    });
    return el("li", { className: "card row between" }, el("span", { textContent: item.name }), el("div", { className: "row" }, open, remove));
  }));
}
showSaved();
window.addEventListener("pageshow", (e) => { if (e.persisted) location.reload(); });

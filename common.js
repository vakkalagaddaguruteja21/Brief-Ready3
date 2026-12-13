const $ = (s) => document.querySelector(s);

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

// Browser storage can be blocked, so every access is guarded.
const store = {
  get(area, key) { try { return JSON.parse(window[area].getItem(key)); } catch { return null; } },
  set(area, key, value) { try { window[area].setItem(key, JSON.stringify(value)); return true; } catch { return false; } },
};

let toastTimer;
function toast(message) {
  const t = $("#toast");
  t.textContent = message;
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 2600);
}

async function api(url, { method = "POST", body, blob = false } = {}) {
  let res;
  try {
    res = await fetch(url, {
      method,
      headers: body ? { "Content-Type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
      signal: AbortSignal.timeout(20000),
    });
  } catch {
    throw new Error("Cannot reach the server. Check your connection and that the app is running.");
  }
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    const error = new Error(data.error || `The server returned an error (${res.status}).`);
    error.status = res.status;
    throw error;
  }
  if (res.status === 204) return null;
  try {
    return blob ? await res.blob() : await res.json();
  } catch {
    throw new Error("The server sent an invalid response. Please try again.");
  }
}

async function copyText(text, done) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const area = el("textarea", { value: text });
    document.body.append(area);
    area.select();
    const ok = document.execCommand("copy");
    area.remove();
    if (!ok) return toast("Copy failed. Please select the text and copy it manually.");
  }
  toast(done);
}

const menu = $(".menu-btn");
menu.addEventListener("click", () => menu.setAttribute("aria-expanded", $(".nav").classList.toggle("open")));
$(".nav nav").addEventListener("click", () => $(".nav").classList.remove("open"));

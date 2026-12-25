const $ = id => document.getElementById(id);
const level = risk => risk >= 70 ? "high" : risk >= 40 ? "mid" : "low";
const el = (tag, text, cls) => Object.assign(document.createElement(tag), { textContent: text, className: cls || "" });

async function loadHistory() {
  const rows = await (await fetch("/api/history")).json();
  $("history").replaceChildren(...rows.map(r => el("li", `${r.verdict} (${r.risk}%): ${r.url}`, level(r.risk))));
}

$("form").addEventListener("submit", async e => {
  e.preventDefault();
  $("result").textContent = "Checking...";
  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: $("url").value })
    });
    if (!res.ok) throw new Error("Server error " + res.status);
    const d = await res.json();
    const box = el("div", "", "report " + level(d.risk));
    const list = document.createElement("ul");
    list.append(...d.reasons.map(t => el("li", t)));
    box.append(el("h2", `${d.verdict}: ${d.risk}%`), el("p", d.url), list,
               el("p", "This is an estimate, not a guarantee that a site is safe."));
    $("result").replaceChildren(box);
    loadHistory();
  } catch (err) {
    $("result").textContent = "Could not check that link. " + err.message;
  }
});
loadHistory();
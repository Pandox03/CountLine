const $ = (id) => document.getElementById(id);
let controles = [];
let filtre = "";

function el(tag, props = {}, ...enfants) {
  const n = Object.assign(document.createElement(tag), props);
  n.append(...enfants);
  return n;
}
const td = (...c) => el("td", {}, ...c);
const txt = (tag, textContent, className = "") => el(tag, { textContent, className });

function dateFr(d) {
  const [j, h] = d.split(" ");
  return `${j.split("-").reverse().join("/")} ${h.slice(0, 5)}`;
}

function kpi(nom, valeur) {
  return el("div", { className: "kpi" }, txt("span", nom), txt("strong", valeur));
}

async function supprimer(c) {
  if (!confirm(`Supprimer le contrôle n° ${c.id} (${c.lot}) ?`)) return;
  const rep = await fetch(`/api/historique/${c.id}`, { method: "DELETE" });
  if (rep.ok) {
    controles = controles.filter((x) => x.id !== c.id);
    rendre();
  } else alert("Suppression impossible.");
}

function ligne(c) {
  const src = `/historique/${c.id}.jpg`;
  const suppr = el("button", { type: "button", className: "lien danger", textContent: "Supprimer" });
  suppr.addEventListener("click", () => supprimer(c));
  const pieces = c.lignes.filter((l) => l.trouve || l.attendu)
    .map((l) => `${l.nom} ${l.trouve}${l.attendu === null ? "" : "/" + l.attendu}`).join(" · ") || "—";
  return el("tr", {},
    td(el("a", { href: src, target: "_blank", rel: "noopener" }, el("img", { src, alt: `Photo du contrôle ${c.id}`, loading: "lazy" }))),
    td(txt("strong", c.lot), txt("small", `N° ${c.id}`)),
    td(c.kit),
    td(txt("span", c.statut_nom, `badge ${c.statut}`), txt("small", c.detail)),
    td(pieces),
    td(dateFr(c.date)),
    el("td", { className: "actions" }, el("a", { className: "lien", href: `/historique/${c.id}.pdf`, textContent: "PDF" }), suppr));
}

function rendre() {
  const vide = controles.length === 0;
  $("vide").hidden = !vide;
  for (const id of ["kpis", "liste", "csv"]) $(id).hidden = vide;
  const n = (s) => controles.filter((c) => c.statut === s).length;
  const juges = n("ok") + n("ko");
  $("kpis").replaceChildren(
    kpi("Contrôles", controles.length), kpi("Conformes", n("ok")), kpi("Non conformes", n("ko")),
    kpi("Taux de conformité", juges ? `${Math.round((100 * n("ok")) / juges)} %` : "—"));
  const vus = controles.filter((c) => !filtre || c.statut === filtre);
  $("lignes").replaceChildren(...(vus.length ? vus.map(ligne)
    : [el("tr", {}, el("td", { colSpan: 7, className: "aucun", textContent: "Aucun contrôle avec ce statut." }))]));
}

document.querySelectorAll("#filtres button").forEach((b) => b.addEventListener("click", () => {
  filtre = b.dataset.f;
  document.querySelectorAll("#filtres button").forEach((x) => x.setAttribute("aria-pressed", x === b));
  rendre();
}));

fetch("/api/historique").then((r) => {
  if (!r.ok) throw new Error();
  return r.json();
}).then((d) => { controles = d; rendre(); }).catch(() => { $("erreur").hidden = false; });

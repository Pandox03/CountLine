const $ = (id) => document.getElementById(id);
const etat = { conf: null, photo: null, fichier: null, vue: "annote", res: null, requete: 0, quantites: {} };

const aides = {
  annote: "Chaque pièce est entourée selon son type. Une forme rouge marquée « ? » regroupe souvent des pièces qui se touchent.",
  originale: "Photo d'origine, ramenée à 1000 pixels sur son plus grand côté.",
  fond: "Éclairage du plan de travail, estimé en effaçant les pièces avec un filtre médian large.",
  ecart: "Différence entre la photo et le fond estimé. Les pièces sombres et les pièces brillantes ressortent en clair.",
  seuil: "Seuillage de l'écart au fond. Le seuil automatique vaut la moitié du seuil d'Otsu.",
  morphologie: "Ouverture, fermeture et remplissage des trous donnent une seule forme pleine par pièce.",
};
const icones = { ok: "✓", ko: "✕", verifier: "!", libre: "#", vide: "–", erreur: "!" };
const nombre = (x) => x.toFixed(2).replace(".", ",");

function el(tag, props = {}, ...enfants) {
  const n = Object.assign(document.createElement(tag), props);
  n.append(...enfants);
  return n;
}
const pastille = (couleur) => {
  const p = el("i", { className: "pastille" });
  p.style.background = couleur;
  return p;
};

function formulaire() {
  const f = new FormData();
  if (etat.fichier) f.append("fichier", etat.fichier);
  else f.append("photo", etat.photo);
  f.append("kit", $("kit").value);
  for (const [t, q] of Object.entries(etat.quantites)) f.append(`q_${t}`, q);
  f.append("correction", $("correction").checked);
  f.append("morphologie", $("morphologie").checked);
  f.append("seuil", $("seuil").value);
  f.append("aire_min", $("aire").value);
  f.append("longueur", $("longueur").value);
  return f;
}

function majLabels() {
  const s = $("seuil").value;
  $("seuil-val").textContent = s !== "0" ? s : etat.res ? `auto (${etat.res.seuil})` : "auto";
  $("aire-val").textContent = `${($("aire").value / 100).toFixed(2).replace(".", ",")} %`;
  $("longueur-val").textContent = `${$("longueur").value} px`;
}

function bandeau(statut, titre, detail) {
  $("bandeau").className = `bandeau ${statut}`;
  $("icone").textContent = icones[statut] || "";
  $("titre").textContent = titre;
  $("detail").textContent = detail;
}

function afficherVue() {
  if (etat.res) $("vue").src = etat.res.images[etat.vue];
  $("aide").textContent = aides[etat.vue];
  document.querySelectorAll("#onglets button").forEach((b) => b.setAttribute("aria-selected", b.dataset.vue === etat.vue));
}

function construireCompo() {
  const corps = $("compo");
  corps.replaceChildren();
  for (const t of etat.conf.types) {
    const attendu = el("td");
    if ($("kit").value === "perso") {
      const champ = el("input", { type: "number", min: 0, max: 99, value: etat.quantites[t.id] });
      champ.setAttribute("aria-label", `Quantité attendue : ${t.nom}`);
      champ.addEventListener("input", () => {
        etat.quantites[t.id] = Math.max(0, Math.min(99, parseInt(champ.value, 10) || 0));
        controler();
      });
      attendu.append(champ);
    }
    const ligne = el("tr", {}, el("td", {}, pastille(t.couleur), t.nom), attendu, el("td"));
    ligne.dataset.type = t.id;
    corps.append(ligne);
  }
}

function remplirCompo(r) {
  for (const l of r.lignes) {
    const ligne = $("compo").querySelector(`[data-type="${l.type}"]`);
    if (!ligne) continue;
    if (!ligne.cells[1].querySelector("input")) ligne.cells[1].textContent = l.attendu ?? "—";
    const classe = l.ecart === null ? "" : l.ecart === 0 ? "bon" : "mauvais";
    const cellules = [el("span", { className: `trouve ${classe}`, textContent: l.trouve })];
    if (l.ecart) cellules.push(el("small", { className: "ecart", textContent: l.ecart > 0 ? `+${l.ecart}` : `−${-l.ecart}` }));
    ligne.cells[2].replaceChildren(...cellules);
  }
  $("compo").querySelector(".inconnu")?.remove();
  if (r.inconnus) {
    $("compo").append(el("tr", { className: "inconnu" },
      el("td", {}, pastille(etat.conf.couleur_inconnu), "Non reconnue"), el("td", { textContent: "—" }),
      el("td", {}, el("span", { className: "trouve mauvais", textContent: r.inconnus }))));
  }
}

function afficher(r) {
  etat.res = r;
  bandeau(r.statut, r.titre, r.detail);
  $("total").textContent = r.total;
  $("duree").textContent = `${r.duree} ms`;
  $("lot").placeholder = r.source;
  afficherVue();
  remplirCompo(r);
  majLabels();
  $("mesures").replaceChildren(...r.pieces.map((p) => el("tr", {},
    el("td", { textContent: p.id }), el("td", {}, pastille(p.couleur), p.nom),
    el("td", { textContent: `${p.longueur} px` }), el("td", { textContent: nombre(p.allongement) }),
    el("td", { textContent: nombre(p.circularite) }), el("td", { textContent: nombre(p.solidite) }))));
}

function echec(message) {
  etat.res = null;
  bandeau("erreur", "Analyse impossible", message);
  $("total").textContent = "—";
  $("duree").textContent = "—";
  $("vue").removeAttribute("src");
  $("mesures").replaceChildren();
  $("compo").querySelector(".inconnu")?.remove();
  for (const ligne of $("compo").rows) {
    ligne.cells[2].textContent = "—";
    if (!ligne.cells[1].querySelector("input")) ligne.cells[1].textContent = "—";
  }
  $("btn-sauver").disabled = true;
}

async function envoyer(url, corps) {
  const rep = await fetch(url, { method: "POST", body: corps });
  const json = await rep.json().catch(() => ({}));
  if (!rep.ok) throw new Error(json.erreur || "Le serveur n'a pas pu traiter la demande.");
  return json;
}

async function controler() {
  const n = ++etat.requete;
  $("btn-sauver").disabled = true;
  $("retour").replaceChildren();
  document.querySelector(".vue").classList.add("charge");
  try {
    const r = await envoyer("/api/controler", formulaire());
    if (n !== etat.requete) return;
    afficher(r);
    $("btn-sauver").disabled = r.statut === "vide";
  } catch (e) {
    if (n !== etat.requete) return;
    echec(e instanceof TypeError ? "Le serveur ne répond pas." : e.message);
  }
  document.querySelector(".vue").classList.remove("charge");
}

function choisirKit(id) {
  $("kit").value = id;
  construireCompo();
}

function marquer() {
  document.querySelectorAll("#photos .scene").forEach((b) => b.classList.toggle("on", b.dataset.id === etat.photo));
  $("import").hidden = !etat.fichier;
  $("import").textContent = etat.fichier ? `Photo importée : ${etat.fichier.name}` : "";
  $("lot").value = "";
}

function choisirPhoto(p) {
  etat.photo = p.id;
  etat.fichier = null;
  $("fichier").value = "";
  marquer();
  choisirKit(p.kit);
  controler();
}

function importer(fichier) {
  if (!fichier) return;
  etat.fichier = fichier;
  etat.photo = null;
  marquer();
  controler();
}

$("kit").addEventListener("change", (e) => {
  const precedent = etat.res?.lignes;
  if (e.target.value === "perso" && precedent?.some((l) => l.attendu !== null)) {
    for (const l of precedent) etat.quantites[l.type] = l.attendu;
  }
  construireCompo();
  controler();
});

$("sauver").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!etat.res) return;
  const f = formulaire();
  f.append("lot", $("lot").value);
  $("btn-sauver").disabled = true;
  try {
    const { id } = await envoyer("/api/historique", f);
    $("retour").replaceChildren(`Contrôle n° ${id} enregistré. `,
      el("a", { href: `/historique/${id}.pdf`, textContent: "Fiche PDF" }), " · ",
      el("a", { href: "/historique", textContent: "Historique" }));
  } catch (err) {
    $("retour").textContent = "Enregistrement impossible. Réessayez.";
    $("btn-sauver").disabled = false;
  }
});

for (const id of ["seuil", "aire", "longueur"]) {
  $(id).addEventListener("input", majLabels);
  $(id).addEventListener("change", controler);
}
for (const id of ["correction", "morphologie"]) $(id).addEventListener("change", controler);
$("reinit").addEventListener("click", () => {
  $("correction").checked = $("morphologie").checked = true;
  $("seuil").value = 0;
  $("aire").value = 7;
  $("longueur").value = 130;
  majLabels();
  controler();
});

document.querySelectorAll("#onglets button").forEach((b) => b.addEventListener("click", () => {
  etat.vue = b.dataset.vue;
  afficherVue();
}));
$("fichier").addEventListener("change", (e) => importer(e.target.files[0]));
for (const zone of [$("depot"), document.querySelector(".vue")]) {
  zone.addEventListener("dragover", (e) => { e.preventDefault(); zone.classList.add("drop"); });
  zone.addEventListener("dragleave", () => zone.classList.remove("drop"));
  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    zone.classList.remove("drop");
    importer(e.dataTransfer.files[0]);
  });
}

async function demarrer() {
  majLabels();
  try {
    etat.conf = await fetch("/api/kits").then((r) => r.json());
  } catch {
    echec("Le serveur ne répond pas.");
    return;
  }
  for (const t of etat.conf.types) etat.quantites[t.id] = 4;
  const options = [...etat.conf.kits, { id: "perso", nom: "Kit personnalisé" }, { id: "libre", nom: "Inventaire libre" }];
  $("kit").replaceChildren(...options.map((k) => el("option", { value: k.id, textContent: k.nom })));
  for (const p of etat.conf.photos) {
    const b = el("button", { type: "button", className: "scene" },
      el("img", { src: `/kits/vignette/${p.id}`, alt: "" }),
      el("div", {}, el("strong", { textContent: p.titre }), el("span", { textContent: p.kit_nom })));
    b.dataset.id = p.id;
    b.addEventListener("click", () => choisirPhoto(p));
    $("photos").append(b);
  }
  const demande = new URLSearchParams(location.search).get("lot");
  const photos = etat.conf.photos;
  choisirPhoto(photos.find((p) => p.id === demande) || photos.find((p) => p.id === "kit_07") || photos[0]);
}
demarrer();

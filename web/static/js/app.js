const etat = {
  sceneId: null,
  fichier: null,
  methode: "otsu",
  attendu: null,
  requete: 0,
};

const textes = {
  gris: "Le passage en gris prépare le seuillage : un seuil travaille sur une seule intensité.",
  seuil: "Le seuillage sépare l'objet du fond. Les objets doivent finir en blanc, sinon les contours décrivent le fond.",
  morphologie: "L'ouverture enlève le bruit. La fermeture rebouche les trous. Sans cette étape, on compte des taches.",
  resultat: "Chaque contour externe assez grand devient un objet. Le compte est le nombre de contours retenus.",
};

const $ = (id) => document.getElementById(id);

function reglages() {
  return {
    methode: etat.methode,
    seuil: $("seuil").value,
    morphologie: $("morphologie").checked,
    noyau: $("noyau").value,
    aire_min: $("aire").value,
    watershed: $("watershed").checked,
    polarite: $("polarite").value,
    canal: $("canal").value,
  };
}

function appliquerPreset(preset) {
  etat.methode = preset.methode || "otsu";
  document.querySelectorAll("#methode button").forEach((btn) => {
    btn.classList.toggle("on", btn.dataset.value === etat.methode);
  });
  $("morphologie").checked = preset.morphologie !== false;
  $("noyau").value = preset.noyau || 5;
  $("aire").value = preset.aire_min || 250;
  $("polarite").value = preset.polarite || "auto";
  $("watershed").checked = false;
  $("canal").value = "luminance";
  majLabels();
  $("bloc-seuil").style.display = etat.methode === "manuel" ? "block" : "none";
}

function majLabels() {
  $("seuil-val").textContent = $("seuil").value;
  $("noyau-val").textContent = $("noyau").value;
  $("aire-val").textContent = $("aire").value;
}

async function chargerScenes() {
  const scenes = await fetch("/api/scenes").then((r) => r.json());
  const box = $("scenes");
  box.innerHTML = "";
  scenes.forEach((scene, index) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "scene";
    btn.dataset.id = scene.id;
    btn.innerHTML = `<img src="/vignette/${scene.id}" alt=""><div><strong>${scene.titre}</strong><span>${scene.sous}</span></div>`;
    btn.addEventListener("click", () => choisirScene(scene));
    box.appendChild(btn);
    if (index === 1) choisirScene(scene);
  });
}

function choisirScene(scene) {
  etat.sceneId = scene.id;
  etat.fichier = null;
  etat.attendu = scene.attendu;
  $("fichier").value = "";
  document.querySelectorAll(".scene").forEach((el) => el.classList.toggle("on", el.dataset.id === scene.id));
  appliquerPreset(scene.preset || {});
  analyser();
}

function prendreFichier(file) {
  if (!file || !file.type.startsWith("image/")) return;
  etat.fichier = file;
  etat.sceneId = null;
  etat.attendu = null;
  document.querySelectorAll(".scene").forEach((el) => el.classList.remove("on"));
  analyser();
}

async function analyser() {
  const data = new FormData();
  if (etat.fichier) data.append("fichier", etat.fichier);
  else if (etat.sceneId) data.append("scene_id", etat.sceneId);
  else return;

  const r = reglages();
  Object.entries(r).forEach(([k, v]) => data.append(k, v));
  if (etat.sceneId === "07_eclairage_inegal" && r.methode === "adaptatif") {
    data.set("bloc_adaptatif", "51");
    data.set("c_adaptatif", "8");
  }

  const numero = ++etat.requete;
  $("compte").textContent = "…";
  $("verdict").textContent = "Analyse en cours.";
  $("verdict").className = "verdict";

  const reponse = await fetch("/api/analyser", { method: "POST", body: data });
  const json = await reponse.json();
  if (numero !== etat.requete) return;
  if (!reponse.ok) {
    $("compte").textContent = "—";
    $("verdict").textContent = json.erreur || "Analyse impossible.";
    return;
  }

  $("compte").textContent = json.compte;
  $("attendu").textContent = etat.attendu ?? "—";
  $("seuil-utilise").textContent = json.seuil == null ? "local" : Math.round(json.seuil);
  $("polarite-utilisee").textContent = json.polarite === "objets_sombres" ? "sombres" : "clairs";
  $("img-originale").src = json.images.originale;
  $("img-resultat").src = json.images.resultat;
  $("img-gris").src = json.images.gris;
  $("img-seuil").src = json.images.seuil;
  $("img-morpho").src = json.images.morphologie;
  $("img-step-resultat").src = json.images.resultat;

  const verdict = $("verdict");
  if (etat.attendu == null && etat.fichier) {
    verdict.textContent = "Image importée. Aucune référence de lot.";
    verdict.className = "verdict";
  } else if (etat.attendu == null) {
    verdict.textContent = "Lot sans référence. Le compte dépend du contraste.";
    verdict.className = "verdict";
  } else if (json.compte === etat.attendu) {
    verdict.textContent = "Conforme. Le compte correspond à la référence du lot.";
    verdict.className = "verdict ok";
  } else {
    const ecart = json.compte - etat.attendu;
    verdict.textContent = `Écart de ${ecart > 0 ? "+" : ""}${ecart} par rapport à la référence.`;
    verdict.className = "verdict ko";
  }

  const liste = $("liste-objets");
  liste.innerHTML = json.objets.length
    ? json.objets.map((o) => `<li><span>Objet ${o.id}</span><span>aire ${o.aire}</span></li>`).join("")
    : "<li>Aucun objet retenu.</li>";
}

document.querySelectorAll("#methode button").forEach((btn) => {
  btn.addEventListener("click", () => {
    etat.methode = btn.dataset.value;
    document.querySelectorAll("#methode button").forEach((b) => b.classList.toggle("on", b === btn));
    $("bloc-seuil").style.display = etat.methode === "manuel" ? "block" : "none";
    analyser();
  });
});

["seuil", "noyau", "aire"].forEach((id) => {
  $(id).addEventListener("input", majLabels);
  $(id).addEventListener("change", analyser);
});
["morphologie", "watershed", "polarite", "canal"].forEach((id) => {
  $(id).addEventListener("change", analyser);
});

$("fichier").addEventListener("change", (event) => {
  prendreFichier(event.target.files[0]);
});

const depot = $("depot");
depot.addEventListener("dragover", (event) => {
  event.preventDefault();
  depot.classList.add("drop");
});
depot.addEventListener("dragleave", () => depot.classList.remove("drop"));
depot.addEventListener("drop", (event) => {
  event.preventDefault();
  depot.classList.remove("drop");
  prendreFichier(event.dataTransfer.files[0]);
});

document.querySelectorAll(".step").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".step").forEach((b) => b.classList.toggle("active", b === btn));
    $("explication").textContent = textes[btn.dataset.step];
  });
});

$("bloc-seuil").style.display = "none";
chargerScenes();

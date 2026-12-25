"use strict";
{
const MOIS = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"];
const MC = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
const JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"];
const NIVEAUX = [["Faible", "var(--o1)"], ["Moyen", "var(--o2)"], ["Élevé", "var(--o3)"], ["Critique", "var(--o4)"]];
const S1 = "var(--s1)", S2 = "var(--s2)", S3 = "var(--s3)", S4 = "var(--s4)";
/* Adresse du dépôt : renseignée à la publication, ou déduite de l'adresse GitHub Pages. */
const DEPOT = location.hostname.endsWith(".github.io") ? `https://github.com/${location.hostname.split(".")[0]}/${location.pathname.split("/")[1]}` : "";

const VUES = { synthese: ["Vue d'ensemble", synthese], palmares: ["Palmarès 2026", palmares], urgences: ["Urgences", urgences], services: ["Départements", services],
  medecins: ["Médecins", medecins], medicaments: ["Médicaments", medicaments], finances: ["Finances", finances], projet: ["Le projet", projet] };
const $ = s => document.querySelector(s), vue = $("#vue");
let D, P = 16, S = -1, poids = { ca: 40, vol: 40, sat: 20 }, tri = { c: 2, sens: -1 }, cherche = "", choisi = null;

/* ---------- Accès aux agrégats ---------- */
const moisDe = p => p < 12 ? [p] : p < 16 ? [0, 1, 2].map(k => (p - 12) * 3 + k) : MOIS.map((_, i) => i);
const nomP = p => p < 12 ? MOIS[p] + " 2026" : p < 16 ? ["1er", "2e", "3e", "4e"][p - 12] + " trimestre 2026" : "Année 2026";
const dansS = s => S < 0 || s === S;
const nomS = () => S < 0 ? "tout l'hôpital" : D.services[S][0];
function somme(rows, k, s = S, p = P) { const m = new Set(moisDe(p)); return rows.reduce((a, r) => (s < 0 || r[0] === s) && m.has(r[1]) ? a + r[k] : a, 0); }
function bilan(s = S, p = P) {
  const m = new Set(moisDe(p)), t = [0, 0, 0, 0, 0, 0, 0];
  for (const r of D.activite) if ((s < 0 || r[0] === s) && m.has(r[1])) for (let k = 0; k < 7; k++) t[k] += r[k + 2];
  const [n, u, cc, cm, min, st, sn] = t, pat = D.patients.find(r => r[0] === s && r[1] === p)?.[2] || 0;
  return { n, u, cc, cm, ca: cc + cm, pat, duree: min / n || 0, taux: 100 * u / n || 0, cout: (cc + cm) / n || 0, sat: st / sn || 0 };
}
function groupes(rows, p = P) { const m = new Set(moisDe(p)), g = new Map(); for (const [s, mo, k, n] of rows) if (dansS(s) && m.has(mo)) g.set(k, (g.get(k) || 0) + n); return [...g].sort((a, b) => b[1] - a[1]); }
function bilanMedecins(p = P, s = S) {
  const m = new Set(moisDe(p)), r = D.medecins.map(([nom, sv], i) => ({ i, nom, s: sv, n: 0, ca: 0, min: 0, st: 0, sn: 0 }));
  for (const [i, mo, n, ca, min, st, sn] of D.medecins_mois) if (m.has(mo)) { const x = r[i]; x.n += n; x.ca += ca; x.min += min; x.st += st; x.sn += sn; }
  return r.filter(x => x.n && (s < 0 || x.s === s)).map(x => ({ ...x, sat: x.sn ? x.st / x.sn : 0, duree: x.min / x.n }));
}
/* Score sur 100 : chaque critère est rapporté au meilleur candidat, puis pondéré. */
function classer(l) {
  const mc = Math.max(...l.map(x => x.ca)), mn = Math.max(...l.map(x => x.n)), t = poids.ca + poids.vol + poids.sat || 1;
  return l.map(x => { const v = [poids.ca * x.ca / mc, poids.vol * x.n / mn, poids.sat * x.sat / 5].map(k => 100 * k / t); return { ...x, v, score: v[0] + v[1] + v[2] }; }).sort((a, b) => b.score - a.score);
}
const servicesBilan = p => D.services.map((s, i) => ({ i, nom: s[0], pole: s[1], lits: s[2], ...bilan(i, p) }));

/* ---------- Mise en page ---------- */
function page(titre, intro, tuiles, blocs) {
  vue.innerHTML = `<div class="tete"><h2>${esc(titre)}</h2><p>${esc(intro)}</p></div>` + (tuiles ? `<div class="tuiles">${tuiles.map(([l, v, d, c]) => `<div class="tuile"><span>${esc(l)}</span><b>${esc(v)}</b>${d ? `<small class="${c || ""}">${esc(d)}</small>` : ""}</div>`).join("")}</div>` : "") + `<div id="extra"></div><div class="grille"></div>`;
  const g = vue.querySelector(".grille");
  for (const [cl, t, st, dessin, table] of blocs) {
    const e = document.createElement("section"); e.className = "g c" + cl;
    e.innerHTML = `<header><div><h3>${esc(t)}</h3>${st ? `<p>${esc(st)}</p>` : ""}</div>${table ? `<button class="voir" type="button" aria-pressed="false">Voir les chiffres</button>` : ""}</header><div class="corps"></div>`;
    g.append(e); const c = e.querySelector(".corps"); dessin(c);
    e.querySelector(".voir")?.addEventListener("click", ev => {
      const b = ev.currentTarget, on = b.getAttribute("aria-pressed") !== "true"; b.setAttribute("aria-pressed", on); b.textContent = on ? "Voir le graphique" : "Voir les chiffres";
      if (on) { c._dessin = null; c.innerHTML = tableau(...table()); } else dessin(c);
    });
  }
}
/* Évolution par rapport à la période précédente (mois ou trimestre). */
function evol(cle, sens = 1) {
  if (P === 16 || P === 0 || P === 12) return [];
  const a = bilan(S, P - 1)[cle], b = bilan()[cle]; if (!a) return [];
  const e = 100 * (b - a) / a; return [`${e >= 0 ? "+" : "−"}${nf1.format(Math.abs(e))} % vs ${P < 12 ? MOIS[P - 1].toLowerCase() : "trimestre préc."}`, sens === 0 || Math.abs(e) < .05 ? "" : e * sens > 0 ? "plus" : "moins"];
}
const parMois = (v, nom) => { const a = new Set(moisDe(P)); return MC.map((x, i) => ({ x, nom: MOIS[i], v: v(i), actif: a.has(i) })); };
const barreGroupes = (rows, n = 12) => c => { const g = groupes(rows).slice(0, n); g.length ? barres(c, g.map(([k, v]) => ({ n: k, v: [v] })), [["", S1]], { f: ent }) : vide(c); };
const tableGroupes = (rows, t) => () => { const g = groupes(rows), s = g.reduce((a, r) => a + r[1], 0); return [[t, "Nombre", "Part"], g.map(([k, v]) => [k, ent(v), pct(100 * v / s)])]; };
const vide = c => c.innerHTML = "<p>Aucune donnée pour cette sélection.</p>";
const ou = () => `${nomP(P)}, ${nomS()}`;

/* ---------- Vues ---------- */
function synthese() {
  const b = bilan(), mois = moisDe(P), m = new Set(mois);
  const jours = Array(365).fill(0); for (const [s, j, n] of D.jours) if (dansS(s)) jours[j] += n;
  const dates = jours.map((_, i) => new Date(2026, 0, i + 1)), moy = jours.map((_, i) => { const w = jours.slice(Math.max(0, i - 3), i + 4); return w.reduce((a, x) => a + x, 0) / w.length; });
  const idx = dates.map((_, i) => i).filter(i => m.has(dates[i].getMonth())), fd = d => d.toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" });
  const ages = ["0-4", "5-14", "15-29", "30-44", "45-59", "60-74", "75+"], ga = new Map(groupes(D.ages)), sx = new Map(groupes(D.sexes)), f = 100 * (sx.get("F") || 0) / b.n;
  const sv = servicesBilan(P).sort((x, y) => y.n - x.n);
  page("L'activité en un coup d'œil", ou(), [
    ["Consultations", ent(b.n), ...evol("n", 0)], ["Patients différents", ent(b.pat), ...evol("pat", 0)], ["Chiffre d'affaires", fcfa(b.ca), ...evol("ca")],
    ["Taux d'urgence", pct(b.taux), ...evol("taux", 0)], ["Durée moyenne", ent(b.duree) + " min", ...evol("duree", 0)], ["Coût moyen", ent(b.cout) + " FCFA", ...evol("cout", 0)], ["Satisfaction", nf2.format(b.sat) + " / 5", ...evol("sat")]], [
    [12, "Consultations jour par jour", "Les creux réguliers sont les week-ends", c => lignes(c, idx.map(i => P === 16 ? MC[dates[i].getMonth()] : dates[i].getDate()), [{ nom: "Moyenne sur 7 jours", couleur: S1, v: idx.map(i => moy[i]) }],
      { fond: idx.map(i => jours[i]), noms: idx.map(i => fd(dates[i])), f: v => v < 100 && v % 1 ? nf1.format(v) : ent(v), etiquettes: (k, l) => { const d = dates[idx[k]]; return P === 16 ? d.getDate() === 15 && (l > 600 || d.getMonth() % 2 === 0) : P < 12 ? k % (l > 600 ? 2 : 5) === 0 : d.getDate() % 10 === 1 && d.getDate() < 30; } }),
      () => [["Mois", "Consultations", "Moyenne par jour"], mois.map(i => { const n = bilan(S, i).n; return [MOIS[i], ent(n), nf1.format(n / new Date(2026, i + 1, 0).getDate())]; })]],
    [6, "Consultations par mois", P === 16 ? "Le mois record porte sa valeur" : "La période choisie est en couleur", c => colonnes(c, parMois(i => [bilan(S, i).n]), [["Consultations", S1]], { f: ent }), () => [["Mois", "Consultations", "Patients"], MOIS.map((x, i) => [x, ent(bilan(S, i).n), ent(bilan(S, i).pat)])]],
    [6, "Départements les plus sollicités", "Consultations, dix premiers", c => barres(c, sv.slice(0, 10).map(x => ({ n: x.nom, v: [x.n], actif: S < 0 || x.i === S })), [["", S1]], { f: ent }), () => [["Département", "Consultations", "Patients"], sv.map(x => [x.nom, ent(x.n), ent(x.pat)])]],
    [6, "Motifs de consultation", "Diagnostics les plus fréquents", barreGroupes(D.diagnostics, 10), tableGroupes(D.diagnostics, "Diagnostic")],
    [6, "Âge des patients", `Consultations par tranche d'âge. Femmes : ${pct(f)}, hommes : ${pct(100 - f)}`, c => colonnes(c, ages.map(a => ({ x: a, nom: a + " ans", v: [ga.get(a) || 0] })), [["", S1]], { f: ent }), tableGroupes(D.ages, "Tranche d'âge")],
    [12, "D'où viennent les patients", "Consultations par ville de résidence", barreGroupes(D.villes, 10), tableGroupes(D.villes, "Ville")],
  ]);
}

const ICONES = { cal: '<path d="M6 10h32v28H6zM6 18h32M14 5v9M30 5v9M14 26h5M25 26h5M14 32h5"/>', piece: '<ellipse cx="22" cy="12" rx="14" ry="6"/><path d="M8 12v20c0 3 6 6 14 6s14-3 14-6V12M8 22c0 3 6 6 14 6s14-3 14-6"/>', bat: '<path d="M8 38V10h28v28M4 38h36M22 15v10M17 20h10M18 38v-8h8v8"/>', med: '<path d="M12 6v10a8 8 0 0 0 16 0V6M9 6h6M25 6h6M20 24v6a8 8 0 0 0 16 0v-4"/><circle cx="36" cy="22" r="4"/>' };
const icone = k => `<svg viewBox="0 0 44 44" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONES[k]}</svg>`;
function palmares() {
  const mois = moisDe(P), bm = mois.map(i => ({ i, ...bilan(S, i) })), aff = [...bm].sort((a, b) => b.n - a.n)[0], riche = [...bm].sort((a, b) => b.ca - a.ca)[0];
  const sv = classer(servicesBilan(P)), md = classer(bilanMedecins()), an = P === 16 ? "de l'année" : P > 11 ? "du trimestre" : "du mois";
  const crit = [["Chiffre d'affaires", S1], ["Consultations", S2], ["Satisfaction", S3]], f = nf1.format;
  page("Les meilleurs " + an, `${ou()}. Le classement des départements porte toujours sur tout l'hôpital.`, null, [
    [6, "Département " + an, "Score sur 100, dix premiers", c => barres(c, sv.slice(0, 10).map(x => ({ n: x.nom, v: x.v, actif: S < 0 || x.i === S ? undefined : false })), crit, { f }), () => [["Département", "Score", "Chiffre d'affaires", "Consultations", "Satisfaction"], sv.map(x => [x.nom, f(x.score), fcfa(x.ca), ent(x.n), nf2.format(x.sat)])]],
    [6, "Médecin " + an, "Score sur 100, dix premiers", c => barres(c, md.slice(0, 10).map(x => ({ n: x.nom, v: x.v, b: `${f(x.score)} points|${x.nom}, ${D.services[x.s][0]}|Chiffre d'affaires : ${fcfa(x.ca)}|Consultations : ${ent(x.n)}|Satisfaction : ${nf2.format(x.sat)} / 5` })), crit, { f }), () => [["Médecin", "Score", "Chiffre d'affaires", "Consultations", "Satisfaction"], md.slice(0, 30).map(x => [`${x.nom} (${D.services[x.s][0]})`, f(x.score), fcfa(x.ca), ent(x.n), nf2.format(x.sat)])]],
    [12, "Le médecin de chaque mois", "Meilleur score mensuel, mêmes critères", c => c.innerHTML = `<div class="medmois">${MOIS.map((m, i) => { const x = classer(bilanMedecins(i))[0]; return `<div><span>${m}</span>${x ? `<b>${esc(x.nom)}</b>${esc(D.services[x.s][0])}<br><span>${ent(x.n)} consultations</span>` : ""}</div>`; }).join("")}</div>`],
    [12, "Le département qui se dépasse chaque mois", "Plus forte hausse d'activité par rapport à sa propre moyenne mensuelle", c => c.innerHTML = `<div class="medmois">${MOIS.map((m, i) => { const x = servicesBilan(i).map(y => ({ ...y, h: 100 * (12 * y.n / bilan(y.i, 16).n - 1) })).sort((a, b) => b.h - a.h)[0]; return `<div><span>${m}</span><b>${esc(x.nom)}</b><span>+${ent(x.h)} % d'activité<br>${ent(x.n)} consultations</span></div>`; }).join("")}</div>`],
  ]);
  const G = (k, t, n, d, s) => `<div class="gagnant">${icone(k)}<span>${esc(t)}</span><b>${esc(n)}</b><span>${esc(d)}</span><small>${esc(s)}</small></div>`;
  $("#extra").innerHTML = `<div class="gagnants">${G("cal", "Mois le plus affluent", MOIS[aff.i], ent(aff.n) + " consultations", ent(aff.pat) + " patients différents")}${G("piece", "Mois le plus rentable", MOIS[riche.i], fcfa(riche.ca), "Coût moyen : " + ent(riche.cout) + " FCFA")}${G("bat", "Département " + an, sv[0].nom, ent(sv[0].n) + " consultations", fcfa(sv[0].ca) + " de chiffre d'affaires")}${G("med", "Médecin " + an, md[0].nom, `${D.services[md[0].s][0]}, ${ent(md[0].n)} consultations`, `${fcfa(md[0].ca)}, satisfaction ${nf2.format(md[0].sat)} / 5`)}</div>
  <div class="poids"><p>Choisissez ce qui compte le plus : le classement se recalcule aussitôt.</p>${[["ca", "Chiffre d'affaires"], ["vol", "Nombre de consultations"], ["sat", "Satisfaction des patients"]].map(([k, l]) => `<label for="p-${k}">${l} : <output id="o-${k}">${poids[k]}</output> %<input type="range" id="p-${k}" min="0" max="100" step="5" value="${poids[k]}"></label>`).join("")}</div>`;
  for (const k of ["ca", "vol", "sat"]) {
    const e = $("#p-" + k);
    e.oninput = () => { /* Les deux autres critères se partagent le reste, pour un total de 100 %. */
      const v = +e.value, [a, b] = ["ca", "vol", "sat"].filter(x => x !== k), t = poids[a] + poids[b], pa = t ? Math.round((100 - v) * poids[a] / t / 5) * 5 : Math.round((100 - v) / 10) * 5;
      poids = { ...poids, [k]: v, [a]: Math.min(pa, 100 - v), [b]: 100 - v - Math.min(pa, 100 - v) }; for (const x of [a, b]) $("#p-" + x).value = poids[x]; for (const x of [k, a, b]) $("#o-" + x).textContent = poids[x];
    };
    e.onchange = () => { const y = scrollY; palmares(); $("#p-" + k).focus({ preventScroll: true }); scrollTo(0, y); };
  }
}

function urgences() {
  const m = new Set(moisDe(P)), niv = (n, i) => D.urgences.reduce((a, r) => dansS(r[0]) && r[1] === i && r[2] === n ? a + r[3] : a, 0);
  const t = Object.fromEntries(NIVEAUX.map(([n]) => [n, [0, 0]])); for (const [s, mo, n, k, a] of D.urgences) if (dansS(s) && m.has(mo)) { t[n][0] += k; t[n][1] += a; }
  const tot = NIVEAUX.reduce((a, [n]) => a + t[n][0], 0), att = NIVEAUX.reduce((a, [n]) => a + t[n][1], 0);
  if (!tot) return page("Les urgences", `Aucune admission aux urgences n'est orientée vers ce département (${ou()}). Choisissez « Tout l'hôpital » pour voir le flux complet.`, null, []);
  const h = JOURS.map(() => Array(24).fill(0)); for (const [s, mo, j, he, n] of D.urgences_heures) if (dansS(s) && m.has(mo)) h[j][he] += n;
  const ph = h[0].map((_, i) => h.reduce((a, r) => a + r[i], 0)), pic = ph.indexOf(Math.max(...ph));
  const serie = MOIS.map((_, i) => NIVEAUX.map(([n]) => niv(n, i)));
  const orient = new Map(); for (const [s, mo, , k] of D.urgences) if (m.has(mo)) orient.set(s, (orient.get(s) || 0) + k);
  const o = [...orient].sort((a, b) => b[1] - a[1]);
  page(`Le pic des urgences arrive vers ${pic} h`, ou(), [["Admissions", ent(tot)], ["Cas critiques", ent(t.Critique[0]), pct(100 * t.Critique[0] / tot) + " des admissions"], ["Attente moyenne", ent(att / tot) + " min"], ["Attente, cas critiques", nf1.format(t.Critique[1] / (t.Critique[0] || 1)) + " min"], ["Admissions par jour", nf1.format(tot / [...m].reduce((a, i) => a + new Date(2026, i + 1, 0).getDate(), 0))]], [
    [12, "Quand arrivent les urgences", "Admissions par heure et par jour de la semaine", c => chaleur(c, JOURS, h[0].map((_, i) => i + " h").map((x, i) => i % 3 ? "" : x), h, { unite: "admissions", detail: (i, j) => `${JOURS[i]}, de ${j} h à ${j + 1} h` }), () => [["Heure", ...JOURS], ph.map((_, i) => [i + " h", ...h.map(r => ent(r[i]))])]],
    [7, "Gravité mois par mois", "Admissions par niveau d'urgence", c => colonnes(c, parMois(i => serie[i]), NIVEAUX, { f: ent }), () => [["Mois", ...NIVEAUX.map(n => n[0])], MOIS.map((x, i) => [x, ...serie[i].map(ent)])]],
    [5, "Temps d'attente selon la gravité", "Minutes en moyenne avant la prise en charge", c => barres(c, NIVEAUX.map(([n, cl]) => ({ n, v: [t[n][0] ? t[n][1] / t[n][0] : 0], c: cl })), [["", S1]], { f: v => ent(v) + " min" }), () => [["Niveau", "Admissions", "Attente (min)"], NIVEAUX.map(([n]) => [n, ent(t[n][0]), nf1.format(t[n][1] / (t[n][0] || 1))])]],
    [4, "Symptômes à l'arrivée", "", barreGroupes(D.symptomes), tableGroupes(D.symptomes, "Symptôme")],
    [4, "Issue de la prise en charge", "", barreGroupes(D.statuts), tableGroupes(D.statuts, "Statut")],
    [4, "Département d'accueil", "", c => barres(c, o.map(([s, v]) => ({ n: D.services[s][0], v: [v], actif: S < 0 || s === S })), [["", S1]], { f: ent }), () => [["Département", "Admissions"], o.map(([s, v]) => [D.services[s][0], ent(v)])]],
  ]);
}

function services() {
  const sv = servicesBilan(P), nb = moisDe(P).reduce((a, i) => a + new Date(2026, i + 1, 0).getDate(), 0), poles = new Map();
  for (const x of sv) poles.set(x.pole, (poles.get(x.pole) || 0) + x.ca);
  const mat = [...sv].sort((a, b) => b.n - a.n), v = mat.map(x => MOIS.map((_, i) => bilan(x.i, i).n)), top = [...sv].sort((a, b) => b.ca - a.ca)[0];
  const cols = [["Département", x => x.nom, x => x.nom], ["Consult.", x => x.n, x => ent(x.n)], ["Patients", x => x.pat, x => ent(x.pat), 1], ["CA (FCFA)", x => x.ca, x => court(x.ca)], ["Coût moyen", x => x.cout, x => ent(x.cout), 1], ["Durée", x => x.duree, x => ent(x.duree) + " min", 1], ["Urgences", x => x.taux, x => pct(x.taux)], ["Satisf.", x => x.sat, x => nf2.format(x.sat), 1], ["Consult. / jour", x => x.n / nb, x => nf1.format(x.n / nb), 1]];
  page(`${top.nom} génère le plus de chiffre d'affaires`, `${nomP(P)}, comparaison des ${sv.length} départements`, null, [
    [12, "Tous les départements", "Cliquez sur une colonne pour trier, sur une ligne pour filtrer le tableau de bord", c => triable(c, cols, sv, 3, x => { S = S === x.i ? -1 : x.i; $("#service").value = S; rendre(); }, x => x.i === S)],
    [12, "La saison de chaque département", "Chaque ligne va du mois le plus calme au mois le plus chargé du département", c => chaleur(c, mat.map(x => x.nom), MC, v, { parLigne: true, unite: "consultations" }), () => [["Département", ...MC], mat.map((x, i) => [x.nom, ...v[i].map(ent)])]],
    [6, "Chiffre d'affaires par pôle", "", c => barres(c, [...poles].sort((a, b) => b[1] - a[1]).map(([n, x]) => ({ n, v: [x] })), [["", S1]], { f: court }), () => [["Pôle", "Chiffre d'affaires"], [...poles].map(([n, x]) => [n, fcfa(x)])]],
    [6, "Satisfaction des patients", "Note moyenne sur 5, dix premiers", c => barres(c, [...sv].sort((a, b) => b.sat - a.sat).slice(0, 10).map(x => ({ n: x.nom, v: [x.sat], actif: S < 0 || x.i === S })), [["", S1]], { f: nf2.format }), () => [["Département", "Satisfaction"], sv.map(x => [x.nom, nf2.format(x.sat)])]],
  ]);
}
/* Tableau triable. cols = [titre, valeur, affichage, facultatif sur téléphone] */
function triable(c, cols, rows, col, clic, actif = () => false) {
  let t = { c: col, s: -1 };
  const f = () => {
    const r = [...rows].sort((a, b) => { const x = cols[t.c][1](a), y = cols[t.c][1](b); return t.s * (typeof x === "string" ? x.localeCompare(y, "fr") : x - y); });
    c.innerHTML = `<div class="scroll ${rows.length > 30 ? "long" : ""}"><table><thead><tr>${cols.map((k, i) => `<th class="${i ? "num" : ""} ${k[3] ? "facult" : ""}" ${t.c === i ? `aria-sort="${t.s < 0 ? "descending" : "ascending"}"` : ""}><button type="button" data-c="${i}">${esc(k[0])}${t.c === i ? (t.s < 0 ? " ↓" : " ↑") : ""}</button></th>`).join("")}</tr></thead><tbody>${r.map((x, j) => `<tr class="clic ${actif(x) ? "actif" : ""}" data-r="${j}" tabindex="0">${cols.map((k, i) => `<td class="${i ? "num" : ""} ${k[3] ? "facult" : ""}">${esc(k[2](x))}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
    c.querySelectorAll("th button").forEach(b => b.onclick = () => { const i = +b.dataset.c; t = { c: i, s: t.c === i ? -t.s : i ? -1 : 1 }; f(); });
    c.querySelectorAll("tr.clic").forEach(l => { l.onclick = () => clic(r[+l.dataset.r]); l.onkeydown = e => { if (e.key === "Enter") l.click(); }; });
  }; f();
}

function medecins() {
  const l = classer(bilanMedecins()).map((x, i) => ({ ...x, rang: i + 1 })), moyen = l.reduce((a, x) => a + x.n, 0) / l.length;
  if (!l.some(x => x.i === choisi)) choisi = l[0].i;
  const cols = [["Médecin", x => x.nom, x => x.nom], ["Département", x => D.services[x.s][0], x => D.services[x.s][0], 1], ["Consult.", x => x.n, x => ent(x.n)], ["CA (FCFA)", x => x.ca, x => court(x.ca)], ["Durée", x => x.duree, x => ent(x.duree) + " min", 1], ["Satisf.", x => x.sat, x => nf2.format(x.sat)], ["Score", x => x.score, x => nf1.format(x.score)]];
  const best = [...l].sort((a, b) => b.sat - a.sat).filter(x => x.sn >= (P === 16 ? 50 : 15))[0];
  const fiche = c => {
    const x = l.find(k => k.i === choisi), v = Array(12).fill(0); for (const r of D.medecins_mois) if (r[0] === choisi) v[r[1]] = r[2];
    c.innerHTML = `<h3>${esc(x.nom)}</h3><p>${esc(D.services[x.s][0])}, ${x.rang === 1 ? "1er" : x.rang + "e"} sur ${l.length}</p><div class="tuiles" style="margin:14px 0 18px;grid-template-columns:1fr 1fr">${[["Consultations", ent(x.n)], ["Chiffre d'affaires", fcfa(x.ca)], ["Satisfaction", nf2.format(x.sat) + " / 5"], ["Durée moyenne", ent(x.duree) + " min"]].map(([a, b]) => `<div class="tuile"><span>${a}</span><b style="font-size:21px">${esc(b)}</b></div>`).join("")}</div><div class="mini"></div>`;
    colonnes(c.querySelector(".mini"), parMois(i => [v[i]]), [["", S1]], { h: 200, f: ent });
  };
  page(`${l.length} médecins, ${ent(moyen)} consultations chacun en moyenne`, ou(), [["Le plus sollicité", [...l].sort((a, b) => b.n - a.n)[0].nom], ["Plus gros chiffre d'affaires", [...l].sort((a, b) => b.ca - a.ca)[0].nom], ["Mieux noté par les patients", best ? best.nom : "—"], ["Meilleur score global", l[0].nom]], [
    [8, "Classement des médecins", "Cliquez sur un nom pour voir sa fiche. Le score suit les critères du palmarès.", c => {
      c.innerHTML = `<input type="search" id="cherche" placeholder="Chercher un médecin" aria-label="Chercher un médecin" style="width:100%;margin-bottom:10px"><div></div>`;
      const i = c.querySelector("input"), z = c.lastChild, f = () => { const q = cherche.toLowerCase(), r = l.filter(x => x.nom.toLowerCase().includes(q)); r.length ? triable(z, cols, r, 6, x => { choisi = x.i; z.querySelectorAll("tr.actif").forEach(e => e.classList.remove("actif")); z.querySelectorAll("tr.clic").forEach(e => e.cells[0].textContent === x.nom && e.classList.add("actif")); fiche(document.querySelector("#fiche")); if (innerWidth < 900) $("#fiche").scrollIntoView({ block: "center" }); }, x => x.i === choisi) : z.innerHTML = "<p>Aucun médecin ne porte ce nom.</p>"; };
      i.value = cherche; i.oninput = () => { cherche = i.value; f(); }; f();
    }],
    [4, "Fiche du médecin", "", c => { c.id = "fiche"; fiche(c); }],
  ]);
}

function medicaments() {
  const m = new Set(moisDe(P)), n = Array(D.medicaments.length).fill(0), cm = {};
  for (const [s, mo, k, q] of D.prescriptions) if (dansS(s)) { const c = D.medicaments[k][1]; (cm[c] ??= Array(12).fill(0))[mo] += q; if (m.has(mo)) n[k] += q; }
  const l = n.map((q, k) => ({ nom: D.medicaments[k][0], cat: D.medicaments[k][1], prix: D.medicaments[k][2], n: q, ca: q * D.medicaments[k][2] })).filter(x => x.n).sort((a, b) => b.n - a.n), tot = l.reduce((a, x) => a + x.n, 0), ca = l.reduce((a, x) => a + x.ca, 0);
  const cat = new Map(); for (const x of l) cat.set(x.cat, (cat.get(x.cat) || 0) + x.ca); const lc = [...cat].sort((a, b) => b[1] - a[1]);
  const riche = [...l].sort((a, b) => b.ca - a.ca), s3 = [["Antipaludique", S1], ["Respiratoire", S2], ["Antidiabétique", S3]].filter(([k]) => cm[k]);
  page(`${l[0].nom} est le médicament le plus prescrit`, ou(), [["Prescriptions", ent(tot)], ["Ventes de médicaments", fcfa(ca)], ["Prix moyen prescrit", ent(ca / tot) + " FCFA"], ["Références prescrites", ent(l.length)]], [
    [6, "Les plus prescrits", "Nombre de prescriptions, douze premiers", c => barres(c, l.slice(0, 12).map(x => ({ n: x.nom, v: [x.n], b: `${ent(x.n)} prescriptions|${x.nom} (${x.cat})|${ent(x.prix)} FCFA l'unité` })), [["", S1]], { f: ent }), () => [["Médicament", "Prescriptions", "Prix (FCFA)", "Ventes"], l.map(x => [x.nom, ent(x.n), ent(x.prix), fcfa(x.ca)])]],
    [6, "Ceux qui rapportent le plus", "Ventes en FCFA, douze premiers", c => barres(c, riche.slice(0, 12).map(x => ({ n: x.nom, v: [x.ca] })), [["", S1]], { f: court }), () => [["Médicament", "Ventes"], riche.map(x => [x.nom, fcfa(x.ca)])]],
    ...(s3.length ? [[7, "Les médicaments suivent les saisons", "Prescriptions par mois : pluies pour le paludisme, harmattan pour les voies respiratoires", c => lignes(c, MC, s3.map(([nom, couleur]) => ({ nom, couleur, v: cm[nom] })), { f: ent, noms: MOIS, etiquettes: (i, l) => l > 480 || i % 2 === 0 }), () => [["Mois", ...s3.map(x => x[0])], MOIS.map((x, i) => [x, ...s3.map(([k]) => ent(cm[k][i]))])]]] : []),
    [s3.length ? 5 : 12, "Ventes par famille", "En FCFA", c => barres(c, lc.map(([k, v]) => ({ n: k, v: [v] })), [["", S1]], { f: court }), () => [["Famille", "Ventes"], lc.map(([k, v]) => [k, fcfa(v)])]],
  ]);
}

function finances() {
  const b = bilan(), sv = servicesBilan(P).sort((x, y) => y.ca - x.ca), deux = [["Consultations", S1], ["Médicaments", S2]], cum = []; MOIS.reduce((a, _, i) => cum[i] = a + bilan(S, i).ca, 0);
  const top3 = 100 * sv.slice(0, 3).reduce((a, x) => a + x.ca, 0) / sv.reduce((a, x) => a + x.ca, 0), pa = groupes(D.paiements), st = pa.reduce((a, x) => a + x[1], 0), cher = [...sv].sort((x, y) => y.cout - x.cout);
  page(S < 0 ? `Trois départements font ${ent(top3)} % du chiffre d'affaires` : `Les finances du département ${D.services[S][0]}`, ou(), [["Chiffre d'affaires", fcfa(b.ca), ...evol("ca")], ["Consultations", fcfa(b.cc), pct(100 * b.cc / b.ca) + " du total"], ["Médicaments", fcfa(b.cm), pct(100 * b.cm / b.ca) + " du total"], ["Coût moyen du traitement", ent(b.cout) + " FCFA", ...evol("cout", 0)], ["Recette par patient", ent(b.ca / b.pat) + " FCFA"]], [
    [7, "Chiffre d'affaires par mois", "En FCFA", c => colonnes(c, parMois(i => { const x = bilan(S, i); return [x.cc, x.cm]; }), deux), () => [["Mois", "Consultations", "Médicaments", "Total"], MOIS.map((x, i) => { const k = bilan(S, i); return [x, fcfa(k.cc), fcfa(k.cm), fcfa(k.ca)]; })]],
    [5, "Cumul depuis janvier", "En FCFA", c => lignes(c, MC, [{ nom: "Cumul", couleur: S1, v: cum }], { aire: true, noms: MOIS, etiquettes: (i, l) => l > 520 || i % 2 === 0 }), () => [["Mois", "Cumul"], MOIS.map((x, i) => [x, fcfa(cum[i])])]],
    [6, "Chiffre d'affaires par département", "Du plus élevé au plus faible", c => barres(c, sv.map(x => ({ n: x.nom, v: [x.cc, x.cm], actif: S < 0 || x.i === S ? undefined : false })), deux), () => [["Département", "Consultations", "Médicaments", "Total"], sv.map(x => [x.nom, fcfa(x.cc), fcfa(x.cm), fcfa(x.ca)])]],
    [6, "Coût moyen du traitement", "FCFA par consultation, médicament compris", c => barres(c, cher.map(x => ({ n: x.nom, v: [x.cout], actif: S < 0 || x.i === S })), [["", S1]], { f: ent }), () => [["Département", "Coût moyen"], cher.map(x => [x.nom, ent(x.cout) + " FCFA"])]],
    [12, "Comment les patients paient", "Part des consultations", c => barres(c, pa.map(([k, v]) => ({ n: k, v: [100 * v / st] })), [["", S1]], { f: pct }), tableGroupes(D.paiements, "Mode de paiement")],
  ]);
}

function projet() {
  const [np, nm, nc, nu, na] = D.volumes;
  page("Du fichier brut au tableau de bord", "Une architecture de données complète : cinq formats de fichiers, un flux temps réel, un data warehouse, une base documentaire et ce site.", [["Consultations", ent(nc)], ["Patients", ent(np)], ["Médecins", ent(nm)], ["Admissions aux urgences", ent(nu)], ["Analyses de laboratoire", ent(na)]], [
    [12, "Le chemin des données", "", c => c.innerHTML = `<div class="flux">${[["Sources", ["patients.xml", "medecins.xlsx", "services.csv, medicaments.csv", "consultations.txt", "urgences.json, analyses.csv", "Flux Kafka des urgences"]], ["ETL Python", ["Lecture de cinq formats", "Contrôle et nettoyage", "Journal de chaque correction", "Chargement en une transaction"]], ["Data warehouse PostgreSQL", ["6 dimensions : dates, patients, médecins, services, médicaments, consultations", "Table fact_consultations et deux tables de faits complémentaires", "Vues KPI avec RANK, ROW_NUMBER, LAG"]], ["Restitution", ["6 dashboards Metabase", "Dossiers patients dans MongoDB", "Ce site, hébergé en continu"]]].map(([t, l]) => `<section><h3>${t}</h3><ul>${l.map(x => `<li>${x}</li>`).join("")}</ul></section>`).join("")}</div>`],
    [12, "La qualité des données", "Anomalies injectées volontairement dans les fichiers, puis traitées par l'ETL", c => c.innerHTML = tableauTexte(["Fichier", "Anomalie", "Traitement", "Lignes"], D.qualite.map(r => [r[0], r[1], r[2], ent(r[3])]))],
    [6, "Comment lire les indicateurs", "", c => c.innerHTML = `<div class="texte"><p><strong>Chiffre d'affaires :</strong> coût de la consultation plus prix unitaire du médicament prescrit. Les analyses et l'hospitalisation ne sont pas facturées dans les données.</p><p><strong>Patients différents :</strong> un patient vu trois fois dans la période compte une fois.</p><p><strong>Taux d'urgence :</strong> part des consultations marquées urgentes. L'onglet Urgences suit un autre fichier, celui des admissions.</p><p><strong>Score du palmarès :</strong> chaque critère est rapporté au meilleur candidat, puis pondéré. Par défaut : 40 % chiffre d'affaires, 40 % consultations, 20 % satisfaction.</p></div>`],
    [6, "Ce qui est simulé", "", c => c.innerHTML = `<div class="texte"><p>Tout. L'hôpital, les médecins, les patients et les montants sont produits par un générateur reproductible. Il imite des tendances plausibles : paludisme en saison des pluies, infections respiratoires pendant l'harmattan, urgences en soirée.</p><p>Ces chiffres ne décrivent aucun établissement réel et ne doivent pas servir de référence médicale.</p><p>Le site ne publie que des totaux, jamais de fiche de patient.</p></div>`],
  ]);
}
const tableauTexte = (t, rows) => `<div class="scroll"><table><thead><tr>${t.map((x, i) => `<th class="${i === 3 ? "num" : i === 0 ? "facult" : ""}">${esc(x)}</th>`).join("")}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((x, i) => `<td class="${i === 3 ? "num" : i === 0 ? "facult" : ""}">${esc(x)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;

/* ---------- Navigation ---------- */
const courante = () => VUES[location.hash.slice(1)] ? location.hash.slice(1) : "synthese";
function rendre() {
  const v = courante(); bulle.hidden = true;
  document.querySelectorAll("#onglets a").forEach(a => a.hash === "#" + v ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  $("#filtres").hidden = v === "projet"; $("#filtres").style.display = v === "projet" ? "none" : ""; $("#raz").hidden = P === 16 && S < 0;
  VUES[v][1]();
}
function demarrer(d) {
  D = d;
  $("#onglets").innerHTML = Object.entries(VUES).map(([k, [n]]) => `<a href="#${k}">${n}</a>`).join("");
  $("#periode").innerHTML = `<option value="16">Année 2026</option><optgroup label="Trimestres">${[12, 13, 14, 15].map(p => `<option value="${p}">${nomP(p)}</option>`).join("")}</optgroup><optgroup label="Mois">${MOIS.map((m, i) => `<option value="${i}">${m} 2026</option>`).join("")}</optgroup>`;
  $("#service").innerHTML = `<option value="-1">Tout l'hôpital</option>` + D.services.map((s, i) => [s[0], i]).sort((a, b) => a[0].localeCompare(b[0], "fr")).map(([n, i]) => `<option value="${i}">${esc(n)}</option>`).join("");
  $("#periode").onchange = e => { P = +e.target.value; rendre(); }; $("#service").onchange = e => { S = +e.target.value; rendre(); };
  $("#raz").onclick = () => { P = 16; S = -1; $("#periode").value = 16; $("#service").value = -1; rendre(); };
  const a = bilan(-1, 16), m = MOIS.map((_, i) => ({ i, ...bilan(-1, i) })), aff = [...m].sort((x, y) => y.n - x.n)[0], riche = [...m].sort((x, y) => y.ca - x.ca)[0];
  $("#titre").textContent = aff.i === riche.i ? `${MOIS[aff.i]} a été le mois de tous les records` : `${MOIS[aff.i]} a été le mois le plus affluent`;
  $("#chapeau").textContent = `${ent(aff.n)} consultations et ${fcfa(riche.ca)} de chiffre d'affaires${aff.i === riche.i ? " en un seul mois" : ` en ${MOIS[riche.i].toLowerCase()}`}. Explorez l'année 2026 par mois, par département et par médecin.`;
  $("#chiffres").innerHTML = [["consultations", ent(a.n)], ["patients", ent(a.pat)], ["FCFA générés", court(a.ca)]].map(([t, v]) => `<div><dt>${t}</dt><dd>${v}</dd></div>`).join("");
  if (DEPOT) $("#lien-depot").innerHTML = `<a href="${esc(DEPOT)}">Voir le code source sur GitHub</a>`;
  addEventListener("hashchange", () => { rendre(); const y = $(".barre").offsetTop; if (scrollY > y) scrollTo(0, y); });
  rendre();
}
fetch("data/dashboard.json").then(r => { if (!r.ok) throw Error(r.status); return r.json(); }).then(demarrer).catch(e => { console.error(e); vue.innerHTML = "<p>Les données n'ont pas pu être chargées. Rechargez la page.</p>"; });
}

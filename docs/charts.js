"use strict";
/* Petits graphiques SVG et HTML, sans bibliothèque. */
const nf = new Intl.NumberFormat("fr-FR"), nf1 = new Intl.NumberFormat("fr-FR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }), nf2 = new Intl.NumberFormat("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const ent = v => nf.format(Math.round(v));
const court = v => v >= 1e9 ? nf2.format(v / 1e9) + " Md" : v >= 1e6 ? nf1.format(v / 1e6) + " M" : v >= 1e4 ? nf.format(Math.round(v / 1e3)) + " k" : ent(v);
const fcfa = v => court(v) + " FCFA";
const pct = v => nf1.format(v) + " %";
const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const bulle = document.getElementById("bulle");
function placer(x, y) {
  const r = bulle.getBoundingClientRect();
  bulle.style.left = Math.max(8, Math.min(innerWidth - r.width - 8, x + 14)) + "px";
  bulle.style.top = (y + r.height + 24 > innerHeight ? y - r.height - 12 : y + 16) + "px";
}
/* Tout élément avec data-b (« valeur|détail ») affiche une bulle au survol et au clavier. */
function montrer(e, x, y) {
  const [v, ...d] = e.dataset.b.split("|");
  const b = document.createElement("b"); b.textContent = v;
  bulle.replaceChildren(b, d.join("\n")); bulle.hidden = false; placer(x, y);
}
document.addEventListener("pointermove", ev => { const e = ev.target.closest?.("[data-b]"); e ? montrer(e, ev.clientX, ev.clientY) : bulle.hidden = true; });
document.addEventListener("focusin", ev => { const e = ev.target.closest("[data-b]"); if (e) { const r = e.getBoundingClientRect(); montrer(e, r.left + r.width / 2, r.top); } else bulle.hidden = true; });
document.addEventListener("keydown", ev => { if (ev.key === "Escape") bulle.hidden = true; });

function graduations(max, n = 4) {
  if (max <= 0) return [0, 1];
  const brut = max / n, p = 10 ** Math.floor(Math.log10(brut)), pas = [1, 2, 2.5, 5, 10].find(k => k * p >= brut) * p, t = [];
  for (let v = 0; v < max + pas * .999; v += pas) t.push(v);
  return t;
}
const legende = noms => `<div class="legende">${noms.map(([n, c]) => `<span><i style="background:${c}"></i>${esc(n)}</span>`).join("")}</div>`;

/* Le graphique se redessine à la largeur réelle de son conteneur. */
const taille = new ResizeObserver(es => es.forEach(e => e.target._dessin?.(e.contentRect.width)));
function svg(el, hauteur, dessin, avant = "") {
  el.innerHTML = avant + `<svg class="gr" height="${hauteur}"></svg>`;
  const s = el.querySelector("svg");
  el._dessin = l => { if (l > 0) { s.setAttribute("viewBox", `0 0 ${l} ${hauteur}`); s.innerHTML = dessin(l, hauteur); } };
  el._dessin(el.clientWidth); taille.observe(el);
}
const fondAxes = (l, h, t, y, g, bas, f) => t.map(v => `<line class="${v ? "grid" : "axe"}" x1="${g}" x2="${l}" y1="${y(v)}" y2="${y(v)}"/><text x="${g - 8}" y="${y(v) + 4}" text-anchor="end">${esc(f(v).replace(/,0+(?=\s|$)/, ""))}</text>`).join("");

/* Colonnes simples ou empilées. d = [{x, v:[...], actif}], series = [[nom, couleur]] */
function colonnes(el, d, series, { h = 260, f = court, repere = true } = {}) {
  const tot = d.map(r => r.v.reduce((a, b) => a + b, 0)), max = Math.max(...tot), t = graduations(max);
  svg(el, h, (l) => {
    const g = 50, bas = 26, y = v => h - bas - (h - bas - 20) * v / t.at(-1), pas = (l - g) / d.length, w = Math.min(24, pas * .66);
    return fondAxes(l, h, t, y, g, bas, f) + d.map((r, i) => {
      const x = g + pas * i + (pas - w) / 2; let cum = 0;
      const barres = r.v.map((v, k) => {
        if (!v) return ""; const y0 = y(cum), y1 = y(cum += v), dernier = k === r.v.length - 1, ht = Math.max(1, y0 - y1 - (dernier ? 0 : 2)), rr = dernier ? Math.min(4, ht) : 0;
        return `<path d="M${x} ${y1 + ht}V${y1 + rr}q0 ${-rr} ${rr} ${-rr}h${w - 2 * rr}q${rr} 0 ${rr} ${rr}V${y1 + ht}z" fill="${r.actif === false ? "var(--pale)" : series[k][1]}"/>`.replace(`M${x} ${y1 + ht}`, `M${x} ${dernier ? y0 : y1 + 2 + ht}`).replace(`V${y1 + ht}z`, `V${dernier ? y0 : y1 + 2 + ht}z`);
      }).join("");
      const info = `${f(tot[i])}|${r.nom || r.x}` + (series.length > 1 ? "|" + series.map((s, k) => `${s[0]} : ${f(r.v[k])}`).join("|") : "");
      return barres + (repere && tot[i] === max ? `<text class="fort" x="${x + w / 2}" y="${y(tot[i]) - 6}" text-anchor="middle">${esc(f(max))}</text>` : "")
        + (pas > 31 || i % 2 === 0 ? `<text x="${x + w / 2}" y="${h - 7}" text-anchor="middle">${esc(r.x)}</text>` : "")
        + `<rect class="cible" tabindex="0" data-b="${esc(info)}" aria-label="${esc(info.replaceAll("|", ", "))}" x="${g + pas * i}" y="10" width="${pas}" height="${h - bas - 10}"/>`;
    }).join("");
  }, series.length > 1 ? legende(series) : "");
}

/* Lignes. xs = libellés, series = [{nom, couleur, v, fin}] ; aire = remplissage léger de la première. */
function lignes(el, xs, series, { h = 260, f = court, noms = xs, etiquettes = i => true, aire = false, fond = null } = {}) {
  const t = graduations(Math.max(...series.flatMap(s => s.v), ...(fond || [0])));
  svg(el, h, l => {
    const g = 46, bas = 26, m = fond ? (l - 56) / xs.length / 2 : 6, d = 4 + m, y = v => h - bas - (h - bas - 12) * v / t.at(-1), x = i => g + m + (l - g - d - m) * i / Math.max(1, xs.length - 1);
    const ch = v => v.map((k, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(k).toFixed(1)}`).join("");
    const larg = (l - g - 10) / xs.length;
    return fondAxes(l, h, t, y, g, bas, f)
      + (fond ? fond.map((v, i) => `<rect x="${x(i) - Math.max(.5, larg * .35)}" width="${Math.max(1, larg * .7)}" y="${y(v)}" height="${y(0) - y(v)}" fill="var(--pale)"/>`).join("") : "")
      + (aire ? `<path d="${ch(series[0].v)}L${x(xs.length - 1)} ${y(0)}L${x(0)} ${y(0)}Z" fill="${series[0].couleur}" opacity=".1"/>` : "")
      + series.map(s => `<path d="${ch(s.v)}" fill="none" stroke="${s.couleur}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`).join("")
      + xs.map((k, i) => etiquettes(i, l) ? `<text x="${x(i)}" y="${h - 7}" text-anchor="middle">${esc(k)}</text>` : "").join("")
      + xs.map((k, i) => { const b = `${noms[i]}` + (fond ? `|Consultations : ${f(fond[i])}` : "") + series.map(s => `|${s.nom} : ${f(s.v[i])}`).join(""); return `<rect class="cible" data-b="${esc(b)}" x="${x(i) - larg / 2}" width="${larg}" y="8" height="${h - bas - 8}"/>`; }).join("");
  }, series.length > 1 || fond ? legende([...(fond ? [["Par jour", "var(--pale)"]] : []), ...series.map(s => [s.nom, s.couleur])]) : "");
}

/* Barres horizontales. d = [{n, v:[...], b}] */
function barres(el, d, series, { f = court, seuil } = {}) {
  const max = Math.max(...d.map(r => r.v.reduce((a, b) => a + b, 0)), 1e-9);
  el.innerHTML = (series.length > 1 ? legende(series) : "") + `<div class="hb">${d.map(r => {
    const s = r.v.reduce((a, b) => a + b, 0), info = r.b || `${f(s)}|${r.n}` + (series.length > 1 ? "|" + series.map((k, i) => `${k[0]} : ${f(r.v[i])}`).join("|") : "");
    return `<div class="l">${esc(r.n)}</div><div class="p" tabindex="0" data-b="${esc(info)}"><div class="b" style="width:calc((100% - 92px) * ${s / max})">${r.v.map((v, i) => `<i style="flex:${v};background:${r.actif === false ? "var(--pale)" : r.c || series[i][1]}"></i>`).join("")}</div><span class="v">${esc(f(s))}</span></div>`;
  }).join("")}</div>`;
}

/* Carte de chaleur. m[ligne][colonne] ; echelle par ligne ou globale. */
function chaleur(el, rows, cols, m, { f = ent, parLigne = false, unite = "", detail = (i, j) => `${rows[i]}, ${cols[j]}` } = {}) {
  const max = Math.max(...m.flat()), ml = m.map(r => Math.max(...r));
  el.innerHTML = `<div class="scroll"><div class="chaleur" style="grid-template-columns:auto repeat(${cols.length},minmax(0,1fr))"><span></span>${cols.map(c => `<span class="h">${esc(c)}</span>`).join("")}${rows.map((r, i) => `<span class="n">${esc(r)}</span>` + m[i].map((v, j) => {
    const p = (parLigne ? (v - Math.min(...m[i])) / ((ml[i] - Math.min(...m[i])) || 1) : v / (max || 1)) * 100;
    return `<i data-b="${esc(`${f(v)} ${unite}|${detail(i, j)}`)}" style="background:color-mix(in oklab,var(--s1) ${p.toFixed(0)}%,var(--creux))"></i>`;
  }).join("")).join("")}</div></div><div class="echelle">${parLigne ? "Mois le plus calme" : "Peu"}<i></i>${parLigne ? "Mois le plus chargé" : "Beaucoup"}</div>`;
}

const tableau = (tetes, rows) => `<div class="scroll"><table><thead><tr>${tetes.map((t, i) => `<th class="${i ? "num" : ""}">${esc(t)}</th>`).join("")}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((c, i) => `<td class="${i ? "num" : ""}">${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;

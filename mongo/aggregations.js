// Exercice 9 : agrégations MongoDB. Lancement : make mongo
const d = db.getSiblingDB("hospital_dwh").dossiers_patients;
const montrer = (titre, etapes) => { print(`\n== ${titre}`); console.table(d.aggregate(etapes).toArray()); };

montrer("Patients et coût moyen par service", [
  { $unwind: "$consultations" },
  { $group: { _id: { s: "$consultations.service", p: "$_id" }, n: { $sum: 1 }, cout: { $sum: "$consultations.cout_total" } } },
  { $group: { _id: "$_id.s", patients: { $sum: 1 }, consultations: { $sum: "$n" }, cout: { $sum: "$cout" } } },
  { $project: { _id: 0, service: "$_id", patients: 1, consultations: 1, cout_moyen: { $round: [{ $divide: ["$cout", "$consultations"] }, 0] } } },
  { $sort: { patients: -1 } },
]);

montrer("Urgences critiques par symptôme", [
  { $unwind: "$urgences" },
  { $match: { "urgences.niveau": "Critique" } },
  { $group: { _id: "$urgences.symptomes", cas: { $sum: 1 }, attente_moyenne: { $avg: "$urgences.attente_minutes" } } },
  { $project: { _id: 0, symptome: "$_id", cas: 1, attente_moyenne: { $round: ["$attente_moyenne", 1] } } },
  { $sort: { cas: -1 } },
]);

montrer("Dix médecins les plus sollicités", [
  { $unwind: "$consultations" },
  { $group: { _id: "$consultations.medecin.id", medecin: { $first: "$consultations.medecin.nom" }, service: { $first: "$consultations.service" }, consultations: { $sum: 1 }, chiffre_affaires: { $sum: "$consultations.cout_total" } } },
  { $sort: { consultations: -1, _id: 1 } }, { $limit: 10 }, { $project: { _id: 0 } },
]);

montrer("Dix patients les plus critiques (3 points par urgence critique, 1 par élevée, 2 par analyse critique)", [
  { $project: {
      critiques: { $size: { $filter: { input: "$urgences", cond: { $eq: ["$$this.niveau", "Critique"] } } } },
      elevees: { $size: { $filter: { input: "$urgences", cond: { $eq: ["$$this.niveau", "Élevé"] } } } },
      analyses: { $sum: { $map: { input: "$consultations", in: { $size: { $filter: { input: "$$this.analyses", as: "a", cond: { $eq: ["$$a.resultat", "Critique"] } } } } } } },
  } },
  { $addFields: { score: { $add: [{ $multiply: ["$critiques", 3] }, "$elevees", { $multiply: ["$analyses", 2] }] } } },
  { $sort: { score: -1, _id: 1 } }, { $limit: 10 },
]);

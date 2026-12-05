import type { BoardExtension } from "./scripts/contract";

export default {
  id: "filing-note",
  version: "0.2.0",
  api: 1,
  modes: ["simulated", "real"],
  requires: ["filing-review-records"],
  slot: "filing-reviews",
  title: { en: "Filing Note", de: "Berichtsnotiz" },
  description: {
    en: "Read a filing review in the workbook’s Board, with the recorded answer first and its evidence close at hand.",
    de: "Lies die Berichtsprüfung im Workbook-Board mit der festgehaltenen Antwort zuerst und den zugehörigen Belegen.",
  },
  author: "portdive",
  owners: [{ name: "portdive/skills project owner", contact: "https://github.com/portdive/skills" }],
  maintainers: [{ name: "portdive/skills project maintainers", contact: "https://github.com/portdive/skills" }],
  features: [
    { en: "Recorded question, PM decision and next evidence", de: "Fragestellung, Entscheidung des Portfoliomanagers und nächste Belege" },
    { en: "Current and prior rounds with their accepted seat submissions", de: "Aktuelle und frühere Runden mit angenommenen Beiträgen der Rollen" },
  ],
  license: "MIT OR Apache-2.0",
  fields: [],
  actions: [],
  presentation: {
    sections: [
      { key: "answer", label: { en: "Filing review", de: "Berichtsprüfung" } },
      { key: "evidence", label: { en: "Review evidence", de: "Belege zur Prüfung" } },
    ],
    packets: {
      analyst: [
        { key: "claim", label: { en: "Claim", de: "Befund" } },
        { key: "falsifier", label: { en: "What would overturn it", de: "Was den Befund widerlegen würde" } },
        { key: "price-and-identity", label: { en: "Price and listing", de: "Kurs und Notierung" } },
        { key: "citations", label: { en: "Filing sources", de: "Quellen aus dem Bericht" } },
      ],
      challenger: [
        { key: "objections", label: { en: "Objections", de: "Einwände" } },
        { key: "independent-tests", label: { en: "Independent tests", de: "Unabhängige Prüfungen" } },
      ],
      "analyst-reply": [
        { key: "conclusion", label: { en: "Reply conclusion", de: "Ergebnis der Stellungnahme" } },
        { key: "responses", label: { en: "Responses to objections", de: "Antworten auf Einwände" } },
      ],
      risk: [
        { key: "listing", label: { en: "Listing", de: "Notierung" } },
        { key: "assessment", label: { en: "Risk assessment", de: "Risikoeinschätzung" } },
        { key: "mark", label: { en: "Recorded mark", de: "Festgehaltener Kurs" } },
      ],
      pm: [
        { key: "ruling", label: { en: "PM decision", de: "Entscheidung des Portfoliomanagers" } },
        { key: "conclusion", label: { en: "Conclusion", de: "Ergebnis" } },
        { key: "reason", label: { en: "Reason", de: "Begründung" } },
        { key: "basis", label: { en: "Basis", de: "Grundlage" } },
        { key: "uncertainty", label: { en: "Uncertainty", de: "Unsicherheit" } },
        { key: "follow-up", label: { en: "Next evidence", de: "Nächste Belege" } },
        { key: "reopening", label: { en: "Condition for reopening", de: "Bedingung für eine erneute Prüfung" } },
        { key: "checkpoint", label: { en: "Checkpoint", de: "Nächster Prüfpunkt" } },
        { key: "dispositions", label: { en: "Rulings on objections", de: "Entscheidungen zu Einwänden" } },
      ],
    },
    labels: {
      "current-round": { en: "Current round", de: "Aktuelle Runde" },
      "prior-rounds": { en: "Prior rounds", de: "Frühere Runden" },
      "question": { en: "Recorded question", de: "Festgehaltene Fragestellung" },
      "pm-ruling": { en: "PM decision", de: "Entscheidung des Portfoliomanagers" },
      "reason": { en: "Reason", de: "Begründung" },
      "follow-up": { en: "Next evidence", de: "Nächste Belege" },
      "portfolio-effect": { en: "Recorded portfolio effect", de: "Dokumentierte Portfolioauswirkung" },
    },
  },
} as const satisfies BoardExtension;

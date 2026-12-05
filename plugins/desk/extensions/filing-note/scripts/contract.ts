const modeKeys = ["simulated", "real"] as const;
const sectionKeys = ["answer", "evidence", "owner-decisions"] as const;
const seatKeys = ["analyst", "challenger", "analyst-reply", "risk", "pm"] as const;
const packetKeys = {
  analyst: ["claim", "falsifier", "price-and-identity", "citations"],
  challenger: ["objections", "independent-tests"],
  "analyst-reply": ["conclusion", "responses"],
  risk: ["listing", "assessment", "mark"],
  pm: ["ruling", "conclusion", "reason", "basis", "uncertainty", "follow-up", "reopening", "checkpoint", "dispositions"],
} as const;
const labelKeys = [
  "open", "adjudicated", "reopened", "current-round", "prior-rounds", "seat-analyst",
  "seat-challenger", "seat-analyst-reply", "seat-risk", "seat-pm", "question", "reason",
  "portfolio-effect", "follow-up", "last-handoff", "next-seat", "filed", "awaiting-filing",
  "later-handoff", "pm-ruling", "outcome-uphold", "outcome-revise", "outcome-defer",
  "outcome-escalate", "read-owner-decision", "citations", "available", "test", "result",
  "closure-condition", "objections-ruled", "remaining-objections",
] as const;
export type LocalizedText = Readonly<{ en: string; [locale: string]: string }>;
export type BoardMode = (typeof modeKeys)[number];
export type FilingSection = (typeof sectionKeys)[number];
export type FilingSeat = (typeof seatKeys)[number];
export type FilingLabel = (typeof labelKeys)[number];

export type FilingPresentation = Readonly<{
  sections: readonly Readonly<{ key: FilingSection; label: LocalizedText }>[];
  labels: Readonly<Partial<Record<FilingLabel, LocalizedText>>>;
  packets: Readonly<{ [Seat in FilingSeat]?: readonly Readonly<{
    key: (typeof packetKeys)[Seat][number]; label: LocalizedText;
  }>[] }>;
  seats?: readonly FilingSeat[];
}>;

export type PackageContact = Readonly<{ name: string; contact?: string }>;
export type PackageContacts = readonly [PackageContact, ...PackageContact[]];

export type BoardExtension = Readonly<{
  id: string;
  version: string;
  api: 1;
  modes: readonly BoardMode[];
  requires: readonly ["filing-review-records"];
  slot: "filing-reviews";
  title: LocalizedText;
  description: LocalizedText;
  author: string;
  owners: PackageContacts;
  maintainers: PackageContacts;
  features: readonly LocalizedText[];
  license: string;
  fields: readonly [];
  actions: readonly [];
  presentation: FilingPresentation;
}>;

const extensionKeys = [
  "id", "version", "api", "modes", "requires", "slot", "title", "description", "author", "owners", "maintainers",
  "features", "license", "fields", "actions", "presentation",
];
const extensionId = /^[a-z][a-z0-9]*(?:[-.][a-z0-9]+)*$/u;
const localeKey = /^[a-z]{2}(?:-[A-Z]{2})?$/u;
const semver = /^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-((?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$/u;

function record(value: unknown, keys: readonly string[], path: string): Record<string, unknown> {
  if (
    typeof value !== "object" || value === null ||
    Object.getPrototypeOf(value) !== Object.prototype ||
    Reflect.ownKeys(value).length !== keys.length ||
    !keys.every(key => Object.hasOwn(value, key))
  ) {
    throw new Error(`${path} requires exactly ${keys.join(", ")}`);
  }
  return value as Record<string, unknown>;
}

function text(value: unknown, path: string): string {
  if (
    typeof value !== "string" || !value.trim() || [...value.trim()].length > 500 ||
    /[^\p{L}\p{M}\p{N}\p{P}\p{S} ]/u.test(value)
  ) {
    throw new Error(`${path} requires 1–500 printable characters`);
  }
  return value;
}

function translations(value: unknown, path: string): LocalizedText {
  if (typeof value !== "object" || value === null || Object.getPrototypeOf(value) !== Object.prototype) {
    throw new Error(`${path} must be a localized text object`);
  }
  const keys = Reflect.ownKeys(value);
  if (
    !keys.includes("en") || keys.length > 32 ||
    !keys.every(key => typeof key === "string" && key === key.trim() && localeKey.test(key))
  ) {
    throw new Error(`${path} requires English and allows up to 32 language tags such as en or de-AT`);
  }
  const localized = value as Record<string, unknown>;
  return {
    en: text(localized.en, `${path}.en`),
    ...Object.fromEntries(
      Object.keys(localized).filter(key => key !== "en").sort().map(key => [key, text(localized[key], `${path}.${key}`)]),
    ),
  };
}

function list<Item>(value: unknown, path: string, read: (item: unknown, path: string) => Item): Item[] {
  if (!Array.isArray(value)) {
    throw new Error(`${path} must be an array`);
  }
  return Array.from(value, (item: unknown, index) => read(item, `${path}[${index}]`));
}

function readContacts(value: unknown, path: string): PackageContacts {
  if (!Array.isArray(value) || value.length < 1 || value.length > 16) {
    throw new Error(`${path} requires 1–16 contacts`);
  }
  const names = new Set<string>();
  const entries = list(value, path, (item, itemPath) => {
    const hasContact = item !== null && typeof item === "object" && Object.hasOwn(item, "contact");
    const row = record(item, hasContact ? ["name", "contact"] : ["name"], itemPath);
    const name = text(row.name, `${itemPath}.name`);
    const identity = name.trim();
    if (names.has(identity)) {
      throw new Error(`${path} requires unique names`);
    }
    names.add(identity);
    return hasContact ? { name, contact: text(row.contact, `${itemPath}.contact`) } : { name };
  });
  return entries as [PackageContact, ...PackageContact[]];
}

function keysIn<Key extends string>(keys: readonly Key[]): (value: unknown, path: string) => Key {
  const seen = new Set<Key>();
  return (value, path) => {
    const allowed = keys.find(candidate => candidate === value);
    if (allowed === undefined || seen.has(allowed)) {
      throw new Error(`${path} must be an unused key from ${keys.join(", ")}`);
    }
    seen.add(allowed);
    return allowed;
  };
}

function readPresentation(value: unknown): FilingPresentation {
  const hasSeats = value !== null && typeof value === "object" && Object.hasOwn(value, "seats");
  const path = "presentation";
  const { sections, labels, packets, seats } = record(
    value, hasSeats ? ["sections", "labels", "packets", "seats"] : ["sections", "labels", "packets"], path,
  );
  const readSection = keysIn(sectionKeys);
  const resolvedSections = list(sections, `${path}.sections`, (section, sectionPath) => {
    const { key, label } = record(section, ["key", "label"], sectionPath);
    return { key: readSection(key, `${sectionPath}.key`), label: translations(label, `${sectionPath}.label`) };
  });
  if (resolvedSections[0]?.key !== "answer") {
    throw new Error("presentation.sections must begin with the filing answer");
  }
  if (typeof labels !== "object" || labels === null || Object.getPrototypeOf(labels) !== Object.prototype) {
    throw new Error("presentation.labels must be a plain object");
  }
  const readLabel = keysIn(labelKeys);
  const resolvedLabels = Object.fromEntries(Reflect.ownKeys(labels).sort((a, b) => String(a) < String(b) ? -1 : Number(String(a) !== String(b)))
    .map(key => {
      const match = readLabel(key, `${path}.labels`);
      return [match, translations((labels as Record<string, unknown>)[match], `${path}.labels.${match}`)];
    }));
  if (typeof packets !== "object" || packets === null || Object.getPrototypeOf(packets) !== Object.prototype) {
    throw new Error("presentation.packets must be a plain object");
  }
  const readSeat = keysIn(seatKeys);
  const resolvedPackets = Object.fromEntries(Reflect.ownKeys(packets).map(key => readSeat(key, `${path}.packets`))
    .sort().map(seat => {
      const readKey = keysIn<string>(packetKeys[seat]);
      const rows = list((packets as Record<string, unknown>)[seat], `${path}.packets.${seat}`, (row, rowPath) => {
        const { key, label } = record(row, ["key", "label"], rowPath);
        return { key: readKey(key, `${rowPath}.key`), label: translations(label, `${rowPath}.label`) };
      });
      return [seat, rows];
    }));
  const base = { sections: resolvedSections, labels: resolvedLabels, packets: resolvedPackets };
  return hasSeats ? { ...base, seats: list(seats, `${path}.seats`, keysIn(seatKeys)) } : base;
}

// Returning a fresh object fixes object-key order while preserving author-selected row order.
export function readExtension(value: unknown): BoardExtension {
  const { id, version, api, modes, requires, slot, title, description, author, owners, maintainers, features, license, fields, actions, presentation } =
    record(value, extensionKeys, "board.json");
  if (typeof id !== "string" || id.length > 80 || id !== id.trim() || !extensionId.test(id)) {
    throw new Error("id must be a lowercase kebab-case or dot-qualified name");
  }
  if (typeof version !== "string" || version !== version.trim() || !semver.test(version)) {
    throw new Error(`${id}: version must be SemVer`);
  }
  if (api !== 1 || slot !== "filing-reviews") {
    throw new Error(`${id}: requires Board API 1 and the filing-reviews slot`);
  }
  const enabledModes = list(modes, `${id}.modes`, keysIn(modeKeys));
  if (!enabledModes.length) {
    throw new Error(`${id}.modes requires at least one supported mode`);
  }
  if (
    !Array.isArray(requires) || requires.length !== 1 || requires[0] !== "filing-review-records" ||
    ![fields, actions].every(rows => Array.isArray(rows) && rows.length === 0)
  ) {
    throw new Error("The filing reader requires filing-review-records and empty fields and actions");
  }
  const featureLabels = list(features, `${id}.features`, translations);
  if (featureLabels.length > 32) {
    throw new Error(`${id}.features allows up to 32 descriptions`);
  }
  return {
    id,
    version,
    api,
    modes: enabledModes,
    requires: ["filing-review-records"],
    slot,
    title: translations(title, `${id}.title`),
    description: translations(description, `${id}.description`),
    author: text(author, `${id}.author`),
    owners: readContacts(owners, `${id}.owners`),
    maintainers: readContacts(maintainers, `${id}.maintainers`),
    features: featureLabels,
    license: text(license, `${id}.license`),
    fields: [],
    actions: [],
    presentation: readPresentation(presentation),
  };
}

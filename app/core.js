/*
 * Family Vault — browser core (Phase 2–3: validation, rendering, ZIP read/write).
 *
 * This file contains no user data. It provides normalization, validation,
 * tree layout, safe Markdown rendering, search helpers, and a small ZIP reader.
 * It is intentionally dependency-free and works in browsers and Node.js.
 */
(function (global) {
  "use strict";

  const SCHEMA = "family-vault/2";
  const CONFIDENCE = new Set(["confirmed", "probable", "hypothesis", "unknown"]);
  const SEX = new Set(["M", "F", "X", "U"]);
  const PARENT_QUALIFIER = new Set(["biological", "adoptive", "step", "foster", "unknown"]);
  const SPOUSE_STATUS = new Set(["married", "partner", "divorced", "widowed", "unknown"]);
  const DATE_QUALIFIER = new Set(["exact", "approx", "before", "after", "unknown"]);
  const EVENT_TYPES = new Set([
    "residence",
    "education",
    "military",
    "occupation",
    "transport",
    "migration",
    "other",
  ]);
  const DOSSIER_KINDS = new Set(["biography", "research", "document", "interview", "other"]);
  const MEDIA_KINDS = new Set(["image", "pdf", "audio", "video", "other"]);
  const RESEARCH_STATUS = new Set(["open", "in_progress", "resolved", "rejected"]);
  const SEARCH_OUTCOMES = new Set(["found", "no_match", "partial", "blocked", "error"]);
  const SEARCH_SCOPES = new Set(["person", "family", "place", "collection"]);
  const SEARCH_PERFORMED_BY = new Set(["user", "agent", "unknown"]);
  const MEDIA_ROLES = new Set(["attachment", "source_snapshot"]);
  const CAPTURE_METHODS = new Set(["browser_pdf", "browser_screenshot", "text_copy", "html_save", "manual_upload", "other"]);
  const LINK_STATUSES = new Set(["unknown", "alive", "dead", "changed"]);
  const LINK_REVIEW_MAX_AGE_DAYS = 365;
  const SNAPSHOT_TEXT_MAX_CHARS = 200000;
  const MAX_CHANGED_WORDS = 80;
  const PRIVACY = new Set(["private", "family", "public"]);
  const ID_PATTERNS = {
    person: /^p_[A-Za-z0-9][A-Za-z0-9_-]*$/,
    relationship: /^r_[A-Za-z0-9][A-Za-z0-9_-]*$/,
    event: /^e_[A-Za-z0-9][A-Za-z0-9_-]*$/,
    source: /^s_[A-Za-z0-9][A-Za-z0-9_-]*$/,
    dossier: /^d_[A-Za-z0-9][A-Za-z0-9_-]*$/,
    media: /^m_[A-Za-z0-9][A-Za-z0-9_-]*$/,
    research: /^q_[A-Za-z0-9][A-Za-z0-9_-]*$/,
    search: /^w_[A-Za-z0-9][A-Za-z0-9_-]*$/,
  };
  const HASH_RE = /^sha256:[0-9a-f]{64}$/;
  const TEXT_ENCODER = new TextEncoder();
  const TREE_CARD_WIDTH = 240;
  const TREE_CARD_HEIGHT = 108;
  const TREE_HGAP = 28;
  const TREE_VGAP = 72;

  function isObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function isInt(value) {
    return typeof value === "number" && Number.isInteger(value);
  }

  function clone(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function emptyIndex() {
    const now = new Date().toISOString();
    return {
      schema: SCHEMA,
      revision: 0,
      meta: {
        title: "",
        description: "",
        createdAt: now,
        updatedAt: now,
      },
      people: [],
      relationships: [],
      events: [],
      sources: [],
      dossiers: [],
      media: [],
      research: [],
      searches: [],
    };
  }

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, (char) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[char]));
  }

  function polishPlural(count, one, few, many) {
    const n = Math.abs(Number(count) || 0);
    if (n === 1) return one;
    const mod10 = n % 10;
    const mod100 = n % 100;
    if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return few;
    return many;
  }

  function stringList(value) {
    if (value === null || value === undefined) return [];
    if (typeof value === "string") {
      return value.split(",").map((item) => item.trim()).filter(Boolean);
    }
    if (Array.isArray(value)) return value.map((item) => String(item));
    throw new Error("expected a list of strings");
  }

  function normalizeDate(value) {
    if (value === null || value === undefined) return null;
    if (typeof value === "string") value = { text: value };
    if (!isObject(value)) throw new Error("date must be an object or a string");
    const out = clone(value);
    out.text = String(out.text == null ? "" : out.text);
    for (const field of ["year", "month", "day"]) {
      if (out[field] === undefined || out[field] === null || out[field] === "") {
        out[field] = null;
      }
    }
    out.qualifier = out.qualifier || "unknown";
    if (
      !out.text &&
      out.year === null &&
      out.month === null &&
      out.day === null
    ) {
      return null;
    }
    return out;
  }

  function normalizeEvent(value) {
    if (value === null || value === undefined) return null;
    if (typeof value === "string") value = { date: value };
    if (!isObject(value)) throw new Error("event must be an object");
    const out = clone(value);
    out.date = normalizeDate(out.date);
    out.place = String(out.place == null ? "" : out.place);
    out.note = String(out.note == null ? "" : out.note);
    if (!out.date && !out.place && !out.note) return null;
    return out;
  }

  function normalizeEventRecord(value) {
    if (!isObject(value)) throw new Error("event record must be an object");
    const out = clone(value);
    out.id = String(out.id == null ? "" : out.id);
    out.personId = String(out.personId == null ? "" : out.personId);
    out.type = out.type || "other";
    out.date = normalizeDate(out.date);
    for (const field of ["title", "description", "place"]) {
      out[field] = String(out[field] == null ? "" : out[field]);
    }
    out.sources = stringList(out.sources);
    out.confidence = out.confidence || "unknown";
    return out;
  }

  function normalizePerson(value) {
    if (!isObject(value)) throw new Error("person must be an object");
    const out = clone(value);
    out.id = String(out.id == null ? "" : out.id);
    out.displayName = String(out.displayName == null ? "" : out.displayName);
    out.altNames = stringList(out.altNames);
    out.sex = out.sex || "U";
    out.birth = normalizeEvent(out.birth);
    out.death = normalizeEvent(out.death);
    out.burial = normalizeEvent(out.burial);
    out.occupations = stringList(out.occupations);
    out.notes = String(out.notes == null ? "" : out.notes);
    out.sources = stringList(out.sources);
    out.confidence = out.confidence || "unknown";
    return out;
  }

  function normalizeRelationship(value) {
    if (!isObject(value)) throw new Error("relationship must be an object");
    const out = clone(value);
    out.id = String(out.id == null ? "" : out.id);
    out.type = out.type;
    out.confidence = out.confidence || "unknown";
    out.notes = String(out.notes == null ? "" : out.notes);
    out.sources = stringList(out.sources);
    if (out.type === "parent-child") {
      out.parent = String(out.parent == null ? "" : out.parent);
      out.child = String(out.child == null ? "" : out.child);
      out.qualifier = out.qualifier || "unknown";
    } else if (out.type === "spouse") {
      out.personA = String(out.personA == null ? "" : out.personA);
      out.personB = String(out.personB == null ? "" : out.personB);
      out.status = out.status || "unknown";
    }
    return out;
  }

  function normalizeSource(value) {
    if (!isObject(value)) throw new Error("source must be an object");
    const out = clone(value);
    out.id = String(out.id == null ? "" : out.id);
    for (const field of [
      "title",
      "author",
      "publication",
      "date",
      "url",
      "citation",
      "accessed",
      "notes",
      "provider",
      "externalId",
      "canonicalUrl",
      "sourceType",
      "linkStatus",
      "linkCheckedAt",
    ]) {
      out[field] = String(out[field] == null ? "" : out[field]);
    }
    out.linkStatus = out.linkStatus || "unknown";
    if (out.reviewIntervalDays === undefined || out.reviewIntervalDays === null || out.reviewIntervalDays === "") {
      out.reviewIntervalDays = 0;
    } else if (typeof out.reviewIntervalDays === "string" && /^\d+$/.test(out.reviewIntervalDays.trim())) {
      out.reviewIntervalDays = Number(out.reviewIntervalDays.trim());
    }
    return out;
  }

  function normalizeDossier(value) {
    if (!isObject(value)) throw new Error("dossier must be an object");
    const out = clone(value);
    out.id = String(out.id == null ? "" : out.id);
    out.kind = out.kind || "other";
    out.title = String(out.title == null ? "" : out.title);
    out.subjectIds = stringList(out.subjectIds);
    out.file = String(out.file == null ? "" : out.file);
    out.sources = stringList(out.sources);
    out.tags = stringList(out.tags);
    out.confidence = out.confidence || "unknown";
    out.privacy = out.privacy || "private";
    out.contentHash = String(out.contentHash == null ? "" : out.contentHash);
    out.sizeBytes = out.sizeBytes == null ? 0 : out.sizeBytes;
    out.createdAt = String(out.createdAt == null ? "" : out.createdAt);
    out.updatedAt = String(out.updatedAt == null ? "" : out.updatedAt);
    return out;
  }

  function normalizeMedia(value) {
    if (!isObject(value)) throw new Error("media must be an object");
    const out = clone(value);
    for (const field of ["id", "dossierId", "personId", "sourceId", "title", "file", "description", "contentType", "contentHash", "createdAt", "updatedAt"]) {
      out[field] = String(out[field] == null ? "" : out[field]);
    }
    out.kind = out.kind || "other";
    out.privacy = out.privacy || "private";
    out.role = out.role || "attachment";
    for (const field of ["capturedAt", "capturedUrl", "captureMethod", "captureNote", "extractedText"]) {
      out[field] = String(out[field] == null ? "" : out[field]);
    }
    out.sizeBytes = out.sizeBytes == null ? 0 : out.sizeBytes;
    return out;
  }

  function normalizeResearch(value) {
    if (!isObject(value)) throw new Error("research must be an object");
    const out = clone(value);
    for (const field of ["id", "question", "hypothesis", "status", "notes", "confidence", "createdAt", "updatedAt"]) {
      out[field] = String(out[field] == null ? "" : out[field]);
    }
    out.status = out.status || "open";
    out.confidence = out.confidence || "unknown";
    out.subjectIds = stringList(out.subjectIds);
    out.sources = stringList(out.sources);
    out.dossierIds = stringList(out.dossierIds);
    return out;
  }

  function searchStringList(value) {
    if (value === null || value === undefined) return [];
    let items;
    if (typeof value === "string") items = value.split(",");
    else if (Array.isArray(value)) items = value.map((item) => String(item));
    else throw new Error("expected a list of strings");
    const result = [];
    const seen = new Set();
    for (const item of items) {
      const cleaned = item.trim();
      if (!cleaned || seen.has(cleaned)) continue;
      seen.add(cleaned);
      result.push(cleaned);
    }
    return result;
  }

  function canonicalSearchFilterValue(value) {
    if (typeof value === "string") return foldSearchText(value);
    if (Array.isArray(value)) return value.map(canonicalSearchFilterValue);
    if (isObject(value)) {
      const out = {};
      for (const key of Object.keys(value).sort()) {
        out[key] = canonicalSearchFilterValue(value[key]);
      }
      return out;
    }
    return value;
  }

  function canonicalSearchYear(value) {
    if (value === null || value === undefined || value === "") return null;
    if (typeof value === "string" && /^-?\d+$/.test(value.trim())) {
      return Number(value.trim());
    }
    return value;
  }

  function searchKeyPayload(search) {
    const query = isObject(search.query) ? search.query : {};
    const names = [...new Set(
      searchStringList(query.names).map(foldSearchText).filter(Boolean)
    )].sort();
    const places = [...new Set(
      searchStringList(query.places).map(foldSearchText).filter(Boolean)
    )].sort();
    return {
      v: 1,
      provider: foldSearchText(search.provider),
      collection: foldSearchText(search.collection),
      raw: foldSearchText(query.raw),
      names,
      places,
      dateFrom: canonicalSearchYear(query.dateFrom),
      dateTo: canonicalSearchYear(query.dateTo),
      filters: canonicalSearchFilterValue(isObject(query.filters) ? query.filters : {}),
    };
  }

  function stableJson(value) {
    if (value === null || typeof value !== "object") {
      return JSON.stringify(value === undefined ? null : value);
    }
    if (Array.isArray(value)) {
      return `[${value.map(stableJson).join(",")}]`;
    }
    const keys = Object.keys(value).sort();
    return `{${keys.map((key) => `${JSON.stringify(key)}:${stableJson(value[key])}`).join(",")}}`;
  }

  function computeSearchKey(search) {
    return sha256TextSync(stableJson(searchKeyPayload(search)));
  }

  function normalizeSearch(value) {
    if (!isObject(value)) throw new Error("search must be an object");
    const out = clone(value);
    out.id = String(out.id == null ? "" : out.id);
    out.provider = foldSearchText(out.provider);
    out.collection = foldSearchText(out.collection);
    out.scope = out.scope || "person";
    for (const field of ["subjectIds", "researchIds", "sourceIds", "dossierIds"]) {
      out[field] = searchStringList(out[field]);
    }
    const queryValue = out.query == null ? {} : out.query;
    if (!isObject(queryValue)) throw new Error("search query must be an object");
    const query = clone(queryValue);
    query.raw = String(query.raw == null ? "" : query.raw);
    query.names = searchStringList(query.names);
    query.places = searchStringList(query.places);
    query.dateFrom = canonicalSearchYear(query.dateFrom);
    query.dateTo = canonicalSearchYear(query.dateTo);
    const filters = query.filters == null ? {} : query.filters;
    if (!isObject(filters)) throw new Error("search query.filters must be an object");
    query.filters = clone(filters);
    out.query = query;
    for (const field of [
      "performedAt",
      "performedBy",
      "outcome",
      "blockedReason",
      "resultSummary",
      "coverageNote",
      "reviewAfter",
      "retryOf",
      "notes",
    ]) {
      out[field] = String(out[field] == null ? "" : out[field]);
    }
    if (!out.performedBy) out.performedBy = "unknown";
    out.queryKey = computeSearchKey(out);
    return out;
  }

  function normalizeIndex(raw) {
    if (!isObject(raw)) throw new Error("index must be an object");
    if (raw.schema !== SCHEMA) {
      throw new Error(`unsupported schema ${raw.schema === undefined ? "(missing)" : JSON.stringify(raw.schema)}; expected ${SCHEMA}`);
    }
    const out = clone(raw);
    out.schema = SCHEMA;
    out.revision = out.revision === undefined || out.revision === null ? 0 : out.revision;
    if (out.meta === undefined || out.meta === null) out.meta = {};
    else if (!isObject(out.meta)) throw new Error("meta must be an object");
    for (const field of ["title", "description", "createdAt", "updatedAt"]) {
      if (out.meta[field] === undefined || out.meta[field] === null) out.meta[field] = "";
    }
    const normalizers = {
      people: normalizePerson,
      relationships: normalizeRelationship,
      events: normalizeEventRecord,
      sources: normalizeSource,
      dossiers: normalizeDossier,
      media: normalizeMedia,
      research: normalizeResearch,
      searches: normalizeSearch,
    };
    for (const [key, normalizer] of Object.entries(normalizers)) {
      const value = out[key];
      if (value === undefined || value === null) out[key] = [];
      else if (!Array.isArray(value)) throw new Error(`${key} must be a list`);
      else out[key] = value.map(normalizer);
    }
    return out;
  }

  const DATE_MONTH_WORDS = {
    stycznia: 1,
    styczeń: 1,
    lutego: 2,
    luty: 2,
    marca: 3,
    marzec: 3,
    kwietnia: 4,
    kwiecień: 4,
    maja: 5,
    maj: 5,
    czerwca: 6,
    czerwiec: 6,
    lipca: 7,
    lipiec: 7,
    sierpnia: 8,
    sierpień: 8,
    września: 9,
    wrzesień: 9,
    października: 10,
    październik: 10,
    listopada: 11,
    listopad: 11,
    grudnia: 12,
    grudzień: 12,
    january: 1,
    jan: 1,
    february: 2,
    feb: 2,
    march: 3,
    mar: 3,
    april: 4,
    apr: 4,
    may: 5,
    june: 6,
    jun: 6,
    july: 7,
    jul: 7,
    august: 8,
    aug: 8,
    september: 9,
    sept: 9,
    sep: 9,
    october: 10,
    oct: 10,
    november: 11,
    nov: 11,
    december: 12,
    dec: 12,
  };
  const DATE_MONTH_PATTERN = Object.keys(DATE_MONTH_WORDS)
    .sort((a, b) => b.length - a.length)
    .join("|");
  const DATE_TEXT_PATTERN = new RegExp(
    `(?:^|[^0-9])(\\d{1,2})\\s+(${DATE_MONTH_PATTERN})(?:\\s+(\\d{1,4}))?(?![0-9])`,
    "i"
  );

  function parseDateText(value) {
    const text = String(value == null ? "" : value);
    const parsed = { year: null, month: null, day: null };
    if (!text.trim()) return parsed;
    const monthMatch = DATE_TEXT_PATTERN.exec(text);
    if (monthMatch) {
      parsed.day = Number(monthMatch[1]);
      parsed.month = DATE_MONTH_WORDS[monthMatch[2].toLowerCase()] || null;
      if (monthMatch[3]) parsed.year = Number(monthMatch[3]);
      return parsed;
    }
    const isoMatch = /(?:^|[^0-9])(\d{4})-(\d{1,2})-(\d{1,2})(?![0-9])/.exec(text);
    if (isoMatch) {
      return { year: Number(isoMatch[1]), month: Number(isoMatch[2]), day: Number(isoMatch[3]) };
    }
    const yearMatch = /\b(1\d{3}|2\d{3})\b/.exec(text);
    if (yearMatch) parsed.year = Number(yearMatch[1]);
    return parsed;
  }

  function dateYear(date) {
    if (!isObject(date)) return null;
    if (isInt(date.year)) return date.year;
    return parseDateText(date.text).year;
  }

  function dateYearBounds(date) {
    const year = dateYear(date);
    if (year === null) return null;
    if (date.qualifier === "before") return { min: null, max: year - 1 };
    if (date.qualifier === "after") return { min: year + 1, max: null };
    return { min: year, max: year };
  }

  function checkLifeChronology(person, label, errors) {
    const birthDate = person.birth && isObject(person.birth) && isObject(person.birth.date) ? person.birth.date : null;
    const deathDate = person.death && isObject(person.death) && isObject(person.death.date) ? person.death.date : null;
    if (!birthDate || !deathDate) return;
    const birth = dateYearBounds(birthDate);
    const death = dateYearBounds(deathDate);
    if (birth && death && birth.min !== null && death.max !== null && birth.min > death.max) {
      errors.push(`${label}: death date must not precede birth date`);
    }
  }

  function checkDate(date, label, errors) {
    if (date === null || date === undefined) return;
    if (!isObject(date)) {
      errors.push(`${label}: expected an object`);
      return;
    }
    if (typeof date.text !== "string") errors.push(`${label}.text: expected a string`);
    if (!DATE_QUALIFIER.has(date.qualifier)) {
      errors.push(`${label}.qualifier: expected one of ${[...DATE_QUALIFIER].join(", ")}`);
    }
    let typesOk = true;
    for (const field of ["year", "month", "day"]) {
      const value = date[field];
      if (value === null || value === undefined) continue;
      if (!isInt(value)) {
        errors.push(`${label}.${field}: expected an integer or null`);
        typesOk = false;
      }
    }
    if (!typesOk) return;
    const { year, month, day } = date;
    if (year === null && (month !== null || day !== null)) {
      errors.push(`${label}: month/day require a year`);
    }
    if (day !== null && month === null) errors.push(`${label}: day requires a month`);
    if (year !== null && (year < 1 || year > 2200)) {
      errors.push(`${label}.year: expected 1..2200`);
    }
    if (month !== null && (month < 1 || month > 12)) {
      errors.push(`${label}.month: expected 1..12`);
    }
    if (day !== null && (day < 1 || day > 31)) {
      errors.push(`${label}.day: expected 1..31`);
    }
    if (year && month && day) {
      const dateObject = new Date(Date.UTC(year, month - 1, day));
      if (
        dateObject.getUTCFullYear() !== year ||
        dateObject.getUTCMonth() !== month - 1 ||
        dateObject.getUTCDate() !== day
      ) {
        errors.push(`${label}: invalid calendar date`);
      }
    }
    if (typeof date.text === "string" && month == null && day == null) {
      const parsed = parseDateText(date.text);
      if (parsed.month !== null) {
        const textYear = year == null ? parsed.year : year;
        if (textYear == null) {
          errors.push(`${label}: month/day require a year`);
        } else if (textYear < 1 || textYear > 2200) {
          errors.push(`${label}.year: expected 1..2200`);
        } else {
          const textDate = new Date(Date.UTC(textYear, parsed.month - 1, parsed.day));
          if (
            textDate.getUTCFullYear() !== textYear ||
            textDate.getUTCMonth() !== parsed.month - 1 ||
            textDate.getUTCDate() !== parsed.day
          ) {
            errors.push(`${label}: invalid calendar date`);
          }
        }
      }
    }
    if (!date.text && year === null && month === null && day === null) {
      errors.push(`${label}: empty date object`);
    }
  }

  function checkLifeEvent(value, label, errors) {
    if (value === null || value === undefined) return;
    if (!isObject(value)) {
      errors.push(`${label}: expected an object or null`);
      return;
    }
    checkDate(value.date, `${label}.date`, errors);
    if (typeof value.place !== "string") errors.push(`${label}.place: expected a string`);
    if (typeof value.note !== "string") errors.push(`${label}.note: expected a string`);
  }

  function checkSources(item, label, sourceIds, errors) {
    if (!Array.isArray(item.sources)) {
      errors.push(`${label}: sources must be a list`);
      return;
    }
    item.sources.forEach((sourceId, index) => {
      if (typeof sourceId !== "string") {
        errors.push(`${label}.sources[${index}]: expected a string`);
      } else if (!sourceIds.has(sourceId)) {
        errors.push(`${label}: unknown source ${JSON.stringify(sourceId)}`);
      }
    });
  }

  function checkIsoTimestamp(value, label, errors) {
    if (typeof value !== "string") {
      errors.push(`${label}: expected a string`);
      return;
    }
    const text = value.trim();
    if (!text) return;
    const pattern = /^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})?)?$/;
    if (!pattern.test(text) || Number.isNaN(Date.parse(text))) {
      errors.push(`${label}: expected ISO date or timestamp`);
    }
  }

  function checkReviewDate(value, label, errors) {
    if (typeof value !== "string") {
      errors.push(`${label}: expected a string`);
      return;
    }
    if (!value) return;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) {
      errors.push(`${label}: expected YYYY-MM-DD`);
      return;
    }
    const [year, month, day] = value.split("-").map(Number);
    const parsed = new Date(Date.UTC(year, month - 1, day));
    if (
      parsed.getUTCFullYear() !== year ||
      parsed.getUTCMonth() !== month - 1 ||
      parsed.getUTCDate() !== day
    ) {
      errors.push(`${label}: invalid calendar date`);
    }
  }

  function checkId(value, kind, label, seen, errors) {
    if (typeof value !== "string" || !ID_PATTERNS[kind].test(value)) {
      errors.push(`${label}: invalid ${kind} id ${JSON.stringify(value)}`);
      return;
    }
    if (seen.has(value)) errors.push(`${label}: duplicate id ${JSON.stringify(value)}`);
    seen.add(value);
  }

  /**
   * Validate a normalized index plus optional dossier contents and hashes.
   *
   * files: Map<path, text>
   * hashes: Map<path, "sha256:..."> (entries with null mean "not checked")
   */
  function validateIndex(index, files, hashes) {
    const fileMap = files instanceof Map ? files : new Map();
    const hashMap = hashes instanceof Map ? hashes : new Map();
    const errors = [];
    const warnings = [];
    if (!isObject(index)) return { ok: false, errors: ["index must be an object"], warnings: [] };
    if (index.schema !== SCHEMA) errors.push(`schema: expected ${JSON.stringify(SCHEMA)}`);
    if (!isInt(index.revision) || index.revision < 0) {
      errors.push("revision: expected a non-negative integer");
    }
    if (!isObject(index.meta)) {
      errors.push("meta: expected an object");
    } else {
      for (const field of ["title", "description", "createdAt", "updatedAt"]) {
        if (typeof index.meta[field] !== "string") {
          errors.push(`meta.${field}: expected a string`);
        }
      }
    }
    const collections = {};
    for (const key of ["people", "relationships", "events", "sources", "dossiers", "media", "research", "searches"]) {
      if (!Array.isArray(index[key])) {
        errors.push(`${key}: expected a list`);
        collections[key] = [];
      } else {
        collections[key] = index[key];
      }
    }
    const people = collections.people.filter(isObject);
    const sources = collections.sources.filter(isObject);
    const relationships = collections.relationships.filter(isObject);
    const events = collections.events.filter(isObject);
    const dossiers = collections.dossiers.filter(isObject);
    const media = collections.media.filter(isObject);
    const research = collections.research.filter(isObject);
    const searches = collections.searches.filter(isObject);
    for (const [key, collection] of Object.entries(collections)) {
      collection.forEach((item, position) => {
        if (!isObject(item)) errors.push(`${key}[${position}]: expected an object`);
      });
    }

    const pids = new Set();
    const sids = new Set();
    const rids = new Set();
    const eids = new Set();
    const dids = new Set();
    const mids = new Set();
    const qids = new Set();
    const wids = new Set();
    for (const item of people) checkId(item.id, "person", "person", pids, errors);
    for (const item of relationships) checkId(item.id, "relationship", "relationship", rids, errors);
    for (const item of events) checkId(item.id, "event", "event", eids, errors);
    for (const item of sources) checkId(item.id, "source", "source", sids, errors);
    for (const item of dossiers) checkId(item.id, "dossier", "dossier", dids, errors);
    for (const item of media) checkId(item.id, "media", "media", mids, errors);
    for (const item of research) checkId(item.id, "research", "research", qids, errors);
    for (const item of searches) checkId(item.id, "search", "search", wids, errors);

    for (const source of sources) {
      const label = `source ${source.id}`;
      if (typeof source.title !== "string" || !source.title.trim()) {
        errors.push(`${label}.title: must not be empty`);
      }
      for (const field of ["author", "publication", "date", "url", "citation", "accessed", "notes", "provider", "externalId", "canonicalUrl", "sourceType", "linkCheckedAt"]) {
        if (typeof source[field] !== "string") errors.push(`${label}.${field}: expected a string`);
      }
      if (!LINK_STATUSES.has(source.linkStatus)) {
        errors.push(`${label}.linkStatus: expected one of ${[...LINK_STATUSES].join(", ")}`);
      }
      if (typeof source.linkCheckedAt === "string") {
        checkReviewDate(source.linkCheckedAt, `${label}.linkCheckedAt`, errors);
      }
      if (!isInt(source.reviewIntervalDays) || source.reviewIntervalDays < 0 || source.reviewIntervalDays > 3650) {
        errors.push(`${label}.reviewIntervalDays: expected an integer from 0 to 3650`);
      }
    }

    for (const person of people) {
      const label = `person ${person.id}`;
      if (typeof person.displayName !== "string" || !person.displayName.trim()) {
        errors.push(`${label}.displayName: must not be empty`);
      }
      if (!Array.isArray(person.altNames)) errors.push(`${label}.altNames: expected a list of strings`);
      if (!SEX.has(person.sex)) errors.push(`${label}.sex: expected one of ${[...SEX].join(", ")}`);
      if (!CONFIDENCE.has(person.confidence)) {
        errors.push(`${label}.confidence: expected one of ${[...CONFIDENCE].join(", ")}`);
      }
      checkLifeEvent(person.birth, `${label}.birth`, errors);
      checkLifeEvent(person.death, `${label}.death`, errors);
      checkLifeEvent(person.burial, `${label}.burial`, errors);
      checkLifeChronology(person, label, errors);
      if (!Array.isArray(person.occupations)) errors.push(`${label}.occupations: expected a list of strings`);
      if (typeof person.notes !== "string") errors.push(`${label}.notes: expected a string`);
      checkSources(person, label, sids, errors);
    }

    const parentPairs = new Set();
    const spousePairs = new Set();
    for (const relationship of relationships) {
      const label = `relationship ${relationship.id}`;
      if (!CONFIDENCE.has(relationship.confidence)) {
        errors.push(`${label}.confidence: expected one of ${[...CONFIDENCE].join(", ")}`);
      }
      if (typeof relationship.notes !== "string") errors.push(`${label}.notes: expected a string`);
      checkSources(relationship, label, sids, errors);
      if (relationship.type === "parent-child") {
        const parent = relationship.parent;
        const child = relationship.child;
        if (!pids.has(parent)) errors.push(`${label}: unknown parent ${JSON.stringify(parent)}`);
        if (!pids.has(child)) errors.push(`${label}: unknown child ${JSON.stringify(child)}`);
        if (parent === child) errors.push(`${label}: a person cannot be their own parent`);
        if (!PARENT_QUALIFIER.has(relationship.qualifier)) {
          errors.push(`${label}.qualifier: expected one of ${[...PARENT_QUALIFIER].join(", ")}`);
        }
        const pair = `${parent}>${child}`;
        if (parentPairs.has(pair)) errors.push(`${label}: duplicate parent-child relationship`);
        parentPairs.add(pair);
      } else if (relationship.type === "spouse") {
        const personA = relationship.personA;
        const personB = relationship.personB;
        if (!pids.has(personA)) errors.push(`${label}: unknown personA ${JSON.stringify(personA)}`);
        if (!pids.has(personB)) errors.push(`${label}: unknown personB ${JSON.stringify(personB)}`);
        if (personA === personB) errors.push(`${label}: a person cannot be their own spouse`);
        if (!SPOUSE_STATUS.has(relationship.status)) {
          errors.push(`${label}.status: expected one of ${[...SPOUSE_STATUS].join(", ")}`);
        }
        const pair = [personA, personB].sort().join("<->");
        if (spousePairs.has(pair)) errors.push(`${label}: duplicate spouse relationship`);
        spousePairs.add(pair);
      } else {
        errors.push(`${label}.type: expected 'parent-child' or 'spouse'`);
      }
    }

    const adjacency = new Map();
    for (const relationship of relationships) {
      if (relationship.type !== "parent-child") continue;
      if (!pids.has(relationship.parent) || !pids.has(relationship.child)) continue;
      if (!adjacency.has(relationship.parent)) adjacency.set(relationship.parent, []);
      adjacency.get(relationship.parent).push(relationship.child);
    }
    const visiting = new Set();
    const visited = new Set();
    function visit(personId) {
      if (visited.has(personId)) return;
      visiting.add(personId);
      for (const child of adjacency.get(personId) || []) {
        if (visiting.has(child)) {
          errors.push(`parent-child cycle involving ${JSON.stringify(child)}`);
        } else if (!visited.has(child)) {
          visit(child);
        }
      }
      visiting.delete(personId);
      visited.add(personId);
    }
    for (const personId of pids) {
      if (!visited.has(personId)) visit(personId);
    }

    for (const event of events) {
      const label = `event ${event.id}`;
      if (typeof event.personId !== "string" || !event.personId) {
        errors.push(`${label}.personId: must not be empty`);
      } else if (!pids.has(event.personId)) {
        errors.push(`${label}: unknown person ${JSON.stringify(event.personId)}`);
      }
      if (!EVENT_TYPES.has(event.type)) {
        errors.push(`${label}.type: expected one of ${[...EVENT_TYPES].join(", ")}`);
      }
      checkDate(event.date, `${label}.date`, errors);
      for (const field of ["title", "description", "place"]) {
        if (typeof event[field] !== "string") errors.push(`${label}.${field}: expected a string`);
      }
      if (!CONFIDENCE.has(event.confidence)) {
        errors.push(`${label}.confidence: expected one of ${[...CONFIDENCE].join(", ")}`);
      }
      checkSources(event, label, sids, errors);
    }

    for (const dossier of dossiers) {
      const label = `dossier ${dossier.id}`;
      if (!DOSSIER_KINDS.has(dossier.kind)) {
        errors.push(`${label}.kind: expected one of ${[...DOSSIER_KINDS].join(", ")}`);
      }
      if (typeof dossier.title !== "string" || !dossier.title.trim()) {
        errors.push(`${label}.title: must not be empty`);
      }
      if (!Array.isArray(dossier.subjectIds)) errors.push(`${label}.subjectIds: expected a list of strings`);
      else {
        for (const subjectId of dossier.subjectIds) {
          if (typeof subjectId !== "string") errors.push(`${label}.subjectIds: expected strings`);
          else if (!pids.has(subjectId)) errors.push(`${label}: unknown subject ${JSON.stringify(subjectId)}`);
        }
      }
      const expectedFile = `dossiers/${dossier.id}.md`;
      if (dossier.file !== expectedFile) {
        errors.push(`${label}.file: expected ${JSON.stringify(expectedFile)}`);
      }
      checkSources(dossier, label, sids, errors);
      if (!Array.isArray(dossier.tags)) errors.push(`${label}.tags: expected a list of strings`);
      if (!CONFIDENCE.has(dossier.confidence)) {
        errors.push(`${label}.confidence: expected one of ${[...CONFIDENCE].join(", ")}`);
      }
      if (!PRIVACY.has(dossier.privacy)) {
        errors.push(`${label}.privacy: expected one of ${[...PRIVACY].join(", ")}`);
      }
      if (Object.prototype.hasOwnProperty.call(dossier, "content")) {
        errors.push(`${label}: inline content is not allowed in variant B`);
      }
      if (typeof dossier.contentHash !== "string" || !HASH_RE.test(dossier.contentHash)) {
        errors.push(`${label}.contentHash: expected sha256:<64 hex characters>`);
      }
      if (!isInt(dossier.sizeBytes) || dossier.sizeBytes < 0) {
        errors.push(`${label}.sizeBytes: expected a non-negative integer`);
      }
      if (typeof dossier.createdAt !== "string") errors.push(`${label}.createdAt: expected a string`);
      if (typeof dossier.updatedAt !== "string") errors.push(`${label}.updatedAt: expected a string`);
    }

    for (const item of searches) {
      const label = `search ${item.id}`;
      if (typeof item.provider !== "string" || !item.provider.trim()) {
        errors.push(`${label}.provider: must not be empty`);
      }
      if (typeof item.collection !== "string") {
        errors.push(`${label}.collection: expected a string`);
      }
      if (!SEARCH_SCOPES.has(item.scope)) {
        errors.push(`${label}.scope: expected one of ${[...SEARCH_SCOPES].join(", ")}`);
      }
      if (typeof item.performedAt !== "string" || !item.performedAt.trim()) {
        errors.push(`${label}.performedAt: must not be empty`);
      }
      if (!SEARCH_PERFORMED_BY.has(item.performedBy)) {
        errors.push(`${label}.performedBy: expected one of ${[...SEARCH_PERFORMED_BY].join(", ")}`);
      }
      if (!SEARCH_OUTCOMES.has(item.outcome)) {
        errors.push(`${label}.outcome: expected one of ${[...SEARCH_OUTCOMES].join(", ")}`);
      }
      for (const field of ["blockedReason", "resultSummary", "coverageNote", "notes"]) {
        if (typeof item[field] !== "string") errors.push(`${label}.${field}: expected a string`);
      }
      if (typeof item.reviewAfter !== "string") {
        errors.push(`${label}.reviewAfter: expected a string`);
      } else {
        checkReviewDate(item.reviewAfter, `${label}.reviewAfter`, errors);
      }
      for (const [field, ids, kind] of [
        ["subjectIds", pids, "person"],
        ["sourceIds", sids, "source"],
        ["dossierIds", dids, "dossier"],
        ["researchIds", qids, "research"],
      ]) {
        if (!Array.isArray(item[field])) {
          errors.push(`${label}.${field}: expected a list of strings`);
          continue;
        }
        for (const value of item[field]) {
          if (typeof value !== "string") errors.push(`${label}.${field}: expected strings`);
          else if (!ids.has(value)) errors.push(`${label}: unknown ${kind} ${JSON.stringify(value)}`);
        }
      }
      if (typeof item.retryOf !== "string") {
        errors.push(`${label}.retryOf: expected a string`);
      } else if (item.retryOf) {
        if (item.retryOf === item.id) {
          errors.push(`${label}.retryOf: a search cannot retry itself`);
        } else if (!wids.has(item.retryOf)) {
          errors.push(`${label}.retryOf: unknown search ${JSON.stringify(item.retryOf)}`);
        }
      }
      const query = item.query;
      if (!isObject(query)) {
        errors.push(`${label}.query: expected an object`);
      } else {
        if (typeof query.raw !== "string") errors.push(`${label}.query.raw: expected a string`);
        for (const field of ["names", "places"]) {
          if (!Array.isArray(query[field])) {
            errors.push(`${label}.query.${field}: expected a list of strings`);
            continue;
          }
          query[field].forEach((value, index) => {
            if (typeof value !== "string") {
              errors.push(`${label}.query.${field}[${index}]: expected a string`);
            }
          });
        }
        for (const field of ["dateFrom", "dateTo"]) {
          const value = query[field];
          if (value !== null && value !== undefined && !isInt(value)) {
            errors.push(`${label}.query.${field}: expected an integer or null`);
          }
        }
        if (isInt(query.dateFrom) && isInt(query.dateTo) && query.dateFrom > query.dateTo) {
          errors.push(`${label}.query: dateFrom must not exceed dateTo`);
        }
        if (!isObject(query.filters)) {
          errors.push(`${label}.query.filters: expected an object`);
        }
      }
      if (typeof item.queryKey !== "string" || !HASH_RE.test(item.queryKey)) {
        errors.push(`${label}.queryKey: expected sha256:<64 hex characters>`);
      } else if (item.queryKey !== computeSearchKey(item)) {
        errors.push(`${label}.queryKey: does not match canonical query`);
      }
    }

    for (const item of media) {
      const label = `media ${item.id}`;
      if (typeof item.title !== "string" || !item.title.trim()) errors.push(`${label}.title: must not be empty`);
      if (!MEDIA_KINDS.has(item.kind)) errors.push(`${label}.kind: expected one of ${[...MEDIA_KINDS].join(", ")}`);
      if (!PRIVACY.has(item.privacy)) errors.push(`${label}.privacy: expected one of ${[...PRIVACY].join(", ")}`);
      if (!MEDIA_ROLES.has(item.role)) errors.push(`${label}.role: expected one of ${[...MEDIA_ROLES].join(", ")}`);
      for (const field of ["capturedUrl", "captureNote", "extractedText"]) {
        if (typeof item[field] !== "string") errors.push(`${label}.${field}: expected a string`);
      }
      if (typeof item.capturedAt !== "string") {
        errors.push(`${label}.capturedAt: expected a string`);
      } else {
        checkIsoTimestamp(item.capturedAt, `${label}.capturedAt`, errors);
      }
      if (typeof item.captureMethod !== "string") {
        errors.push(`${label}.captureMethod: expected a string`);
      } else if (item.captureMethod && !CAPTURE_METHODS.has(item.captureMethod)) {
        errors.push(`${label}.captureMethod: expected one of ${[...CAPTURE_METHODS].join(", ")}`);
      }
      if (item.role === "source_snapshot") {
        if (!item.sourceId) errors.push(`${label}.sourceId: a source snapshot requires a source`);
        if (!String(item.capturedAt || "").trim()) errors.push(`${label}.capturedAt: a source snapshot requires capture date`);
        if (!String(item.captureMethod || "").trim()) errors.push(`${label}.captureMethod: a source snapshot requires capture method`);
      }
      for (const [field, ids] of [["dossierId", dids], ["personId", pids], ["sourceId", sids]]) {
        const value = item[field];
        if (typeof value !== "string") errors.push(`${label}.${field}: expected a string`);
        else if (value && !ids.has(value)) errors.push(`${label}: unknown ${field} ${JSON.stringify(value)}`);
      }
      const expectedPrefix = `media/${item.id}/`;
      if (typeof item.file !== "string" || !item.file.startsWith(expectedPrefix) || item.file.slice(expectedPrefix.length).includes("/")) {
        errors.push(`${label}.file: expected media/<id>/<filename>`);
      }
      if (typeof item.file === "string" && !fileMap.has(item.file)) {
        errors.push(`${label}: missing media file ${item.file}`);
      }
      if (typeof item.contentHash !== "string" || !HASH_RE.test(item.contentHash)) {
        errors.push(`${label}.contentHash: expected sha256:<64 hex characters>`);
      }
      if (!isInt(item.sizeBytes) || item.sizeBytes < 0) errors.push(`${label}.sizeBytes: expected a non-negative integer`);
      if (typeof item.contentType !== "string") errors.push(`${label}.contentType: expected a string`);
      if (typeof item.createdAt !== "string") errors.push(`${label}.createdAt: expected a string`);
      if (typeof item.updatedAt !== "string") errors.push(`${label}.updatedAt: expected a string`);
      const computed = hashMap.get(item.file);
      if (computed && computed !== item.contentHash) {
        warnings.push(`${label}: contentHash does not match media file`);
      }
    }

    for (const item of research) {
      const label = `research ${item.id}`;
      if (typeof item.question !== "string" || !item.question.trim()) errors.push(`${label}.question: must not be empty`);
      if (!RESEARCH_STATUS.has(item.status)) errors.push(`${label}.status: expected one of ${[...RESEARCH_STATUS].join(", ")}`);
      for (const field of ["hypothesis", "notes"]) {
        if (typeof item[field] !== "string") errors.push(`${label}.${field}: expected a string`);
      }
      if (!CONFIDENCE.has(item.confidence)) errors.push(`${label}.confidence: expected one of ${[...CONFIDENCE].join(", ")}`);
      checkSources(item, label, sids, errors);
      for (const [field, ids, kind] of [["subjectIds", pids, "person"], ["dossierIds", dids, "dossier"]]) {
        if (!Array.isArray(item[field])) {
          errors.push(`${label}.${field}: expected a list of strings`);
          continue;
        }
        for (const value of item[field]) {
          if (typeof value !== "string") errors.push(`${label}.${field}: expected strings`);
          else if (!ids.has(value)) errors.push(`${label}: unknown ${kind} ${JSON.stringify(value)}`);
        }
      }
      if (typeof item.createdAt !== "string") errors.push(`${label}.createdAt: expected a string`);
      if (typeof item.updatedAt !== "string") errors.push(`${label}.updatedAt: expected a string`);
    }

    const referencedFiles = new Set();
    for (const dossier of dossiers) {
      const expectedFile = `dossiers/${dossier.id}.md`;
      if (dossier.file !== expectedFile) continue;
      referencedFiles.add(expectedFile);
      if (!fileMap.has(expectedFile)) {
        errors.push(`${dossier.id}: missing dossier file ${expectedFile}`);
        continue;
      }
      const content = fileMap.get(expectedFile);
      const byteLength = TEXT_ENCODER.encode(content).length;
      if (dossier.sizeBytes !== byteLength) {
        warnings.push(`${dossier.id}: sizeBytes does not match file size`);
      }
      const computed = hashMap.get(expectedFile);
      if (computed && computed !== dossier.contentHash) {
        warnings.push(`${dossier.id}: contentHash does not match file content`);
      }
    }
    const referencedMedia = new Set();
    for (const item of media) {
      if (typeof item.file === "string") referencedMedia.add(item.file);
    }
    for (const path of fileMap.keys()) {
      if (path.startsWith("dossiers/") && path.endsWith(".md") && !referencedFiles.has(path)) {
        warnings.push(`orphan dossier file: ${path}`);
      }
      if (path.startsWith("media/") && !referencedMedia.has(path)) {
        warnings.push(`orphan media file: ${path}`);
      }
    }

    return { ok: errors.length === 0, errors, warnings };
  }

  function formatDate(date) {
    if (!date) return "?";
    if (date.text) return date.text;
    if (date.year !== null && date.year !== undefined) {
      const prefix =
        date.qualifier === "approx" ? "ok. " :
        date.qualifier === "before" ? "przed " :
        date.qualifier === "after" ? "po " : "";
      return prefix + date.year;
    }
    return "?";
  }

  function lifeDates(person) {
    return `ur. ${formatDate(person.birth && person.birth.date)} · zm. ${formatDate(person.death && person.death.date)}`;
  }

  function formatEventDate(date) {
    return formatDate(date);
  }

  function sortPeople(people) {
    return [...people].sort((a, b) =>
      String(a.displayName || "").localeCompare(String(b.displayName || ""), "pl")
    );
  }

  function defaultRootId(index) {
    if (!index.people.length) return null;
    const parented = new Set(
      index.relationships
        .filter((relationship) => relationship.type === "parent-child")
        .map((relationship) => relationship.child)
    );
    const roots = index.people.filter((person) => !parented.has(person.id));
    const namedRoots = roots.filter((person) => !/^NN\b/i.test(String(person.displayName || "").trim()));
    const namedAll = index.people.filter((person) => !/^NN\b/i.test(String(person.displayName || "").trim()));
    const pool = namedRoots.length ? namedRoots : (namedAll.length ? namedAll : roots);
    const children = new Map();
    for (const relationship of index.relationships) {
      if (relationship.type !== "parent-child") continue;
      if (!children.has(relationship.parent)) children.set(relationship.parent, []);
      children.get(relationship.parent).push(relationship.child);
    }
    function descendants(personId) {
      const seen = new Set([personId]);
      const queue = [personId];
      let count = 0;
      while (queue.length) {
        const current = queue.shift();
        for (const child of children.get(current) || []) {
          if (!seen.has(child)) {
            seen.add(child);
            count += 1;
            queue.push(child);
          }
        }
      }
      return count;
    }
    return [...pool].sort((a, b) => {
      const byDescendants = descendants(b.id) - descendants(a.id);
      if (byDescendants !== 0) return byDescendants;
      return String(a.displayName || "").localeCompare(String(b.displayName || ""), "pl");
    })[0].id;
  }

  function buildTree(index, rootId) {
    const children = new Map();
    for (const relationship of index.relationships) {
      if (relationship.type !== "parent-child") continue;
      if (!children.has(relationship.parent)) children.set(relationship.parent, new Set());
      children.get(relationship.parent).add(relationship.child);
    }
    const people = new Map(index.people.map((person) => [person.id, person]));
    const visited = new Set();
    function build(id) {
      if (visited.has(id)) return null;
      visited.add(id);
      const childIds = [...(children.get(id) || [])].filter((childId) => people.has(childId));
      childIds.sort((a, b) => {
        const pa = people.get(a);
        const pb = people.get(b);
        return (
          ((pa.birth && pa.birth.date && pa.birth.date.year) || 9999) -
          ((pb.birth && pb.birth.date && pb.birth.date.year) || 9999) ||
          String(pa.displayName || "").localeCompare(String(pb.displayName || ""), "pl")
        );
      });
      return {
        id,
        children: childIds.map(build).filter(Boolean),
      };
    }
    const root = people.has(rootId) ? build(rootId) : null;
    return root;
  }

  function layoutTree(index, rootId) {
    if (!rootId) return null;
    const root = buildTree(index, rootId);
    if (!root) return null;
    function measure(node) {
      const childrenWidth = node.children.reduce((sum, child) => sum + measure(child), 0);
      const gaps = Math.max(0, node.children.length - 1) * TREE_HGAP;
      node.width = Math.max(TREE_CARD_WIDTH, childrenWidth + gaps);
      return node.width;
    }
    function place(node, centerX, y) {
      node.cx = centerX;
      node.y = y;
      if (!node.children.length) return;
      const total = node.children.reduce((sum, child) => sum + child.width, 0) +
        (node.children.length - 1) * TREE_HGAP;
      let cursor = centerX - total / 2;
      for (const child of node.children) {
        place(child, cursor + child.width / 2, y + TREE_CARD_HEIGHT + TREE_VGAP);
        cursor += child.width + TREE_HGAP;
      }
    }
    measure(root);
    place(root, 30 + root.width / 2, 30);
    const nodes = [];
    let maxY = 0;
    function collect(node) {
      nodes.push(node);
      maxY = Math.max(maxY, node.y + TREE_CARD_HEIGHT);
      node.children.forEach(collect);
    }
    collect(root);
    const width = root.width + 60;
    const height = maxY + 30;
    const paths = [];
    for (const node of nodes) {
      if (!node.children.length) continue;
      const barY = node.y + TREE_CARD_HEIGHT + TREE_VGAP / 2;
      paths.push(`M ${node.cx} ${node.y + TREE_CARD_HEIGHT} L ${node.cx} ${barY}`);
      if (node.children.length > 1) {
        paths.push(
          `M ${node.children[0].cx} ${barY} L ${node.children[node.children.length - 1].cx} ${barY}`
        );
      }
      for (const child of node.children) {
        paths.push(`M ${child.cx} ${barY} L ${child.cx} ${child.y}`);
      }
    }
    return { width, height, nodes, paths };
  }

  function foldSearchText(value) {
    return String(value == null ? "" : value)
      .toLowerCase()
      .replace(/ł/g, "l")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function searchPeople(index, query) {
    const tokens = foldSearchText(query).split(/\s+/).filter(Boolean);
    const people = sortPeople(index.people);
    if (!tokens.length) return people;
    return people.filter((person) => {
      const places = [];
      for (const field of ["birth", "death", "burial"]) {
        const event = person[field];
        if (event) places.push(String(event.place || ""));
      }
      const haystack = foldSearchText([
        person.displayName,
        ...(person.altNames || []),
        ...(person.occupations || []),
        person.notes || "",
        ...places,
      ].join(" "));
      return tokens.every((token) => haystack.includes(token));
    });
  }

  function searchDossiers(index, files, query) {
    const tokens = foldSearchText(query).split(/\s+/).filter(Boolean);
    const dossiers = [...index.dossiers].sort((a, b) =>
      String(a.title || "").localeCompare(String(b.title || ""), "pl")
    );
    if (!tokens.length) return dossiers.map((metadata) => ({ ...metadata, snippet: "" }));
    const result = [];
    for (const metadata of dossiers) {
      const content = files.has(metadata.file) ? files.get(metadata.file) : "";
      const haystack = foldSearchText([metadata.title, ...(metadata.tags || []), content].join(" "));
      if (!tokens.every((token) => haystack.includes(token))) continue;
      const lower = foldSearchText(content);
      const positions = tokens.map((token) => lower.indexOf(token)).filter((position) => position >= 0);
      const position = positions.length ? Math.min(...positions) : 0;
      const start = Math.max(0, position - 80);
      const end = Math.min(content.length, position + 160);
      result.push({ ...metadata, snippet: content.slice(start, end).replace(/\s+/g, " ").trim() });
    }
    return result;
  }

  function buildSnapshotSearchIndex(index) {
    const lower = (value) => foldSearchText(value);
    const sourceTitles = new Map(
      (index.sources || []).map((source) => [String(source.id || ""), String(source.title || "")])
    );
    return (index.media || [])
      .filter((media) => isObject(media) && media.role === "source_snapshot")
      .map((media) => {
        const sourceTitle = sourceTitles.get(String(media.sourceId || "")) || "";
        const extractedText = String(media.extractedText || "");
        return {
          item: media,
          sourceTitle,
          extractedText,
          haystack: lower([
            media.title,
            sourceTitle,
            media.captureNote,
            extractedText,
            media.contentType,
            media.file,
          ].join(" ")),
        };
      });
  }

  function snapshotResult(entry, tokens) {
    const media = entry.item;
    const text = entry.extractedText;
    let snippet = "";
    if (tokens.length) {
      const lowered = foldSearchText(text);
      const positions = tokens
        .map((token) => lowered.indexOf(token))
        .filter((position) => position >= 0);
      const position = positions.length ? Math.min(...positions) : 0;
      const start = Math.max(0, position - 80);
      const end = Math.min(text.length, position + 160);
      snippet = text.slice(start, end).replace(/\s+/g, " ").trim();
    }
    return {
      id: media.id || "",
      sourceId: media.sourceId || "",
      sourceTitle: entry.sourceTitle,
      dossierId: media.dossierId || "",
      title: media.title || "",
      kind: media.kind || "",
      contentType: media.contentType || "",
      capturedAt: media.capturedAt || "",
      textLength: text.length,
      snippet,
    };
  }

  function searchSnapshots(index, query, sourceId = null, dossierId = null) {
    const tokens = foldSearchText(query).split(/\s+/).filter(Boolean);
    return buildSnapshotSearchIndex(index)
      .filter((entry) => {
        const media = entry.item;
        if (sourceId !== null && media.sourceId !== sourceId) return false;
        if (dossierId !== null && media.dossierId !== dossierId) return false;
        return !tokens.length || tokens.every((token) => entry.haystack.includes(token));
      })
      .map((entry) => snapshotResult(entry, tokens));
  }

  function buildSearchIndex(index, files) {
    const lower = (value) => foldSearchText(value);
    const people = sortPeople(index.people).map((person) => {
      const places = [];
      for (const field of ["birth", "death", "burial"]) {
        const event = person[field];
        if (event) places.push(String(event.place || ""));
      }
      return {
        item: person,
        haystack: lower([
          person.displayName,
          ...(person.altNames || []),
          ...(person.occupations || []),
          person.notes || "",
          ...places,
        ].join(" ")),
      };
    });
    const events = (index.events || []).map((event) => {
      const date = event.date || {};
      return {
        item: event,
        haystack: lower([event.type, event.title, event.description, event.place, date.text].join(" ")),
      };
    });
    const sources = [...(index.sources || [])]
      .sort((a, b) => String(a.title || "").localeCompare(String(b.title || ""), "pl"))
      .map((source) => ({
        item: source,
        haystack: lower([
          source.title, source.author, source.publication, source.date,
          source.url, source.citation, source.accessed, source.notes,
        ].join(" ")),
      }));
    const dossiers = [...(index.dossiers || [])]
      .sort((a, b) => String(a.title || "").localeCompare(String(b.title || ""), "pl"))
      .map((metadata) => {
        const content = files.has(metadata.file) ? files.get(metadata.file) : "";
        return {
          item: metadata,
          content,
          haystack: lower([metadata.title, ...(metadata.tags || []), content].join(" ")),
        };
      });
    const research = [...(index.research || [])].map((item) => ({
      item,
      haystack: lower([item.question, item.hypothesis, item.notes].join(" ")),
    }));
    return { people, events, sources, dossiers, research, snapshots: buildSnapshotSearchIndex(index) };
  }

  function searchAll(index, files, query, prepared) {
    const tokens = foldSearchText(query).split(/\s+/).filter(Boolean);
    const cache = prepared || buildSearchIndex(index, files);
    const matches = (entry) => !tokens.length || tokens.every((token) => entry.haystack.includes(token));
    const people = cache.people.filter(matches).map((entry) => entry.item);
    const events = cache.events.filter(matches).map((entry) => entry.item);
    const sources = cache.sources.filter(matches).map((entry) => entry.item);
    const dossiers = [];
    for (const entry of cache.dossiers) {
      if (!matches(entry)) continue;
      if (!tokens.length) {
        dossiers.push({ ...entry.item, snippet: "" });
        continue;
      }
      const content = entry.content;
      const lowerContent = foldSearchText(content);
      const positions = tokens.map((token) => lowerContent.indexOf(token)).filter((position) => position >= 0);
      const position = positions.length ? Math.min(...positions) : 0;
      const start = Math.max(0, position - 80);
      const end = Math.min(content.length, position + 160);
      dossiers.push({ ...entry.item, snippet: content.slice(start, end).replace(/\s+/g, " ").trim() });
    }
    const research = cache.research.filter(matches).map((entry) => entry.item);
    const snapshots = cache.snapshots.filter(matches).map((entry) => snapshotResult(entry, tokens));
    return { query, people, events, sources, dossiers, research, snapshots };
  }

  function todayIso() {
    return new Date().toISOString().slice(0, 10);
  }

  function isFreshSearch(item, today = todayIso()) {
    const reviewAfter = String(item.reviewAfter || "");
    return !reviewAfter || reviewAfter >= today;
  }

  function findFreshSearchDuplicates(index, candidate, excludeId = null, today = todayIso()) {
    const normalized = normalizeSearch(candidate);
    const candidateSubjects = new Set(normalized.subjectIds || []);
    return (index.searches || []).filter((item) => {
      if (!isObject(item) || item.queryKey !== normalized.queryKey) return false;
      if (excludeId && item.id === excludeId) return false;
      if (!isFreshSearch(item, today)) return false;
      const existingSubjects = new Set(item.subjectIds || []);
      if (candidateSubjects.size === existingSubjects.size &&
          [...candidateSubjects].every((value) => existingSubjects.has(value))) {
        return true;
      }
      return candidateSubjects.size > 0 && existingSubjects.size > 0 &&
        [...candidateSubjects].every((value) => existingSubjects.has(value));
    });
  }

  function searchCoverage(index, personId = null) {
    const today = todayIso();
    const rows = new Map();
    const counts = new Map();
    (index.searches || []).forEach((item, order) => {
      if (!isObject(item)) return;
      for (const subject of item.subjectIds || []) {
        if (personId && subject !== personId) continue;
        const key = `${subject}\u0000${item.provider || ""}`;
        counts.set(key, (counts.get(key) || 0) + 1);
        const previous = rows.get(key);
        const currentPerformed = String(item.performedAt || "");
        const previousPerformed = previous ? String(previous.lastPerformedAt || "") : "";
        if (!previous || currentPerformed > previousPerformed ||
            (currentPerformed === previousPerformed && order > previous._order)) {
          rows.set(key, {
            personId: subject,
            provider: item.provider || "",
            lastSearchId: item.id || "",
            lastPerformedAt: item.performedAt || "",
            lastOutcome: item.outcome || "",
            reviewAfter: item.reviewAfter || "",
            stale: Boolean(item.reviewAfter && String(item.reviewAfter) < today),
            _order: order,
          });
        }
      }
    });
    return [...rows.entries()].sort((a, b) => a[0].localeCompare(b[0])).map(([key, row]) => {
      const { _order, ...rest } = row;
      return { ...rest, searchCount: counts.get(key) || 0 };
    });
  }

  function isValidIsoDay(value) {
    if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
    const parsed = new Date(value + "T00:00:00Z");
    return !Number.isNaN(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value;
  }

  function shiftIsoDay(value, days) {
    if (!isValidIsoDay(value)) throw new Error("today must be YYYY-MM-DD");
    const parsed = new Date(value + "T00:00:00Z");
    parsed.setUTCDate(parsed.getUTCDate() + days);
    return parsed.toISOString().slice(0, 10);
  }

  function snapshotTokens(text) {
    return String(text || "").toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];
  }

  function uniqueLimited(tokens, limit = MAX_CHANGED_WORDS) {
    const seen = new Set();
    const result = [];
    for (const token of tokens) {
      if (seen.has(token)) continue;
      seen.add(token);
      result.push(token);
      if (result.length >= limit) break;
    }
    return result;
  }

  function compareSnapshotTexts(left, right) {
    const leftText = String(left || "");
    const rightText = String(right || "");
    const result = {
      comparable: Boolean(leftText.trim()) && Boolean(rightText.trim()),
      changed: leftText !== rightText,
      status: "unavailable",
      leftTextLength: leftText.length,
      rightTextLength: rightText.length,
      addedWordCount: 0,
      removedWordCount: 0,
      addedWords: [],
      removedWords: [],
      addedText: "",
      removedText: "",
    };
    if (!result.comparable) {
      result.changed = false;
      return result;
    }
    if (!result.changed) {
      result.status = "unchanged";
      return result;
    }
    const leftTokens = snapshotTokens(leftText);
    const rightTokens = snapshotTokens(rightText);
    const leftCounts = new Map();
    const rightCounts = new Map();
    for (const token of leftTokens) leftCounts.set(token, (leftCounts.get(token) || 0) + 1);
    for (const token of rightTokens) rightCounts.set(token, (rightCounts.get(token) || 0) + 1);
    const common = new Map();
    for (const [token, count] of leftCounts) {
      const matched = Math.min(count, rightCounts.get(token) || 0);
      if (matched) common.set(token, matched);
    }
    const remaining = new Map(common);
    const added = [];
    for (const token of rightTokens) {
      const count = remaining.get(token) || 0;
      if (count > 0) remaining.set(token, count - 1);
      else added.push(token);
    }
    const remainingLeft = new Map(common);
    const removed = [];
    for (const token of leftTokens) {
      const count = remainingLeft.get(token) || 0;
      if (count > 0) remainingLeft.set(token, count - 1);
      else removed.push(token);
    }
    const addedWords = uniqueLimited(added);
    const removedWords = uniqueLimited(removed);
    return {
      ...result,
      status: "changed",
      addedWordCount: added.length,
      removedWordCount: removed.length,
      addedWords,
      removedWords,
      addedText: addedWords.join(" "),
      removedText: removedWords.join(" "),
    };
  }

  function snapshotTimeline(index, sourceId) {
    const source = (index.sources || []).find((item) => isObject(item) && item.id === sourceId);
    if (!source) throw new Error("source not found: " + sourceId);
    const ordered = (index.media || [])
      .map((media, order) => ({ media, order }))
      .filter(({ media }) =>
        isObject(media) && media.role === "source_snapshot" && media.sourceId === sourceId
      )
      .sort((left, right) =>
        String(left.media.capturedAt || "").localeCompare(String(right.media.capturedAt || "")) ||
        left.order - right.order
      );
    const snapshots = ordered.map(({ media }) => ({
      id: media.id || "",
      title: media.title || "",
      capturedAt: media.capturedAt || "",
      captureMethod: media.captureMethod || "",
      contentType: media.contentType || "",
      textLength: String(media.extractedText || "").length,
    }));
    const comparisons = [];
    for (let position = 1; position < ordered.length; position += 1) {
      const left = ordered[position - 1].media;
      const right = ordered[position].media;
      comparisons.push({
        fromId: left.id || "",
        toId: right.id || "",
        fromCapturedAt: left.capturedAt || "",
        toCapturedAt: right.capturedAt || "",
        ...compareSnapshotTexts(left.extractedText || "", right.extractedText || ""),
      });
    }
    return {
      sourceId,
      sourceTitle: source.title || "",
      snapshots,
      comparisons,
      latestChange: comparisons.length ? comparisons[comparisons.length - 1] : null,
      changedSinceLastSnapshot: Boolean(comparisons.length && comparisons[comparisons.length - 1].changed),
    };
  }

  function compareSnapshots(index, leftId, rightId) {
    const byId = new Map((index.media || []).map((media) => [String(media.id || ""), media]));
    const left = byId.get(leftId);
    const right = byId.get(rightId);
    if (!left || !right || left.role !== "source_snapshot" || right.role !== "source_snapshot") {
      throw new Error("media not available for that snapshot");
    }
    return {
      leftId,
      rightId,
      leftCapturedAt: left.capturedAt || "",
      rightCapturedAt: right.capturedAt || "",
      ...compareSnapshotTexts(left.extractedText || "", right.extractedText || ""),
    };
  }

  function linkReview(index, today = null) {
    const todayText = today == null ? todayIso() : String(today);
    const cutoff = shiftIsoDay(todayText, -LINK_REVIEW_MAX_AGE_DAYS);
    const snapshots = new Map();
    (index.media || []).forEach((media, order) => {
      if (!isObject(media) || media.role !== "source_snapshot") return;
      const sourceId = String(media.sourceId || "");
      if (!sourceId) return;
      if (!snapshots.has(sourceId)) snapshots.set(sourceId, []);
      snapshots.get(sourceId).push({ media, order });
    });
    const rows = [];
    for (const source of index.sources || []) {
      if (!isObject(source)) continue;
      const url = String(source.url || source.canonicalUrl || "").trim();
      if (!url) continue;
      const linkStatus = source.linkStatus || "unknown";
      const linkCheckedAt = String(source.linkCheckedAt || "").trim();
      const checkedValid = isValidIsoDay(linkCheckedAt);
      const mediaItems = (snapshots.get(String(source.id || "")) || [])
        .sort((left, right) =>
          String(left.media.capturedAt || "").localeCompare(String(right.media.capturedAt || "")) ||
          left.order - right.order
        )
        .map((entry) => entry.media);
      const snapshotCount = mediaItems.length;
      const latestSnapshotAt = mediaItems.reduce(
        (latest, item) => {
          const value = String(item.capturedAt || "");
          return value > latest ? value : latest;
        },
        "",
      );
      let textChanged = false;
      if (mediaItems.length >= 2) {
        textChanged = Boolean(compareSnapshotTexts(
          mediaItems[mediaItems.length - 2].extractedText || "",
          mediaItems[mediaItems.length - 1].extractedText || "",
        ).changed);
      }
      const sourceInterval = Number(source.reviewIntervalDays) || 0;
      const intervalDays = sourceInterval > 0 ? sourceInterval : LINK_REVIEW_MAX_AGE_DAYS;
      const rowCutoff = shiftIsoDay(todayText, -intervalDays);
      const unchecked = !checkedValid || linkStatus === "unknown";
      const stale = checkedValid && linkCheckedAt < rowCutoff;
      const deadOrChanged = linkStatus === "dead" || linkStatus === "changed";
      const snapshotDay = String(latestSnapshotAt || "").slice(0, 10);
      const snapshotStale = isValidIsoDay(snapshotDay) && snapshotDay < rowCutoff;
      const singleSnapshot = snapshotCount === 1;
      rows.push({
        sourceId: source.id || "",
        title: source.title || "",
        url,
        linkStatus,
        linkCheckedAt,
        reviewIntervalDays: intervalDays,
        reviewCutoff: rowCutoff,
        unchecked,
        stale,
        deadOrChanged,
        textChanged,
        snapshotCount,
        latestSnapshotAt,
        snapshotStale,
        singleSnapshot,
        missingSnapshot: snapshotCount === 0,
        needsAttention: unchecked || stale || deadOrChanged || textChanged || snapshotStale,
      });
    }
    const count = (predicate) => rows.filter(predicate).length;
    return {
      today: todayText,
      cutoff,
      maxAgeDays: LINK_REVIEW_MAX_AGE_DAYS,
      counts: {
        withUrl: rows.length,
        unknown: count((row) => row.linkStatus === "unknown"),
        alive: count((row) => row.linkStatus === "alive"),
        dead: count((row) => row.linkStatus === "dead"),
        changed: count((row) => row.linkStatus === "changed"),
        unchecked: count((row) => row.unchecked),
        stale: count((row) => row.stale),
        deadOrChanged: count((row) => row.deadOrChanged),
        textChanged: count((row) => row.textChanged),
        snapshotStale: count((row) => row.snapshotStale),
        singleSnapshot: count((row) => row.singleSnapshot),
        withSnapshot: count((row) => row.snapshotCount > 0),
        withoutSnapshot: count((row) => row.missingSnapshot),
        needsAttention: count((row) => row.needsAttention),
      },
      sources: rows,
    };
  }

  function findSourceDuplicates(index, candidate, excludeId = null) {
    const normalized = normalizeSource(candidate);
    const provider = foldSearchText(normalized.provider);
    const externalId = String(normalized.externalId || "").trim();
    const urlKey = String(normalized.canonicalUrl || normalized.url || "").trim();
    const titleKey = [
      foldSearchText(normalized.title),
      foldSearchText(normalized.author),
      foldSearchText(normalized.date),
    ].join("\u001f");
    const matches = [];
    const seen = new Set();
    const add = (item) => {
      if (item.id && !seen.has(item.id)) {
        seen.add(item.id);
        matches.push(item);
      }
    };
    const sources = index.sources || [];
    if (provider && externalId) {
      for (const item of sources) {
        if (item.id === excludeId) continue;
        if (foldSearchText(item.provider) === provider &&
            String(item.externalId || "").trim() === externalId) add(item);
      }
    }
    if (urlKey) {
      for (const item of sources) {
        if (item.id === excludeId) continue;
        if (String(item.canonicalUrl || item.url || "").trim() === urlKey) add(item);
      }
    }
    if (titleKey.split("\u001f")[0]) {
      for (const item of sources) {
        if (item.id === excludeId) continue;
        const currentKey = [
          foldSearchText(item.title),
          foldSearchText(item.author),
          foldSearchText(item.date),
        ].join("\u001f");
        if (currentKey === titleKey) add(item);
      }
    }
    return matches;
  }

  function safeUrl(url) {
    const value = String(url || "").trim();
    return /^(https?:\/\/|mailto:)/i.test(value) ? value : "";
  }

  function inlineMarkdown(text) {
    let value = escapeHtml(text);
    value = value.replace(/`([^`]+)`/g, "<code>$1</code>");
    value = value.replace(
      /\[\[(s_[A-Za-z0-9_-]+)\]\]/g,
      '<span class="citation" data-source-id="$1">[$1]</span>'
    );
    value = value.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (match, label, url) => {
      if (!/^(https?:\/\/|mailto:)/i.test(url)) return label;
      return `<a href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`;
    });
    value = value.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    value = value.replace(/(^|[^*])\*([^*]+)\*/g, "$1<em>$2</em>");
    return value;
  }

  function splitTableRow(line) {
    let value = line.trim();
    if (value.startsWith("|")) value = value.slice(1);
    if (value.endsWith("|")) value = value.slice(0, -1);
    return value.split("|").map((cell) => cell.trim());
  }

  function isTableSeparator(line) {
    return /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(line);
  }

  function renderMarkdown(markdown) {
    const lines = String(markdown == null ? "" : markdown).replace(/\r\n?/g, "\n").split("\n");
    const html = [];
    let paragraph = [];
    let listType = null;
    let listItems = [];
    function flushParagraph() {
      if (paragraph.length) {
        html.push(`<p>${inlineMarkdown(paragraph.join(" "))}</p>`);
        paragraph = [];
      }
    }
    function flushList() {
      if (listType) {
        html.push(
          `<${listType}>${listItems.map((item) => `<li>${inlineMarkdown(item)}</li>`).join("")}</${listType}>`
        );
        listType = null;
        listItems = [];
      }
    }
    let index = 0;
    while (index < lines.length) {
      const line = lines[index];
      const trimmed = line.trim();
      if (trimmed.startsWith("```")) {
        flushParagraph();
        flushList();
        index += 1;
        const code = [];
        while (index < lines.length && !lines[index].trim().startsWith("```")) {
          code.push(lines[index]);
          index += 1;
        }
        if (index < lines.length) index += 1;
        html.push(`<pre><code>${escapeHtml(code.join("\n"))}</code></pre>`);
        continue;
      }
      if (
        line.includes("|") &&
        index + 1 < lines.length &&
        isTableSeparator(lines[index + 1])
      ) {
        flushParagraph();
        flushList();
        const headers = splitTableRow(line);
        index += 2;
        const rows = [];
        while (index < lines.length && lines[index].includes("|") && !isTableSeparator(lines[index])) {
          const cells = splitTableRow(lines[index]);
          while (cells.length < headers.length) cells.push("");
          rows.push(cells.slice(0, headers.length));
          index += 1;
        }
        const head = headers.map((cell) => `<th>${inlineMarkdown(cell)}</th>`).join("");
        const body = rows
          .map((cells) => `<tr>${cells.map((cell) => `<td>${inlineMarkdown(cell)}</td>`).join("")}</tr>`)
          .join("");
        html.push(`<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`);
        continue;
      }
      if (!trimmed) {
        flushParagraph();
        flushList();
        index += 1;
        continue;
      }
      const heading = line.match(/^(#{1,6})\s+(.*)$/);
      if (heading) {
        flushParagraph();
        flushList();
        const level = heading[1].length;
        html.push(`<h${level}>${inlineMarkdown(heading[2])}</h${level}>`);
        index += 1;
        continue;
      }
      if (/^\s*([-*_])(?:\s*\1){2,}\s*$/.test(line)) {
        flushParagraph();
        flushList();
        html.push("<hr>");
        index += 1;
        continue;
      }
      const unordered = line.match(/^\s*[-*+]\s+(.*)$/);
      if (unordered) {
        flushParagraph();
        if (listType && listType !== "ul") flushList();
        listType = "ul";
        listItems.push(unordered[1]);
        index += 1;
        continue;
      }
      const ordered = line.match(/^\s*\d+[.)]\s+(.*)$/);
      if (ordered) {
        flushParagraph();
        if (listType && listType !== "ol") flushList();
        listType = "ol";
        listItems.push(ordered[1]);
        index += 1;
        continue;
      }
      const quote = line.match(/^\s*>\s?(.*)$/);
      if (quote) {
        flushParagraph();
        flushList();
        const quoted = [quote[1]];
        index += 1;
        while (index < lines.length) {
          const next = lines[index].match(/^\s*>\s?(.*)$/);
          if (!next) break;
          quoted.push(next[1]);
          index += 1;
        }
        html.push(`<blockquote><p>${inlineMarkdown(quoted.join(" "))}</p></blockquote>`);
        continue;
      }
      if (listType) flushList();
      paragraph.push(trimmed);
      index += 1;
    }
    flushParagraph();
    flushList();
    return html.join("\n");
  }

  function sha256TextSync(text) {
    const bytes = TEXT_ENCODER.encode(String(text));
    const bitLength = bytes.length * 8;
    const paddedLength = ((bytes.length + 9 + 63) >> 6) << 6;
    const padded = new Uint8Array(paddedLength);
    padded.set(bytes);
    padded[bytes.length] = 0x80;
    const view = new DataView(padded.buffer);
    view.setUint32(paddedLength - 8, Math.floor(bitLength / 0x100000000), false);
    view.setUint32(paddedLength - 4, bitLength >>> 0, false);
    const K = [
      0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
      0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
      0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
      0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
      0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
      0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
      0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
      0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
    ];
    const rotr = (value, bits) => (value >>> bits) | (value << (32 - bits));
    let h0 = 0x6a09e667;
    let h1 = 0xbb67ae85;
    let h2 = 0x3c6ef372;
    let h3 = 0xa54ff53a;
    let h4 = 0x510e527f;
    let h5 = 0x9b05688c;
    let h6 = 0x1f83d9ab;
    let h7 = 0x5be0cd19;
    const w = new Uint32Array(64);
    for (let offset = 0; offset < paddedLength; offset += 64) {
      for (let index = 0; index < 16; index += 1) {
        w[index] = view.getUint32(offset + index * 4, false);
      }
      for (let index = 16; index < 64; index += 1) {
        const s0 = rotr(w[index - 15], 7) ^ rotr(w[index - 15], 18) ^ (w[index - 15] >>> 3);
        const s1 = rotr(w[index - 2], 17) ^ rotr(w[index - 2], 19) ^ (w[index - 2] >>> 10);
        w[index] = (w[index - 16] + s0 + w[index - 7] + s1) >>> 0;
      }
      let a = h0, b = h1, c = h2, d = h3, e = h4, f = h5, g = h6, h = h7;
      for (let index = 0; index < 64; index += 1) {
        const s1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
        const ch = (e & f) ^ (~e & g);
        const temp1 = (h + s1 + ch + K[index] + w[index]) >>> 0;
        const s0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
        const maj = (a & b) ^ (a & c) ^ (b & c);
        const temp2 = (s0 + maj) >>> 0;
        h = g; g = f; f = e; e = (d + temp1) >>> 0;
        d = c; c = b; b = a; a = (temp1 + temp2) >>> 0;
      }
      h0 = (h0 + a) >>> 0;
      h1 = (h1 + b) >>> 0;
      h2 = (h2 + c) >>> 0;
      h3 = (h3 + d) >>> 0;
      h4 = (h4 + e) >>> 0;
      h5 = (h5 + f) >>> 0;
      h6 = (h6 + g) >>> 0;
      h7 = (h7 + h) >>> 0;
    }
    return "sha256:" + [h0, h1, h2, h3, h4, h5, h6, h7]
      .map((value) => value.toString(16).padStart(8, "0"))
      .join("");
  }

  async function sha256Hex(bytes) {
    if (!global.crypto || !global.crypto.subtle) {
      throw new Error("Web Crypto is not available");
    }
    const digest = await global.crypto.subtle.digest("SHA-256", bytes);
    return "sha256:" + [...new Uint8Array(digest)]
      .map((byte) => byte.toString(16).padStart(2, "0"))
      .join("");
  }

  function decodeUtf8(bytes) {
    return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  }

  function toUint8Array(input) {
    if (input instanceof Uint8Array) return input;
    if (input instanceof ArrayBuffer) return new Uint8Array(input);
    if (ArrayBuffer.isView(input)) {
      return new Uint8Array(input.buffer, input.byteOffset, input.byteLength);
    }
    throw new Error("expected an ArrayBuffer or Uint8Array");
  }

  async function inflateRaw(bytes) {
    if (typeof DecompressionStream === "undefined") {
      throw new Error("This browser does not support ZIP deflate decompression");
    }
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
    return new Uint8Array(await new Response(stream).arrayBuffer());
  }

  function validateZipPath(name) {
    if (!name || name.startsWith("/") || name.includes("\\") || /^[A-Za-z]:/.test(name)) {
      throw new Error(`unsafe ZIP entry: ${name}`);
    }
    const parts = name.split("/");
    if (parts.some((part) => part === ".." || part === ".")) {
      throw new Error(`unsafe ZIP entry: ${name}`);
    }
  }

  async function readZip(input) {
    const bytes = toUint8Array(input);
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    let eocd = -1;
    for (let offset = bytes.length - 22; offset >= Math.max(0, bytes.length - 65557); offset -= 1) {
      if (view.getUint32(offset, true) === 0x06054b50) {
        eocd = offset;
        break;
      }
    }
    if (eocd < 0) throw new Error("ZIP: end of central directory not found");
    const entryCount = view.getUint16(eocd + 10, true);
    const directorySize = view.getUint32(eocd + 12, true);
    const directoryOffset = view.getUint32(eocd + 16, true);
    if (
      entryCount === 0xffff ||
      directorySize === 0xffffffff ||
      directoryOffset === 0xffffffff
    ) {
      throw new Error("ZIP64 archives are not supported");
    }
    if (directoryOffset + directorySize > bytes.length) {
      throw new Error("ZIP: central directory is out of bounds");
    }
    const entries = new Map();
    let offset = directoryOffset;
    for (let entryIndex = 0; entryIndex < entryCount; entryIndex += 1) {
      if (view.getUint32(offset, true) !== 0x02014b50) {
        throw new Error("ZIP: invalid central directory entry");
      }
      const flags = view.getUint16(offset + 8, true);
      const method = view.getUint16(offset + 10, true);
      const compressedSize = view.getUint32(offset + 20, true);
      const uncompressedSize = view.getUint32(offset + 24, true);
      const nameLength = view.getUint16(offset + 28, true);
      const extraLength = view.getUint16(offset + 30, true);
      const commentLength = view.getUint16(offset + 32, true);
      const localOffset = view.getUint32(offset + 42, true);
      if (flags & 0x0001) throw new Error("ZIP: encrypted entries are not supported");
      if (
        compressedSize === 0xffffffff ||
        uncompressedSize === 0xffffffff ||
        localOffset === 0xffffffff
      ) {
        throw new Error("ZIP64 entries are not supported");
      }
      const nameBytes = bytes.subarray(offset + 46, offset + 46 + nameLength);
      const name = new TextDecoder("utf-8", { fatal: true }).decode(nameBytes);
      offset += 46 + nameLength + extraLength + commentLength;
      if (name.endsWith("/")) continue;
      validateZipPath(name);
      if (entries.has(name)) throw new Error(`ZIP: duplicate entry ${name}`);
      if (view.getUint32(localOffset, true) !== 0x04034b50) {
        throw new Error(`ZIP: invalid local header for ${name}`);
      }
      const localNameLength = view.getUint16(localOffset + 26, true);
      const localExtraLength = view.getUint16(localOffset + 28, true);
      const dataStart = localOffset + 30 + localNameLength + localExtraLength;
      const compressed = bytes.subarray(dataStart, dataStart + compressedSize);
      let data;
      if (method === 0) data = compressed.slice();
      else if (method === 8) data = await inflateRaw(compressed);
      else throw new Error(`ZIP: unsupported compression method ${method} for ${name}`);
      entries.set(name, data);
    }
    return entries;
  }

  let crcTable = null;

  function getCrcTable() {
    if (crcTable) return crcTable;
    crcTable = new Uint32Array(256);
    for (let byte = 0; byte < 256; byte += 1) {
      let value = byte;
      for (let bit = 0; bit < 8; bit += 1) {
        value = (value & 1) ? (0xedb88320 ^ (value >>> 1)) : (value >>> 1);
      }
      crcTable[byte] = value >>> 0;
    }
    return crcTable;
  }

  function crc32(bytes) {
    const table = getCrcTable();
    let crc = 0xffffffff;
    for (const byte of bytes) {
      crc = table[(crc ^ byte) & 0xff] ^ (crc >>> 8);
    }
    return (crc ^ 0xffffffff) >>> 0;
  }

  /**
   * Create a minimal stored ZIP. Used for the browser's in-memory export mode.
   * The archive is intentionally uncompressed and does not support ZIP64.
   */
  function writeZip(entries) {
    const source = entries instanceof Map ? entries : new Map(Object.entries(entries || {}));
    if (source.size > 0xffff) throw new Error("ZIP: too many entries");
    const now = new Date();
    const dosTime = ((now.getHours() & 0x1f) << 11) |
      ((now.getMinutes() & 0x3f) << 5) |
      ((Math.floor(now.getSeconds() / 2)) & 0x1f);
    const dosDate = (((now.getFullYear() - 1980) & 0x7f) << 9) |
      (((now.getMonth() + 1) & 0x0f) << 5) |
      (now.getDate() & 0x1f);
    const localParts = [];
    const centralParts = [];
    let offset = 0;
    for (const name of [...source.keys()].sort()) {
      const raw = source.get(name);
      const data = raw instanceof Uint8Array ? raw : new TextEncoder().encode(String(raw));
      if (data.length > 0xffffffff) throw new Error("ZIP: entry too large");
      const nameBytes = new TextEncoder().encode(name);
      if (nameBytes.length > 0xffff) throw new Error("ZIP: name too long");
      const checksum = crc32(data);
      const local = new Uint8Array(30 + nameBytes.length);
      const localView = new DataView(local.buffer);
      localView.setUint32(0, 0x04034b50, true);
      localView.setUint16(4, 20, true);
      localView.setUint16(6, 0x0800, true);
      localView.setUint16(8, 0, true);
      localView.setUint16(10, dosTime, true);
      localView.setUint16(12, dosDate, true);
      localView.setUint32(14, checksum, true);
      localView.setUint32(18, data.length, true);
      localView.setUint32(22, data.length, true);
      localView.setUint16(26, nameBytes.length, true);
      localView.setUint16(28, 0, true);
      local.set(nameBytes, 30);
      localParts.push(local, data);

      const central = new Uint8Array(46 + nameBytes.length);
      const centralView = new DataView(central.buffer);
      centralView.setUint32(0, 0x02014b50, true);
      centralView.setUint16(4, 20, true);
      centralView.setUint16(6, 20, true);
      centralView.setUint16(8, 0x0800, true);
      centralView.setUint16(10, 0, true);
      centralView.setUint16(12, dosTime, true);
      centralView.setUint16(14, dosDate, true);
      centralView.setUint32(16, checksum, true);
      centralView.setUint32(20, data.length, true);
      centralView.setUint32(24, data.length, true);
      centralView.setUint16(28, nameBytes.length, true);
      centralView.setUint16(30, 0, true);
      centralView.setUint16(32, 0, true);
      centralView.setUint16(34, 0, true);
      centralView.setUint16(36, 0, true);
      centralView.setUint32(38, 0, true);
      centralView.setUint32(42, offset, true);
      central.set(nameBytes, 46);
      centralParts.push(central);
      offset += local.length + data.length;
    }
    const centralDirectory = new Uint8Array(centralParts.reduce((sum, part) => sum + part.length, 0));
    let centralOffset = 0;
    for (const part of centralParts) {
      centralDirectory.set(part, centralOffset);
      centralOffset += part.length;
    }
    const end = new Uint8Array(22);
    const endView = new DataView(end.buffer);
    endView.setUint32(0, 0x06054b50, true);
    endView.setUint16(4, 0, true);
    endView.setUint16(6, 0, true);
    endView.setUint16(8, source.size, true);
    endView.setUint16(10, source.size, true);
    endView.setUint32(12, centralDirectory.length, true);
    endView.setUint32(16, offset, true);
    endView.setUint16(20, 0, true);
    return concatBytes([...localParts, centralDirectory, end]);
  }

  function concatBytes(parts) {
    const total = parts.reduce((sum, part) => sum + part.length, 0);
    const output = new Uint8Array(total);
    let offset = 0;
    for (const part of parts) {
      output.set(part, offset);
      offset += part.length;
    }
    return output;
  }

  function parseCsv(content) {
    if (typeof content !== "string" || !content.trim()) throw new Error("CSV content must not be empty");
    const text = content.charCodeAt(0) === 0xfeff ? content.slice(1) : content;
    let delimiter = ",";
    const firstLine = text.split(/\r?\n/, 1)[0] || "";
    let depth = 0;
    const counts = { ",": 0, ";": 0, "\t": 0 };
    for (const char of firstLine) {
      if (char === '"') depth = depth ? 0 : 1;
      else if (!depth && char in counts) counts[char] += 1;
    }
    delimiter = Object.entries(counts).sort((a, b) => b[1] - a[1])[0][0];
    const rows = [];
    const rowLines = [];
    const row = [];
    let field = "";
    let quoted = false;
    let line = 1;
    let rowStart = 1;
    const pushField = () => { row.push(field); field = ""; };
    const pushRow = () => {
      pushField();
      rowLines.push(rowStart);
      rows.push(row.splice(0, row.length));
    };
    for (let index = 0; index < text.length; index += 1) {
      const char = text[index];
      if (quoted) {
        if (char === '"') {
          if (text[index + 1] === '"') { field += '"'; index += 1; }
          else quoted = false;
        } else {
          field += char;
          if (char === "\n") line += 1;
        }
        continue;
      }
      if (char === '"' && field === "") quoted = true;
      else if (char === delimiter) pushField();
      else if (char === "\r" || char === "\n") {
        if (char === "\r" && text[index + 1] === "\n") index += 1;
        pushRow();
        line += 1;
        rowStart = line;
      } else field += char;
    }
    if (quoted) throw new Error("CSV has an unterminated quoted field");
    if (field !== "" || row.length) pushRow();
    if (!rows.length) throw new Error("CSV must have a header row");
    const headers = rows.shift().map((header) => header.trim());
    rowLines.shift();
    if (!headers.length || headers.every((header) => !header)) throw new Error("CSV must have a header row");
    const objects = [];
    for (let rowIndex = 0; rowIndex < rows.length; rowIndex += 1) {
      const values = rows[rowIndex];
      if (!values.some((value) => String(value).trim())) continue;
      const object = { _line: rowLines[rowIndex] };
      headers.forEach((header, index) => {
        if (header) object[header] = String(values[index] ?? "").trim();
      });
      objects.push(object);
    }
    return { headers, rows: objects, delimiter };
  }

  function splitCsvList(value) {
    return String(value || "").split(/[;|]/).map((part) => part.trim()).filter(Boolean);
  }

  function csvEvent(row, prefix) {
    const yearRaw = String(row[prefix + "Year"] || "").trim();
    let year = null;
    if (yearRaw) {
      if (!/^-?\d+$/.test(yearRaw)) throw new Error(`${prefix}Year must be an integer`);
      year = Number(yearRaw);
    }
    return {
      date: {
        text: String(row[prefix + "Date"] || "").trim(),
        year,
        qualifier: String(row[prefix + "Qualifier"] || "unknown").trim() || "unknown",
      },
      place: String(row[prefix + "Place"] || "").trim(),
    };
  }

  function csvRecord(kind, row) {
    const get = (key) => String(row[key] || "").trim();
    if (kind === "people") {
      const displayName = get("displayName") || [get("firstName"), get("lastName")].filter(Boolean).join(" ");
      const record = {
        displayName,
        altNames: splitCsvList(get("altNames")),
        sex: get("sex") || "U",
        birth: csvEvent(row, "birth"),
        death: csvEvent(row, "death"),
        burial: csvEvent(row, "burial"),
        occupations: splitCsvList(get("occupations")),
        notes: get("notes"),
        sources: splitCsvList(get("sources")),
      };
      if (get("id")) record.id = get("id");
      if (get("confidence")) record.confidence = get("confidence");
      return normalizePerson(record);
    }
    if (kind === "relationships") {
      const type = get("type");
      let record;
      if (type === "parent-child") {
        record = {
          type,
          parent: get("parent"),
          child: get("child"),
          qualifier: get("qualifier") || "unknown",
          confidence: get("confidence") || "unknown",
          notes: get("notes"),
          sources: splitCsvList(get("sources")),
        };
      } else if (type === "spouse") {
        record = {
          type,
          personA: get("personA"),
          personB: get("personB"),
          status: get("status") || "unknown",
          confidence: get("confidence") || "unknown",
          notes: get("notes"),
          sources: splitCsvList(get("sources")),
        };
      } else {
        throw new Error("relationship type must be parent-child or spouse");
      }
      if (get("id")) record.id = get("id");
      return normalizeRelationship(record);
    }
    if (kind === "sources") {
      const record = {};
      for (const field of ["title", "author", "publication", "date", "url", "citation", "accessed", "notes"]) {
        record[field] = get(field);
      }
      if (get("id")) record.id = get("id");
      return normalizeSource(record);
    }
    throw new Error("unsupported CSV kind: " + kind);
  }

  function gedcomDate(value) {
    const text = String(value || "").trim();
    const yearMatch = /\b(1[0-9]{3}|2[0-9]{3})\b/.exec(text);
    const year = yearMatch ? Number(yearMatch[1]) : null;
    const upper = text.toUpperCase();
    let qualifier = "unknown";
    if (upper.startsWith("ABT")) qualifier = "approx";
    else if (upper.startsWith("BEF")) qualifier = "before";
    else if (upper.startsWith("AFT")) qualifier = "after";
    else if (year !== null) qualifier = "exact";
    return { text, year, qualifier };
  }

  function parseGedcom(content) {
    if (typeof content !== "string" || !content.trim()) throw new Error("GEDCOM content must not be empty");
    const people = [];
    const families = [];
    let current = null;
    let eventName = null;
    for (const raw of content.split(/\r?\n/)) {
      if (!raw.trim()) continue;
      const match = /^\s*(\d+)\s+(?:(@[^@]+@)\s+)?([A-Za-z0-9_]+)(?:\s+(.*))?$/.exec(raw);
      if (!match) throw new Error("invalid GEDCOM line: " + raw);
      const level = Number(match[1]);
      const xref = match[2] || "";
      const tag = match[3];
      const value = String(match[4] || "").trim();
      if (level === 0) {
        eventName = null;
        current = null;
        if (xref && tag === "INDI") {
          current = { xref, names: [], sex: "U", birth: null, death: null, burial: null, notes: [] };
          people.push(current);
        } else if (xref && tag === "FAM") {
          current = { xref, husb: [], wife: [], chil: [] };
          families.push(current);
        }
        continue;
      }
      if (!current) continue;
      if (level === 1) {
        if (tag === "BIRT" || tag === "DEAT" || tag === "BURI") {
          eventName = { BIRT: "birth", DEAT: "death", BURI: "burial" }[tag];
        } else {
          eventName = null;
          if (tag === "NAME" && value) current.names.push(value);
          else if (tag === "SEX" && value) current.sex = ["M", "F", "X"].includes(value.toUpperCase()) ? value.toUpperCase() : "U";
          else if (tag === "HUSB" && value) current.husb.push(value);
          else if (tag === "WIFE" && value) current.wife.push(value);
          else if (tag === "CHIL" && value) current.chil.push(value);
          else if (tag === "NOTE" && value) current.notes.push(value);
        }
        continue;
      }
      if (level === 2 && eventName && (tag === "DATE" || tag === "PLAC")) {
        if (!current[eventName]) {
          current[eventName] = { date: { text: "", year: null, qualifier: "unknown" }, place: "" };
        }
        if (tag === "DATE") current[eventName].date = gedcomDate(value);
        else current[eventName].place = value;
      }
    }
    return { people, families };
  }

  function extractVaultFromEntries(entries) {
    const candidates = [...entries.keys()].filter(
      (path) => path === "family-vault.json" || path.endsWith("/family-vault.json")
    );
    if (candidates.length !== 1) {
      throw new Error("ZIP must contain exactly one family-vault.json");
    }
    const indexPath = candidates[0];
    const prefix = indexPath.slice(0, -"family-vault.json".length);
    if (prefix && !prefix.endsWith("/")) {
      throw new Error("family-vault.json must be at the archive root or inside one folder");
    }
    const indexText = decodeUtf8(entries.get(indexPath));
    const files = new Map();
    for (const [path, bytes] of entries) {
      if (path.startsWith(prefix + "dossiers/")) {
        const relative = path.slice(prefix.length);
        if (!relative.endsWith(".md")) continue;
        const text = decodeUtf8(bytes);
        files.set(relative, { text, bytes });
      } else if (path.startsWith(prefix + "media/")) {
        const relative = path.slice(prefix.length);
        files.set(relative, { text: "", bytes });
      }
    }
    const displayName = prefix
      ? prefix.replace(/\/$/, "").split("/").pop()
      : "ZIP vault";
    return { indexText, files, name: displayName };
  }

  function csvCell(value) {
    const text = String(value == null ? "" : value);
    return /[",\r\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
  }

  function csvLine(values) {
    return values.map(csvCell).join(",");
  }

  function exportCsv(index, kind) {
    if (!["people", "relationships", "sources"].includes(kind)) throw new Error("unsupported CSV kind: " + kind);
    const lines = [];
    const event = (prefix, value) => {
      const eventValue = isObject(value) ? value : {};
      const date = isObject(eventValue.date) ? eventValue.date : {};
      return [date.text || "", date.year == null ? "" : date.year, date.qualifier || "", eventValue.place || ""];
    };
    if (kind === "people") {
      lines.push(csvLine(["id", "displayName", "altNames", "sex", "birthDate", "birthYear", "birthQualifier", "birthPlace", "deathDate", "deathYear", "deathQualifier", "deathPlace", "burialDate", "burialYear", "burialQualifier", "burialPlace", "occupations", "notes", "sources", "confidence"]));
      for (const person of index.people || []) {
        lines.push(csvLine([
          person.id, person.displayName, (person.altNames || []).join(";"), person.sex,
          ...event("birth", person.birth), ...event("death", person.death), ...event("burial", person.burial),
          (person.occupations || []).join(";"), person.notes, (person.sources || []).join(";"), person.confidence,
        ]));
      }
    } else if (kind === "relationships") {
      lines.push(csvLine(["id", "type", "parent", "child", "personA", "personB", "qualifier", "status", "confidence", "notes", "sources"]));
      for (const item of index.relationships || []) {
        lines.push(csvLine([
          item.id, item.type, item.parent, item.child, item.personA, item.personB,
          item.qualifier, item.status, item.confidence, item.notes, (item.sources || []).join(";"),
        ]));
      }
    } else {
      lines.push(csvLine(["id", "title", "author", "publication", "date", "url", "citation", "accessed", "notes"]));
      for (const item of index.sources || []) {
        lines.push(csvLine([item.id, item.title, item.author, item.publication, item.date, item.url, item.citation, item.accessed, item.notes]));
      }
    }
    return lines.join("\n") + "\n";
  }

  function exportGedcom(index) {
    const people = index.people || [];
    const relationships = index.relationships || [];
    const xref = new Map(people.map((person, i) => [person.id, "@I" + (i + 1) + "@"]));
    const partner = new Map();
    for (const rel of relationships) {
      if (rel.type === "spouse" && rel.personA && rel.personB) {
        partner.set(rel.personA, rel.personB);
        partner.set(rel.personB, rel.personA);
      }
    }
    const families = new Map();
    const familyFor = (parents) => {
      const key = [...parents].sort().join("|");
      if (!families.has(key)) families.set(key, { parents: [...parents], children: [] });
      return families.get(key);
    };
    for (const rel of relationships) {
      if (rel.type === "spouse" && rel.personA && rel.personB) familyFor([rel.personA, rel.personB]);
    }
    for (const rel of relationships) {
      if (rel.type !== "parent-child" || !rel.parent || !rel.child) continue;
      const spouse = partner.get(rel.parent);
      const family = familyFor(spouse ? [rel.parent, spouse] : [rel.parent]);
      if (!family.children.includes(rel.child)) family.children.push(rel.child);
    }
    const lines = ["0 HEAD", "1 GEDC", "2 VERS 5.5.1", "1 CHAR UTF-8"];
    for (const person of people) {
      lines.push("0 " + xref.get(person.id) + " INDI");
      lines.push("1 NAME " + String(person.displayName || "").replace(/[\r\n]+/g, " "));
      if (["M", "F", "X"].includes(person.sex)) lines.push("1 SEX " + person.sex);
      for (const [tag, key] of [["BIRT", "birth"], ["DEAT", "death"], ["BURI", "burial"]]) {
        const eventValue = person[key];
        if (!isObject(eventValue)) continue;
        const date = isObject(eventValue.date) ? eventValue.date : {};
        const dateText = String(date.text || date.year || "");
        const place = String(eventValue.place || "");
        if (!dateText && !place) continue;
        lines.push("1 " + tag);
        if (dateText) lines.push("2 DATE " + dateText);
        if (place) lines.push("2 PLAC " + place);
      }
      const notes = String(person.notes || "").replace(/[\r\n]+/g, " ").trim();
      if (notes) lines.push("1 NOTE " + notes);
    }
    let familyNo = 1;
    for (const family of families.values()) {
      lines.push("0 @F" + familyNo + "@ FAM");
      familyNo += 1;
      const knownParents = family.parents.filter((id) => xref.has(id));
      const ordered = [...knownParents].sort((a, b) => {
        const pa = people.find((person) => person.id === a);
        const pb = people.find((person) => person.id === b);
        return (pa && pa.sex === "F" ? 1 : 0) - (pb && pb.sex === "F" ? 1 : 0);
      });
      for (const parent of ordered) {
        const person = people.find((item) => item.id === parent);
        lines.push("1 " + (person && person.sex === "F" ? "WIFE" : "HUSB") + " " + xref.get(parent));
      }
      for (const child of family.children) if (xref.has(child)) lines.push("1 CHIL " + xref.get(child));
    }
    lines.push("0 TRLR");
    return lines.join("\n") + "\n";
  }

  function decodeSnapshotBytes(bytes) {
    if (bytes.length >= 2 && bytes[0] === 0xfe && bytes[1] === 0xff) {
      return new TextDecoder("utf-16be").decode(bytes.subarray(2));
    }
    if (bytes.length >= 2 && bytes[0] === 0xff && bytes[1] === 0xfe) {
      return new TextDecoder("utf-16le").decode(bytes.subarray(2));
    }
    try {
      return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
    } catch (error) {
      try {
        return new TextDecoder("windows-1252").decode(bytes);
      } catch (fallbackError) {
        return Array.from(bytes, (value) => String.fromCharCode(value)).join("");
      }
    }
  }

  function decodeSnapshotTextBytes(bytes) {
    return decodeSnapshotBytes(bytes);
  }

  function decodeHtmlEntities(text) {
    const named = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " " };
    return String(text).replace(/&(#x[0-9a-f]+|#\d+|[a-z][a-z0-9]+);/gi, (match, entity) => {
      const lower = entity.toLowerCase();
      if (lower.startsWith("#x")) {
        const value = parseInt(lower.slice(2), 16);
        return Number.isFinite(value) ? String.fromCodePoint(value) : match;
      }
      if (lower.startsWith("#")) {
        const value = parseInt(lower.slice(1), 10);
        return Number.isFinite(value) ? String.fromCodePoint(value) : match;
      }
      return Object.prototype.hasOwnProperty.call(named, lower) ? named[lower] : match;
    });
  }

  function htmlToText(bytes) {
    const html = decodeSnapshotTextBytes(bytes);
    const withoutBlocks = html
      .replace(/<!--[\s\S]*?-->/g, " ")
      .replace(/<(script|style|noscript|template|svg|math)\b[^>]*>[\s\S]*?<\/\1\s*>/gi, " ");
    return decodeHtmlEntities(withoutBlocks.replace(/<[^>]*>/g, " "));
  }

  function normalizeSnapshotText(text) {
    const cleaned = String(text || "").replace(/\u0000/g, " ").replace(/\s+/g, " ").trim();
    return cleaned.slice(0, SNAPSHOT_TEXT_MAX_CHARS);
  }

  function decodePdfData(bytes) {
    if (bytes.length >= 2 && bytes[0] === 0xfe && bytes[1] === 0xff) {
      return new TextDecoder("utf-16be").decode(bytes.subarray(2));
    }
    if (bytes.length >= 2 && bytes[0] === 0xff && bytes[1] === 0xfe) {
      return new TextDecoder("utf-16le").decode(bytes.subarray(2));
    }
    try {
      return new TextDecoder("windows-1252").decode(bytes);
    } catch (error) {
      return Array.from(bytes, (value) => String.fromCharCode(value)).join("");
    }
  }

  function parsePdfLiteral(text, start) {
    const bytes = [];
    let depth = 0;
    let position = start;
    while (position < text.length) {
      const char = text[position];
      if (char === "\\") {
        position += 1;
        if (position >= text.length) break;
        const escaped = text[position];
        if (escaped === "n" || escaped === "r" || escaped === "t" || escaped === "b" || escaped === "f") {
          bytes.push({ n: 10, r: 13, t: 9, b: 8, f: 12 }[escaped]);
          position += 1;
        } else if (escaped === "(" || escaped === ")" || escaped === "\\") {
          bytes.push(escaped.charCodeAt(0));
          position += 1;
        } else if (escaped === "\r") {
          position += 1;
          if (position < text.length && text[position] === "\n") position += 1;
        } else if (escaped === "\n") {
          position += 1;
        } else if (escaped >= "0" && escaped <= "7") {
          let digits = escaped;
          position += 1;
          for (let count = 0; count < 2; count += 1) {
            if (position < text.length && text[position] >= "0" && text[position] <= "7") {
              digits += text[position];
              position += 1;
            } else {
              break;
            }
          }
          bytes.push(parseInt(digits, 8) & 0xff);
        } else {
          bytes.push(escaped.charCodeAt(0) & 0xff);
          position += 1;
        }
        continue;
      }
      if (char === "(") {
        depth += 1;
        bytes.push(char.charCodeAt(0));
        position += 1;
        continue;
      }
      if (char === ")") {
        if (depth === 0) {
          return { text: decodePdfData(Uint8Array.from(bytes)), index: position + 1 };
        }
        depth -= 1;
        bytes.push(char.charCodeAt(0));
        position += 1;
        continue;
      }
      bytes.push(char.charCodeAt(0) & 0xff);
      position += 1;
    }
    return { text: decodePdfData(Uint8Array.from(bytes)), index: position };
  }

  function decodePdfHex(value) {
    let cleaned = String(value).replace(/\s+/g, "");
    if (!cleaned) return "";
    if (cleaned.length % 2) cleaned += "0";
    const bytes = [];
    for (let index = 0; index < cleaned.length; index += 2) {
      const valueByte = parseInt(cleaned.slice(index, index + 2), 16);
      if (Number.isNaN(valueByte)) return null;
      bytes.push(valueByte);
    }
    return decodePdfData(Uint8Array.from(bytes));
  }

  function pdfContentText(content) {
    const chunks = [];
    const blockPattern = /BT([\s\S]*?)ET/g;
    let block;
    while ((block = blockPattern.exec(content))) {
      const segment = block[1];
      let position = 0;
      while (position < segment.length) {
        const char = segment[position];
        if (char === "(") {
          const parsed = parsePdfLiteral(segment, position + 1);
          if (parsed.text) chunks.push(parsed.text);
          position = parsed.index;
          continue;
        }
        if (char === "<" && position + 1 < segment.length && segment[position + 1] !== "<") {
          const end = segment.indexOf(">", position + 1);
          if (end < 0) break;
          const decoded = decodePdfHex(segment.slice(position + 1, end));
          if (decoded !== null && decoded) chunks.push(decoded);
          position = end + 1;
          continue;
        }
        position += 1;
      }
    }
    return chunks.join(" ");
  }

  async function inflatePdfStream(bytes) {
    if (typeof DecompressionStream === "undefined") return null;
    const candidates = [bytes];
    let end = bytes.length;
    while (end > 0 && (bytes[end - 1] === 10 || bytes[end - 1] === 13)) end -= 1;
    if (end !== bytes.length) candidates.push(bytes.subarray(0, end));
    for (const candidate of candidates) {
      try {
        const stream = new Blob([candidate]).stream().pipeThrough(new DecompressionStream("deflate"));
        return new Uint8Array(await new Response(stream).arrayBuffer());
      } catch (error) {
        // try the next candidate
      }
    }
    return null;
  }

  async function pdfToText(bytes) {
    let latin = "";
    for (let offset = 0; offset < bytes.length; offset += 0x8000) {
      latin += String.fromCharCode(...bytes.subarray(offset, offset + 0x8000));
    }
    const chunks = [];
    const streamPattern = /stream\r?\n/g;
    let match;
    while ((match = streamPattern.exec(latin))) {
      const start = streamPattern.lastIndex;
      const end = latin.indexOf("endstream", start);
      if (end < 0) break;
      const rawText = latin.slice(start, end);
      const raw = Uint8Array.from(rawText, (char) => char.charCodeAt(0) & 0xff);
      const inflated = await inflatePdfStream(raw);
      const content = inflated || raw;
      const text = pdfContentText(decodePdfData(content));
      if (text) chunks.push(text);
      streamPattern.lastIndex = end + "endstream".length;
    }
    return chunks.join(" ");
  }

  async function extractSnapshotText(bytes, contentType = "", filename = "") {
    const payload = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes || []);
    if (!payload.length) return "";
    const kind = String(contentType || "").toLowerCase();
    const name = String(filename || "").toLowerCase();
    let text = "";
    if (kind.startsWith("application/pdf") || name.endsWith(".pdf")) {
      text = await pdfToText(payload);
    } else if (kind.includes("html") || /\.(html?|xhtml)$/.test(name)) {
      text = htmlToText(payload);
    } else if (kind.startsWith("text/") || /\.(txt|md|csv|json|xml|ya?ml|log)$/.test(name)) {
      text = decodeSnapshotTextBytes(payload);
    } else {
      return "";
    }
    return normalizeSnapshotText(text);
  }

  const api = {
    SCHEMA,
    CONFIDENCE,
    SEX,
    EVENT_TYPES,
    DOSSIER_KINDS,
    SEARCH_OUTCOMES,
    SEARCH_SCOPES,
    SEARCH_PERFORMED_BY,
    MEDIA_ROLES,
    CAPTURE_METHODS,
    LINK_STATUSES,
    LINK_REVIEW_MAX_AGE_DAYS,
    TREE_CARD_WIDTH,
    TREE_CARD_HEIGHT,
    TREE_HGAP,
    TREE_VGAP,
    escapeHtml,
    normalizeDate,
    normalizeEvent,
    normalizeEventRecord,
    normalizePerson,
    normalizeRelationship,
    normalizeSource,
    normalizeDossier,
    normalizeMedia,
    normalizeSearch,
    normalizeIndex,
    computeSearchKey,
    emptyIndex,
    validateIndex,
    polishPlural,
    formatDate,
    lifeDates,
    formatEventDate,
    sortPeople,
    defaultRootId,
    layoutTree,
    searchPeople,
    searchDossiers,
    searchAll,
    buildSearchIndex,
    findFreshSearchDuplicates,
    searchCoverage,
    linkReview,
    buildSnapshotSearchIndex,
    searchSnapshots,
    extractSnapshotText,
    SNAPSHOT_TEXT_MAX_CHARS,
    compareSnapshotTexts,
    snapshotTimeline,
    compareSnapshots,
    MAX_CHANGED_WORDS,
    findSourceDuplicates,
    safeUrl,
    renderMarkdown,
    sha256Hex,
    sha256TextSync,
    decodeUtf8,
    readZip,
    writeZip,
    extractVaultFromEntries,
    parseCsv,
    parseGedcom,
    csvRecord,
    exportCsv,
    exportGedcom,
  };

  global.FamilyVaultCore = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof globalThis !== "undefined" ? globalThis : this);

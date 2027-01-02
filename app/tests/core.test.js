"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const zlib = require("node:zlib");
const core = require("../core.js");

const CONTENT = "Synthetic dossier content.\n";

async function makeFixture() {
  const contentHash = await core.sha256Hex(new TextEncoder().encode(CONTENT));
  const index = {
    schema: core.SCHEMA,
    revision: 2,
    meta: {
      title: "Synthetic vault",
      description: "Fixture used by tests only.",
      createdAt: "2000-01-01T00:00:00+00:00",
      updatedAt: "2000-01-01T00:00:00+00:00",
    },
    people: [
      {
        id: "p_one",
        displayName: "Person A",
        altNames: [],
        sex: "U",
        birth: null,
        death: null,
        burial: null,
        occupations: [],
        notes: "Synthetic person A.",
        sources: ["s_one"],
        confidence: "unknown",
      },
      {
        id: "p_two",
        displayName: "Person B",
        altNames: [],
        sex: "U",
        birth: null,
        death: null,
        burial: null,
        occupations: [],
        notes: "Synthetic person B.",
        sources: [],
        confidence: "unknown",
      },
    ],
    sources: [
      {
        id: "s_one",
        title: "Synthetic source",
        author: "",
        publication: "",
        date: "",
        url: "",
        citation: "",
        accessed: "",
        notes: "",
        provider: "",
        externalId: "",
        canonicalUrl: "",
        sourceType: "",
        linkStatus: "unknown",
        linkCheckedAt: "",
        reviewIntervalDays: 0,
      },
    ],
    relationships: [
      {
        id: "r_one",
        type: "parent-child",
        parent: "p_one",
        child: "p_two",
        qualifier: "unknown",
        confidence: "unknown",
        notes: "",
        sources: [],
      },
    ],
    events: [
      {
        id: "e_one",
        personId: "p_one",
        type: "other",
        date: null,
        title: "Synthetic event",
        description: "",
        place: "",
        sources: [],
        confidence: "unknown",
      },
    ],
    dossiers: [
      {
        id: "d_example",
        kind: "biography",
        title: "Example dossier",
        subjectIds: ["p_one"],
        file: "dossiers/d_example.md",
        sources: ["s_one"],
        tags: [],
        confidence: "unknown",
        privacy: "private",
        contentHash: contentHash,
        sizeBytes: new TextEncoder().encode(CONTENT).length,
        createdAt: "2000-01-01T00:00:00+00:00",
        updatedAt: "2000-01-01T00:00:00+00:00",
      },
    ],
    media: [],
    research: [],
    searches: [],
  };
  return {
    index,
    files: new Map([["dossiers/d_example.md", CONTENT]]),
    hashes: new Map([["dossiers/d_example.md", contentHash]]),
  };
}

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function buildZip(entries) {
  const chunks = [];
  const central = [];
  let offset = 0;
  for (const [name, content] of entries) {
    const nameBytes = Buffer.from(name);
    const data = Buffer.from(content);
    const compressed = zlib.deflateRawSync(data);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0);
    local.writeUInt16LE(20, 4);
    local.writeUInt16LE(0, 6);
    local.writeUInt16LE(8, 8);
    local.writeUInt16LE(0, 10);
    local.writeUInt16LE(0, 12);
    local.writeUInt32LE(0, 14);
    local.writeUInt32LE(compressed.length, 18);
    local.writeUInt32LE(data.length, 22);
    local.writeUInt16LE(nameBytes.length, 26);
    local.writeUInt16LE(0, 28);
    chunks.push(local, nameBytes, compressed);
    const header = Buffer.alloc(46);
    header.writeUInt32LE(0x02014b50, 0);
    header.writeUInt16LE(20, 4);
    header.writeUInt16LE(20, 6);
    header.writeUInt16LE(0, 8);
    header.writeUInt16LE(8, 10);
    header.writeUInt16LE(0, 12);
    header.writeUInt16LE(0, 14);
    header.writeUInt32LE(0, 16);
    header.writeUInt32LE(compressed.length, 20);
    header.writeUInt32LE(data.length, 24);
    header.writeUInt16LE(nameBytes.length, 28);
    header.writeUInt16LE(0, 30);
    header.writeUInt16LE(0, 32);
    header.writeUInt16LE(0, 34);
    header.writeUInt16LE(0, 36);
    header.writeUInt32LE(0, 38);
    header.writeUInt32LE(offset, 42);
    central.push(header, nameBytes);
    offset += local.length + nameBytes.length + compressed.length;
  }
  const centralBytes = Buffer.concat(central);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0);
  end.writeUInt16LE(0, 4);
  end.writeUInt16LE(0, 6);
  end.writeUInt16LE(entries.length, 8);
  end.writeUInt16LE(entries.length, 10);
  end.writeUInt32LE(centralBytes.length, 12);
  end.writeUInt32LE(offset, 16);
  end.writeUInt16LE(0, 20);
  return Buffer.concat([...chunks, centralBytes, end]);
}

test("emptyIndex creates an empty v2 index", () => {
  const index = core.emptyIndex();
  assert.equal(index.schema, core.SCHEMA);
  assert.equal(index.revision, 0);
  assert.deepEqual(index.people, []);
  assert.deepEqual(index.dossiers, []);
  assert.ok(index.meta.createdAt);
});

test("normalizes a valid index and fills optional defaults", () => {
  const result = core.normalizeIndex({
    schema: core.SCHEMA,
    people: [{ id: "p_one", displayName: "Person A" }],
  });
  assert.equal(result.revision, 0);
  assert.deepEqual(result.events, []);
  assert.deepEqual(result.dossiers, []);
  assert.equal(result.people[0].sex, "U");
  assert.equal(result.people[0].confidence, "unknown");
});

test("rejects an unsupported schema", () => {
  assert.throws(() => core.normalizeIndex({ schema: "family-vault/999" }), /unsupported schema/);
});

test("pluralizes Polish counts", () => {
  const forms = ["plik", "pliki", "plików"];
  assert.equal(core.polishPlural(0, ...forms), "plików");
  assert.equal(core.polishPlural(1, ...forms), "plik");
  assert.equal(core.polishPlural(2, ...forms), "pliki");
  assert.equal(core.polishPlural(4, ...forms), "pliki");
  assert.equal(core.polishPlural(5, ...forms), "plików");
  assert.equal(core.polishPlural(12, ...forms), "plików");
  assert.equal(core.polishPlural(22, ...forms), "pliki");
});

test("validates a synthetic variant B fixture", async () => {
  const fixture = await makeFixture();
  const report = core.validateIndex(fixture.index, fixture.files, fixture.hashes);
  assert.equal(report.ok, true, JSON.stringify(report));
  assert.deepEqual(report.errors, []);
});

test("detects duplicate ids and missing references", async () => {
  const fixture = await makeFixture();
  const index = clone(fixture.index);
  index.people.push(clone(index.people[0]));
  index.people[1].sources = ["s_missing"];
  const report = core.validateIndex(index, fixture.files, fixture.hashes);
  assert.equal(report.ok, false);
  assert.ok(report.errors.some((error) => error.includes("duplicate id")));
  assert.ok(report.errors.some((error) => error.includes("unknown source")));
});

test("detects parent-child cycles", async () => {
  const fixture = await makeFixture();
  const index = clone(fixture.index);
  index.relationships.push({
    id: "r_two",
    type: "parent-child",
    parent: "p_two",
    child: "p_one",
    qualifier: "unknown",
    confidence: "unknown",
    notes: "",
    sources: [],
  });
  const report = core.validateIndex(index, fixture.files, fixture.hashes);
  assert.equal(report.ok, false);
  assert.ok(report.errors.some((error) => error.includes("cycle")));
});

test("detects invalid dates and inline dossier content", async () => {
  const fixture = await makeFixture();
  const index = clone(fixture.index);
  index.people[0].birth = {
    date: { text: "", year: 2000, month: 2, day: 30, qualifier: "exact" },
    place: "",
    note: "",
  };
  index.dossiers[0].content = "inline";
  const report = core.validateIndex(index, fixture.files, fixture.hashes);
  assert.equal(report.ok, false);
  assert.ok(report.errors.some((error) => error.includes("calendar date")));
  assert.ok(report.errors.some((error) => error.includes("inline content")));
});

test("detects impossible textual dates and death before birth", async () => {
  const fixture = await makeFixture();
  const index = clone(fixture.index);
  index.people[0].birth = {
    date: { text: "31 lutego 2020", year: 2020, qualifier: "exact" },
    place: "",
    note: "",
  };
  index.people[0].death = {
    date: { text: "", year: 1990, qualifier: "exact" },
    place: "",
    note: "",
  };
  const report = core.validateIndex(index, fixture.files, fixture.hashes);
  assert.equal(report.ok, false);
  assert.ok(report.errors.some((error) => error.includes("calendar date")));
  assert.ok(report.errors.some((error) => error.includes("death date must not precede birth date")));
});

test("accepts valid Polish textual dates", async () => {
  const fixture = await makeFixture();
  const index = clone(fixture.index);
  index.people[0].birth = {
    date: { text: "29 lutego 2020", year: 2020, qualifier: "exact" },
    place: "",
    note: "",
  };
  const report = core.validateIndex(index, fixture.files, fixture.hashes);
  assert.equal(report.ok, true, JSON.stringify(report));
});

test("reports missing files, hash mismatch, and orphan files", async () => {
  const fixture = await makeFixture();
  const missing = core.validateIndex(
    fixture.index,
    new Map(),
    new Map()
  );
  assert.equal(missing.ok, false);
  assert.ok(missing.errors.some((error) => error.includes("missing dossier file")));

  const changedFiles = new Map(fixture.files);
  changedFiles.set("dossiers/d_example.md", "changed content\n");
  const changedHashes = new Map(fixture.hashes);
  changedHashes.set("dossiers/d_example.md", "sha256:" + "0".repeat(64));
  const changed = core.validateIndex(fixture.index, changedFiles, changedHashes);
  assert.equal(changed.ok, true, JSON.stringify(changed));
  assert.ok(changed.warnings.some((warning) => warning.includes("contentHash")));

  const orphanFiles = new Map(fixture.files);
  orphanFiles.set("dossiers/d_orphan.md", "orphan\n");
  const orphan = core.validateIndex(fixture.index, orphanFiles, fixture.hashes);
  assert.ok(orphan.warnings.some((warning) => warning.includes("orphan")));
});

test("layoutTree returns positioned nodes and paths", async () => {
  const fixture = await makeFixture();
  const layout = core.layoutTree(fixture.index, "p_one");
  assert.equal(layout.nodes.length, 2);
  assert.ok(layout.nodes[0].y < layout.nodes[1].y);
  assert.ok(layout.paths.length >= 2);
  assert.ok(layout.width > core.TREE_CARD_WIDTH);
  assert.equal(core.defaultRootId(fixture.index), "p_one");
});

test("normalizes and validates research questions", async () => {
  const fixture = await makeFixture();
  fixture.index.research = [{
    id: "q_one",
    subjectIds: ["p_one"],
    question: "Synthetic research question",
    hypothesis: "Synthetic hypothesis",
    status: "open",
    notes: "",
    sources: ["s_one"],
    dossierIds: ["d_example"],
    confidence: "unknown",
    createdAt: "2000-01-01T00:00:00+00:00",
    updatedAt: "2000-01-01T00:00:00+00:00",
  }];
  const report = core.validateIndex(fixture.index, fixture.files, fixture.hashes);
  assert.equal(report.ok, true, JSON.stringify(report));
});

test("validates media metadata and media files", async () => {
  const fixture = await makeFixture();
  const payload = new TextEncoder().encode("media bytes");
  const hash = await core.sha256Hex(payload);
  fixture.index.media = [{
    id: "m_example",
    dossierId: "d_example",
    personId: "p_one",
    sourceId: "s_one",
    title: "Synthetic media",
    file: "media/m_example/scan.bin",
    kind: "other",
    description: "",
    privacy: "private",
    role: "attachment",
    capturedAt: "",
    capturedUrl: "",
    captureMethod: "",
    captureNote: "",
    extractedText: "",
    contentType: "application/octet-stream",
    contentHash: hash,
    sizeBytes: payload.length,
    createdAt: "2000-01-01T00:00:00+00:00",
    updatedAt: "2000-01-01T00:00:00+00:00",
  }];
  fixture.files.set("media/m_example/scan.bin", { text: "", bytes: payload });
  fixture.hashes.set("media/m_example/scan.bin", hash);
  const report = core.validateIndex(fixture.index, fixture.files, fixture.hashes);
  assert.equal(report.ok, true, JSON.stringify(report));
  assert.ok(core.emptyIndex().media);
});

test("renders Markdown safely, including tables and citations", () => {
  const markdown = [
    "# Heading",
    "",
    "A **bold** paragraph with [[s_one]] and [link](https://example.com).",
    "",
    "| A | B |",
    "|---|---|",
    "| 1 | 2 |",
    "",
    "- one",
    "- two",
    "",
    "```",
    "<script>alert(1)</script>",
    "```",
  ].join("\n");
  const html = core.renderMarkdown(markdown);
  assert.ok(html.includes("<h1>Heading</h1>"));
  assert.ok(html.includes("<strong>bold</strong>"));
  assert.ok(html.includes("data-source-id=\"s_one\""));
  assert.ok(html.includes("<table>"));
  assert.ok(html.includes("<ul>"));
  assert.ok(html.includes("&lt;script&gt;alert(1)&lt;/script&gt;"));
  assert.ok(!html.includes("<script>alert(1)</script>"));
});

test("does not render javascript links", () => {
  const html = core.renderMarkdown("[click](javascript:alert(1))");
  assert.ok(html.includes("click"));
  assert.ok(!html.includes("<a "));
});

test("search helpers find synthetic people and dossiers", async () => {
  const fixture = await makeFixture();
  assert.equal(core.searchPeople(fixture.index, "person a")[0].id, "p_one");
  const dossiers = core.searchDossiers(
    fixture.index,
    new Map([["dossiers/d_example.md", CONTENT]]),
    "synthetic"
  );
  assert.equal(dossiers[0].id, "d_example");
});

test("search folds Polish diacritics", async () => {
  const fixture = await makeFixture();
  fixture.index.people[0].displayName = "Łukasz Żółć";
  fixture.index.people[0].notes = "Mieszkał w Łodzi";
  const files = new Map([["dossiers/d_example.md", "Pobyt w Łodzi\n"]]);
  assert.equal(core.searchPeople(fixture.index, "lukasz zolc")[0].id, "p_one");
  const dossiers = core.searchDossiers(fixture.index, files, "lodz");
  assert.equal(dossiers[0].id, "d_example");
  const result = core.searchAll(fixture.index, files, "lodz");
  assert.ok(result.people.some((person) => person.id === "p_one"));
  assert.ok(result.dossiers.some((dossier) => dossier.id === "d_example"));
});

test("searchAll includes dossier content and other entity groups", async () => {
  const fixture = await makeFixture();
  const result = core.searchAll(
    fixture.index,
    new Map([["dossiers/d_example.md", CONTENT]]),
    "synthetic"
  );
  assert.ok(result.people.length >= 1);
  assert.ok(result.events.length >= 1);
  assert.ok(result.sources.length >= 1);
  assert.ok(result.dossiers.length >= 1);
  assert.ok(result.dossiers[0].snippet.length > 0);
});

test("reads a deflated ZIP and extracts a vault", async () => {
  const fixture = await makeFixture();
  const zip = buildZip([
    ["vault/family-vault.json", JSON.stringify(fixture.index)],
    ["vault/dossiers/d_example.md", CONTENT],
  ]);
  const entries = await core.readZip(zip);
  assert.ok(entries.has("vault/family-vault.json"));
  const extracted = core.extractVaultFromEntries(entries);
  assert.equal(extracted.name, "vault");
  assert.equal(extracted.files.get("dossiers/d_example.md").text, CONTENT);
  assert.equal(JSON.parse(extracted.indexText).schema, core.SCHEMA);
});

test("writes a stored ZIP that can be read back", async () => {
  const archive = core.writeZip(new Map([
    ["family-vault.json", "{\"schema\":\"family-vault/2\"}"],
    ["dossiers/d_example.md", CONTENT],
  ]));
  const entries = await core.readZip(archive);
  assert.equal(new TextDecoder().decode(entries.get("family-vault.json")), "{\"schema\":\"family-vault/2\"}");
  assert.equal(new TextDecoder().decode(entries.get("dossiers/d_example.md")), CONTENT);
});

test("rejects unsafe ZIP paths", async () => {
  const zip = buildZip([["../evil.txt", "no"]]);
  await assert.rejects(() => core.readZip(zip), /unsafe ZIP entry/);
});

test("parses CSV rows and builds normalized records", () => {
  const parsed = core.parseCsv('id,displayName,notes,sources\np_three,Person C,"Note, with comma",s_one\n');
  assert.equal(parsed.rows.length, 1);
  assert.equal(parsed.rows[0].displayName, "Person C");
  assert.equal(parsed.rows[0].notes, "Note, with comma");
  const lines = core.parseCsv("id,displayName\np_one,Person One\np_two,Person Two\n");
  assert.equal(lines.rows[0]._line, 2);
  assert.equal(lines.rows[1]._line, 3);
  const record = core.csvRecord("people", parsed.rows[0]);
  assert.equal(record.id, "p_three");
  assert.deepEqual(record.sources, ["s_one"]);
  assert.equal(record.sex, "U");
});

test("parses GEDCOM individuals and family links", () => {
  const parsed = core.parseGedcom(`0 @I1@ INDI
1 NAME Jan /Kowalski/
1 SEX M
1 BIRT
2 DATE ABT 1900
2 PLAC Warszawa
0 @I2@ INDI
1 NAME Anna /Nowak/
1 SEX F
0 @F1@ FAM
1 HUSB @I1@
1 WIFE @I2@
0 TRLR
`);
  assert.equal(parsed.people.length, 2);
  assert.equal(parsed.people[0].birth.date.year, 1900);
  assert.equal(parsed.people[0].birth.date.qualifier, "approx");
  assert.deepEqual(parsed.families[0].husb, ["@I1@"]);
});

test("exports CSV and GEDCOM from a vault index", async () => {
  const fixture = await makeFixture();
  const csv = core.exportCsv(fixture.index, "people");
  assert.match(csv, /Person A/);
  assert.match(csv, /^id,displayName/m);
  const parsedCsv = core.parseCsv(csv);
  assert.equal(parsedCsv.rows.length, 2);
  const gedcom = core.exportGedcom(fixture.index);
  assert.match(gedcom, /0 @I1@ INDI/);
  assert.match(gedcom, /0 @F1@ FAM/);
  const parsedGedcom = core.parseGedcom(gedcom);
  assert.equal(parsedGedcom.people.length, 2);
  assert.equal(parsedGedcom.families.length, 1);
});

test("exports people CSV rows with date values aligned to the header", async () => {
  const fixture = await makeFixture();
  fixture.index.people[0].birth = {
    date: { text: "Synthetic date", year: 1900, qualifier: "approx" },
    place: "Synthetic place",
    note: "Synthetic note",
  };
  const csv = core.exportCsv(fixture.index, "people");
  const parsed = core.parseCsv(csv);
  assert.equal(parsed.rows[0].birthDate, "Synthetic date");
  assert.equal(parsed.rows[0].birthYear, "1900");
  assert.equal(parsed.rows[0].birthQualifier, "approx");
  assert.equal(parsed.rows[0].birthPlace, "Synthetic place");
  assert.equal(parsed.rows[0].displayName, "Person A");
});

test("builds and reuses a search index for a larger synthetic vault", async () => {
  const fixture = await makeFixture();
  const bigIndex = { ...fixture.index };
  bigIndex.people = Array.from({ length: 2000 }, (_, i) => ({
    ...fixture.index.people[0],
    id: "p_big_" + i,
    displayName: "Synthetic Person " + i,
    notes: i === 1999 ? "needle in the haystack" : "",
  }));
  const cache = core.buildSearchIndex(bigIndex, fixture.files);
  assert.equal(cache.people.length, 2000);
  const result = core.searchAll(bigIndex, fixture.files, "needle", cache);
  assert.equal(result.people.length, 1);
  assert.equal(result.people[0].id, "p_big_1999");
});

test("hashes search text with a synchronous SHA-256 compatible with Python", () => {
  assert.equal(
    core.sha256TextSync("abc"),
    "sha256:ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
  );
});

test("normalizes and validates search ledger records with matching query keys", async () => {
  const fixture = await makeFixture();
  const raw = {
    id: "w_one",
    provider: "Geneteka",
    collection: "Baptisms",
    scope: "person",
    subjectIds: ["p_one"],
    query: {
      raw: "Hałaburda 1900",
      names: ["Hałaburda", "Hałaburdzin"],
      places: ["Warszawa"],
      dateFrom: 1900,
      dateTo: 1915,
      filters: { parish: "Św. Wojciech" },
    },
    performedAt: "2027-01-01T16:00:00+00:00",
    performedBy: "agent",
    outcome: "no_match",
    reviewAfter: "2999-01-01",
  };
  const normalized = core.normalizeSearch(raw);
  assert.equal(
    normalized.queryKey,
    "sha256:faea88745e718ade56b3a25d9fdaf7fced5d8a94d3b73a00440574eff4ebb0bc"
  );
  const variant = core.normalizeSearch({
    ...raw,
    provider: "  GENETEKA ",
    query: {
      ...raw.query,
      raw: "halaburda   1900",
      names: ["HALABURDZIN", "halaburda"],
      places: ["warszawa"],
      dateFrom: "1900",
      filters: { parish: "sw. wojciech" },
    },
  });
  assert.equal(variant.queryKey, normalized.queryKey);
  const other = core.normalizeSearch({ ...raw, provider: "Other" });
  assert.notEqual(other.queryKey, normalized.queryKey);

  fixture.index.searches.push(normalized);
  let report = core.validateIndex(fixture.index, fixture.files, fixture.hashes);
  assert.equal(report.ok, true, report.errors.join("; "));

  const bad = core.normalizeSearch({
    ...raw,
    id: "w_bad",
    subjectIds: ["p_missing"],
    outcome: "not-a-status",
    reviewAfter: "tomorrow",
  });
  fixture.index.searches.push(bad);
  report = core.validateIndex(fixture.index, fixture.files, fixture.hashes);
  assert.equal(report.ok, false);
  const errors = report.errors.join("\n");
  for (const fragment of ["unknown person", "outcome", "reviewAfter"]) {
    assert.match(errors, new RegExp(fragment));
  }

  const fixtureTwo = await makeFixture();
  fixtureTwo.index.searches.push({ ...normalized, queryKey: "sha256:" + "0".repeat(64) });
  report = core.validateIndex(fixtureTwo.index, fixtureTwo.files, fixtureTwo.hashes);
  assert.equal(report.ok, false);
  assert.match(report.errors.join("\n"), /queryKey/);
});

test("finds fresh search duplicates and derives person/provider coverage", async () => {
  const fixture = await makeFixture();
  const base = {
    provider: "geneteka",
    subjectIds: ["p_one"],
    query: { raw: "Synthetic query", names: ["Synthetic"], dateFrom: 1900, dateTo: 1910 },
    performedAt: "2027-01-01T12:00:00+00:00",
    performedBy: "agent",
    outcome: "no_match",
  };
  const stale = core.normalizeSearch({
    ...base,
    id: "w_stale",
    reviewAfter: "2000-01-01",
  });
  const fresh = core.normalizeSearch({
    ...base,
    id: "w_fresh",
    performedAt: "2027-01-02T12:00:00+00:00",
    reviewAfter: "2999-01-01",
  });
  const otherProvider = core.normalizeSearch({
    ...base,
    id: "w_other",
    provider: "familysearch",
    performedAt: "2027-01-02T12:00:00+00:00",
  });
  fixture.index.searches = [stale, fresh, otherProvider];

  const duplicates = core.findFreshSearchDuplicates(fixture.index, { ...base, outcome: "found" }, null, "2027-01-03");
  assert.deepEqual(duplicates.map((item) => item.id), ["w_fresh"]);

  const coverage = core.searchCoverage(fixture.index, "p_one");
  assert.equal(coverage.length, 2);
  const geneteka = coverage.find((row) => row.provider === "geneteka");
  assert.equal(geneteka.lastSearchId, "w_fresh");
  assert.equal(geneteka.searchCount, 2);
  assert.equal(geneteka.stale, false);
  assert.equal(coverage.find((row) => row.provider === "familysearch").lastOutcome, "no_match");
  assert.equal(core.searchCoverage(fixture.index, "p_missing").length, 0);
});

test("finds source duplicate candidates from dedupe fields and fallback identity", async () => {
  const fixture = await makeFixture();
  fixture.index.sources[0] = core.normalizeSource({
    ...fixture.index.sources[0],
    provider: "Archive",
    externalId: "A-1",
    canonicalUrl: "https://example.test/record/1",
    sourceType: "record",
  });
  const byExternal = core.findSourceDuplicates(fixture.index, {
    title: "Different title",
    provider: " archive ",
    externalId: "A-1",
  });
  assert.deepEqual(byExternal.map((item) => item.id), ["s_one"]);
  const byUrl = core.findSourceDuplicates(fixture.index, {
    title: "Different title",
    url: "https://example.test/record/1",
  });
  assert.deepEqual(byUrl.map((item) => item.id), ["s_one"]);
  const byIdentity = core.findSourceDuplicates(fixture.index, {
    title: " SYNTHETIC SOURCE ",
    author: "",
    date: "",
  });
  assert.deepEqual(byIdentity.map((item) => item.id), ["s_one"]);
  assert.deepEqual(core.findSourceDuplicates(fixture.index, { title: "No match" }), []);
});

test("normalizes and validates source snapshot metadata and source link status", async () => {
  const fixture = await makeFixture();
  const payload = new TextEncoder().encode("snapshot bytes");
  const hash = await core.sha256Hex(payload);
  const snapshot = core.normalizeMedia({
    id: "m_snapshot",
    sourceId: "s_one",
    title: "Synthetic snapshot",
    file: "media/m_snapshot/snapshot.pdf",
    kind: "pdf",
    privacy: "private",
    role: "source_snapshot",
    capturedAt: "2027-01-01T12:00:00+00:00",
    capturedUrl: "https://example.test/source",
    captureMethod: "browser_pdf",
    captureNote: "Synthetic capture note",
    contentType: "application/pdf",
    contentHash: hash,
    sizeBytes: payload.length,
    createdAt: "2027-01-01T12:00:00+00:00",
    updatedAt: "2027-01-01T12:00:00+00:00",
  });
  fixture.index.media = [snapshot];
  fixture.files.set(snapshot.file, { text: "", bytes: payload });
  fixture.hashes.set(snapshot.file, hash);
  fixture.index.sources[0] = core.normalizeSource({
    ...fixture.index.sources[0],
    linkStatus: "dead",
    linkCheckedAt: "2027-01-01",
  });
  let report = core.validateIndex(fixture.index, fixture.files, fixture.hashes);
  assert.equal(report.ok, true, JSON.stringify(report));
  assert.equal(snapshot.role, "source_snapshot");
  assert.equal(snapshot.captureMethod, "browser_pdf");

  fixture.index.media = [core.normalizeMedia({
    ...snapshot,
    id: "m_bad",
    file: "media/m_bad/snapshot.pdf",
    sourceId: "",
    capturedAt: "yesterday",
    captureMethod: "",
  })];
  fixture.index.sources[0].linkStatus = "maybe";
  fixture.index.sources[0].linkCheckedAt = "last week";
  report = core.validateIndex(fixture.index, fixture.files, fixture.hashes);
  assert.equal(report.ok, false);
  const errors = report.errors.join("\n");
  for (const fragment of [
    "a source snapshot requires a source",
    "capturedAt",
    "a source snapshot requires capture method",
    "linkStatus",
    "linkCheckedAt",
  ]) {
    assert.match(errors, new RegExp(fragment));
  }
  const attachment = core.normalizeMedia({ title: "Attachment", file: "media/m_x/a.txt" });
  assert.equal(attachment.role, "attachment");
  assert.equal(attachment.capturedAt, "");
  const source = core.normalizeSource({ title: "Synthetic source" });
  assert.equal(source.linkStatus, "unknown");
});

test("derives network-free link review and snapshot coverage", async () => {
  const fixture = await makeFixture();
  fixture.index.sources[0] = core.normalizeSource({
    ...fixture.index.sources[0],
    url: "https://example.test/source",
    linkStatus: "alive",
    linkCheckedAt: "2027-01-01",
  });
  fixture.index.media = [core.normalizeMedia({
    id: "m_snapshot_review",
    sourceId: "s_one",
    title: "Synthetic snapshot",
    file: "media/m_snapshot_review/snapshot.txt",
    kind: "other",
    role: "source_snapshot",
    capturedAt: "2027-01-01T10:00:00+00:00",
    captureMethod: "text_copy",
    contentHash: "sha256:" + "a".repeat(64),
    sizeBytes: 1,
  })];
  const fresh = core.linkReview(fixture.index, "2027-01-02");
  assert.equal(fresh.counts.withUrl, 1);
  assert.equal(fresh.counts.alive, 1);
  assert.equal(fresh.counts.unchecked, 0);
  assert.equal(fresh.counts.stale, 0);
  assert.equal(fresh.counts.withSnapshot, 1);
  assert.equal(fresh.counts.withoutSnapshot, 0);
  assert.equal(fresh.counts.needsAttention, 0);
  assert.equal(fresh.sources[0].snapshotCount, 1);
  assert.equal(fresh.sources[0].latestSnapshotAt, "2027-01-01T10:00:00+00:00");

  const stale = core.linkReview(fixture.index, "2028-01-02");
  assert.equal(stale.cutoff, "2027-01-02");
  assert.equal(stale.counts.stale, 1);
  assert.equal(stale.sources[0].needsAttention, true);

  fixture.index.sources[0] = core.normalizeSource({
    ...fixture.index.sources[0],
    url: "",
    canonicalUrl: "https://example.test/canonical",
    linkStatus: "dead",
    linkCheckedAt: "2027-01-01",
  });
  fixture.index.media = [];
  const dead = core.linkReview(fixture.index, "2027-01-02");
  assert.equal(dead.sources[0].url, "https://example.test/canonical");
  assert.equal(dead.counts.dead, 1);
  assert.equal(dead.counts.deadOrChanged, 1);
  assert.equal(dead.counts.withoutSnapshot, 1);
  assert.equal(dead.counts.unchecked, 0);
  assert.equal(dead.sources[0].needsAttention, true);

  fixture.index.sources[0] = core.normalizeSource({
    ...fixture.index.sources[0],
    linkStatus: "unknown",
    linkCheckedAt: "",
  });
  const unchecked = core.linkReview(fixture.index, "2027-01-02");
  assert.equal(unchecked.counts.unknown, 1);
  assert.equal(unchecked.counts.unchecked, 1);
  assert.throws(() => core.linkReview(fixture.index, "2027-1-2"), /YYYY-MM-DD/);
  assert.equal(core.LINK_REVIEW_MAX_AGE_DAYS, 365);
});


test("extracts searchable text from synthetic HTML and PDF snapshots", async () => {
  const html = new TextEncoder().encode(
    "<html><body><h1>Unique Synthetic Snapshot</h1><script>alert('x')</script><p>Visible text.</p></body></html>"
  );
  const htmlText = await core.extractSnapshotText(html, "text/html", "snapshot.html");
  assert.match(htmlText, /Unique Synthetic Snapshot/);
  assert.match(htmlText, /Visible text/);
  assert.doesNotMatch(htmlText, /alert/);

  const plain = await core.extractSnapshotText(
    new TextEncoder().encode("  Plain\n\tsnapshot text  "),
    "text/plain",
    "snapshot.txt"
  );
  assert.equal(plain, "Plain snapshot text");

  const content = Buffer.from("BT /F1 12 Tf 72 720 Td (Compressed Synthetic PDF) Tj ET", "latin1");
  const stream = zlib.deflateSync(content);
  const pdf = Buffer.concat([
    Buffer.from("%PDF-1.4\n1 0 obj\n<< /Length " + stream.length + " /Filter /FlateDecode >>\nstream\n", "latin1"),
    stream,
    Buffer.from("\nendstream\nendobj\n%%EOF\n", "latin1"),
  ]);
  const pdfText = await core.extractSnapshotText(new Uint8Array(pdf), "application/pdf", "snapshot.pdf");
  assert.match(pdfText, /Compressed Synthetic PDF/);
  const unknown = await core.extractSnapshotText(new TextEncoder().encode("binary"), "application/octet-stream", "a.bin");
  assert.equal(unknown, "");
});

test("searches extracted snapshot text with source and dossier filters", async () => {
  const fixture = await makeFixture();
  const snapshot = core.normalizeMedia({
    id: "m_searchable",
    sourceId: "s_one",
    dossierId: "d_example",
    title: "Searchable snapshot",
    file: "media/m_searchable/snapshot.html",
    kind: "other",
    role: "source_snapshot",
    capturedAt: "2027-01-01T10:00:00+00:00",
    captureMethod: "html_save",
    extractedText: "Unique searchable synthetic snapshot phrase",
    contentType: "text/html",
    contentHash: "sha256:" + "a".repeat(64),
    sizeBytes: 1,
  });
  assert.equal(core.normalizeMedia({ title: "Attachment", file: "media/m_x/a.txt" }).extractedText, "");
  fixture.index.media = [snapshot];
  const scoped = core.searchSnapshots(fixture.index, "searchable phrase", "s_one", "d_example");
  assert.equal(scoped.length, 1);
  assert.equal(scoped[0].id, "m_searchable");
  assert.match(scoped[0].snippet, /searchable synthetic/);
  assert.equal(core.searchSnapshots(fixture.index, "searchable", "s_other").length, 0);
  assert.equal(core.searchSnapshots(fixture.index, "", "s_one")[0].snippet, "");
  const all = core.searchAll(fixture.index, fixture.files, "unique searchable");
  assert.equal(all.snapshots.length, 1);
  assert.equal(all.snapshots[0].id, "m_searchable");
  assert.equal(core.buildSearchIndex(fixture.index, fixture.files).snapshots.length, 1);
});

test("compares snapshot text and builds a source timeline", async () => {
  const unchanged = core.compareSnapshotTexts("Synthetic page text", "Synthetic page text");
  assert.equal(unchanged.changed, false);
  assert.equal(unchanged.status, "unchanged");
  const changed = core.compareSnapshotTexts(
    "Synthetic old page text",
    "Synthetic new page text extra"
  );
  assert.equal(changed.status, "changed");
  assert.equal(changed.addedWordCount, 2);
  assert.equal(changed.removedWordCount, 1);
  assert.deepEqual(changed.addedWords, ["new", "extra"]);
  assert.deepEqual(changed.removedWords, ["old"]);
  const reordered = core.compareSnapshotTexts("one two", "two one");
  assert.equal(reordered.changed, true);
  assert.equal(reordered.addedWordCount, 0);
  assert.equal(core.compareSnapshotTexts("", "text").status, "unavailable");
  assert.equal(core.MAX_CHANGED_WORDS, 80);

  const fixture = await makeFixture();
  fixture.index.sources[0] = core.normalizeSource({
    ...fixture.index.sources[0],
    url: "https://example.test/source",
    linkStatus: "alive",
    linkCheckedAt: "2027-01-01",
  });
  const media = (id, text, capturedAt) => core.normalizeMedia({
    id,
    sourceId: "s_one",
    title: "Snapshot " + capturedAt.slice(0, 10),
    file: `media/${id}/snapshot.html`,
    kind: "other",
    role: "source_snapshot",
    capturedAt,
    captureMethod: "html_save",
    extractedText: text,
    contentType: "text/html",
    contentHash: "sha256:" + "a".repeat(64),
    sizeBytes: 1,
  });
  const first = media("m_first", "Synthetic old page text", "2027-01-01T10:00:00+00:00");
  const second = media("m_second", "Synthetic new page text extra", "2027-02-01T10:00:00+00:00");
  fixture.index.media = [second, first];
  const timeline = core.snapshotTimeline(fixture.index, "s_one");
  assert.deepEqual(timeline.snapshots.map((item) => item.id), ["m_first", "m_second"]);
  assert.equal(timeline.comparisons.length, 1);
  assert.equal(timeline.comparisons[0].changed, true);
  assert.equal(timeline.comparisons[0].fromId, "m_first");
  assert.equal(timeline.comparisons[0].toId, "m_second");
  assert.equal(timeline.changedSinceLastSnapshot, true);
  assert.equal(timeline.latestChange.status, "changed");
  const direct = core.compareSnapshots(fixture.index, "m_first", "m_second");
  assert.deepEqual(direct.addedWords, ["new", "extra"]);
  assert.throws(() => core.snapshotTimeline(fixture.index, "s_missing"));
  assert.throws(() => core.compareSnapshots(fixture.index, "m_first", "m_missing"));

  const review = core.linkReview(fixture.index, "2027-01-02");
  assert.equal(review.counts.textChanged, 1);
  assert.equal(review.sources[0].textChanged, true);
  assert.equal(review.sources[0].needsAttention, true);

  fixture.index.media.push(media("m_third", "Synthetic new page text extra", "2027-03-01T10:00:00+00:00"));
  const timeline2 = core.snapshotTimeline(fixture.index, "s_one");
  assert.equal(timeline2.comparisons.length, 2);
  assert.equal(timeline2.changedSinceLastSnapshot, false);
  const review2 = core.linkReview(fixture.index, "2027-01-02");
  assert.equal(review2.counts.textChanged, 0);
  assert.equal(review2.sources[0].textChanged, false);
});

test("supports per-source review intervals and snapshot freshness", async () => {
  const fixture = await makeFixture();
  fixture.index.sources[0] = core.normalizeSource({
    ...fixture.index.sources[0],
    url: "https://example.test/source",
    linkStatus: "alive",
    linkCheckedAt: "2027-01-01",
    reviewIntervalDays: 30,
  });
  assert.equal(core.normalizeSource({ title: "Synthetic source" }).reviewIntervalDays, 0);
  fixture.index.media = [core.normalizeMedia({
    id: "m_old_snapshot",
    sourceId: "s_one",
    title: "Old snapshot",
    file: "media/m_old_snapshot/snapshot.html",
    kind: "other",
    role: "source_snapshot",
    capturedAt: "2027-01-01T10:00:00+00:00",
    captureMethod: "html_save",
    extractedText: "Old snapshot text",
    contentHash: "sha256:" + "a".repeat(64),
    sizeBytes: 1,
  })];
  const review = core.linkReview(fixture.index, "2027-03-01");
  const row = review.sources[0];
  assert.equal(row.reviewIntervalDays, 30);
  assert.equal(row.reviewCutoff, "2027-01-30");
  assert.equal(row.stale, true);
  assert.equal(row.snapshotStale, true);
  assert.equal(row.singleSnapshot, true);
  assert.equal(row.needsAttention, true);
  assert.equal(review.counts.snapshotStale, 1);
  assert.equal(review.counts.singleSnapshot, 1);
  assert.equal(review.cutoff, "2026-03-01");
  const invalid = core.validateIndex({
    ...fixture.index,
    sources: [{ ...fixture.index.sources[0], reviewIntervalDays: 99999 }],
  }, fixture.files, fixture.hashes);
  assert.equal(invalid.ok, false);
  assert.match(invalid.errors.join("\n"), /reviewIntervalDays/);
});

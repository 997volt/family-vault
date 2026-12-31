/* Family Vault — read-only browser UI (Phase 2). No user data lives here. */
(function () {
  "use strict";

  const Core = window.FamilyVaultCore;
  const $ = (id) => document.getElementById(id);

  const KIND_PL = {
    biography: "biografia",
    research: "badanie",
    document: "dokument",
    interview: "wywiad",
    other: "inne",
  };
  const CONF_PL = {
    confirmed: "potwierdzone",
    probable: "prawdopodobne",
    hypothesis: "hipoteza",
    unknown: "nieznane",
  };
  const SEX_PL = { M: "mężczyzna", F: "kobieta", X: "inna", U: "nieznana" };
  const PARENT_PL = {
    biological: "biologiczny",
    adoptive: "adopcyjny",
    step: "przybrany (step)",
    foster: "foster",
    unknown: "nieznany",
  };
  const SPOUSE_PL = {
    married: "małżeństwo",
    partner: "partnerstwo",
    divorced: "rozwód",
    widowed: "wdowieństwo",
    unknown: "nieznane",
  };
  const PRIVACY_PL = { private: "prywatny", family: "rodzinny", public: "publiczny" };
  const EVENT_PL = {
    residence: "miejsce zamieszkania",
    education: "edukacja",
    military: "służba wojskowa",
    occupation: "praca / zawód",
    transport: "transport",
    migration: "migracja",
    other: "inne",
  };

  const state = {
    vault: null,
    tab: "tree",
    selectedPersonId: null,
    selectedDossierId: null,
    selectedSourceId: null,
    rootId: null,
    zoom: 1,
    personSearch: "",
  };
  let toastTimer = null;

  init();

  function init() {
    if (!Core) {
      showError("Nie udało się wczytać logiki aplikacji (core.js).");
      return;
    }
    bindEvents();
    render();
  }

  function bindEvents() {
    $("btnOpenDir").addEventListener("click", openDirectory);
    $("btnStartDir").addEventListener("click", openDirectory);
    $("btnOpenZip").addEventListener("click", () => $("zipInput").click());
    $("btnStartZip").addEventListener("click", () => $("zipInput").click());
    $("btnStartFolder").addEventListener("click", () => $("folderInput").click());
    $("btnClose").addEventListener("click", closeVault);
    $("zipInput").addEventListener("change", openZipFile);
    $("folderInput").addEventListener("change", openFolderFiles);
    $("btnDocBack").addEventListener("click", () => {
      state.selectedDossierId = null;
      render();
    });
    $("rootSelect").addEventListener("change", (event) => {
      state.rootId = event.target.value;
      render();
    });
    $("zoomOut").addEventListener("click", () => {
      state.zoom = Math.max(0.5, state.zoom - 0.1);
      render();
    });
    $("zoomIn").addEventListener("click", () => {
      state.zoom = Math.min(2, state.zoom + 0.1);
      render();
    });
    $("personSearch").addEventListener("input", (event) => {
      state.personSearch = event.target.value;
      renderSidebar();
    });
    document.querySelectorAll(".tab").forEach((tab) => {
      tab.addEventListener("click", () => setTab(tab.dataset.tab));
    });
    $("workspace").addEventListener("click", handleWorkspaceClick);
  }

  function esc(value) {
    return Core.escapeHtml(value);
  }

  function render() {
    const hasVault = Boolean(state.vault);
    $("startScreen").classList.toggle("hidden", hasVault);
    $("workspace").classList.toggle("hidden", !hasVault);
    $("btnClose").classList.toggle("hidden", !hasVault);
    $("sourceBadge").classList.toggle("hidden", !hasVault);
    if (!hasVault) {
      $("sourceBadge").textContent = "";
      return;
    }
    $("sourceBadge").textContent = `${state.vault.sourceLabel}: ${state.vault.name}`;
    renderSidebar();
    renderToolbar();
    renderBanner();
    renderMain();
    renderInspector();
  }

  function clearStartError() {
    const element = $("startError");
    element.textContent = "";
    element.classList.add("hidden");
  }

  function showError(message) {
    if (state.vault) {
      toast(message);
      return;
    }
    const element = $("startError");
    element.textContent = message;
    element.classList.remove("hidden");
    element.scrollIntoView({ block: "nearest" });
  }

  function toast(message) {
    const element = $("toast");
    element.textContent = message;
    element.classList.remove("hidden");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => element.classList.add("hidden"), 3800);
  }

  async function openDirectory() {
    clearStartError();
    if (typeof window.showDirectoryPicker === "function") {
      try {
        const handle = await window.showDirectoryPicker({ mode: "read" });
        await loadDirectoryHandle(handle);
        return;
      } catch (error) {
        if (error.name === "AbortError") return;
        if (error.name === "SecurityError") {
          showError(
            "Bezpośredni wybór katalogu jest niedostępny w tym kontekście. " +
            "Użyj przycisku „Wybierz katalog (fallback)” albo otwórz archiwum ZIP."
          );
          return;
        }
        showError("Nie udało się otworzyć katalogu: " + error.message);
        return;
      }
    }
    $("folderInput").click();
  }

  async function loadDirectoryHandle(handle) {
    const indexHandle = await handle.getFileHandle("family-vault.json");
    const indexBytes = new Uint8Array(await (await indexHandle.getFile()).arrayBuffer());
    const indexText = Core.decodeUtf8(indexBytes);
    const files = new Map();
    try {
      const dossierDirectory = await handle.getDirectoryHandle("dossiers");
      for await (const entry of dossierDirectory.values()) {
        if (entry.kind !== "file" || !entry.name.endsWith(".md")) continue;
        const file = await entry.getFile();
        const bytes = new Uint8Array(await file.arrayBuffer());
        files.set(`dossiers/${entry.name}`, { text: Core.decodeUtf8(bytes), bytes });
      }
    } catch (error) {
      if (error.name !== "NotFoundError") throw error;
    }
    await loadVaultData({
      indexText,
      files,
      name: handle.name || "vault",
      sourceLabel: "Katalog",
    });
  }

  async function openFolderFiles(event) {
    const selected = Array.from(event.target.files || []);
    event.target.value = "";
    if (!selected.length) return;
    clearStartError();
    try {
      const entries = selected.map((file) => ({
        path: normalizePath(file.webkitRelativePath || file.name),
        file,
      }));
      const indexes = entries.filter(
        (entry) =>
          entry.path === "family-vault.json" || entry.path.endsWith("/family-vault.json")
      );
      if (indexes.length !== 1) {
        throw new Error("Wybrany katalog musi zawierać dokładnie jeden plik family-vault.json.");
      }
      const indexEntry = indexes[0];
      const prefix = indexEntry.path.slice(0, -"family-vault.json".length);
      if (prefix && !prefix.endsWith("/")) {
        throw new Error("Nieprawidłowa struktura katalogu vaulta.");
      }
      const indexBytes = new Uint8Array(await indexEntry.file.arrayBuffer());
      const indexText = Core.decodeUtf8(indexBytes);
      const files = new Map();
      for (const entry of entries) {
        if (!entry.path.startsWith(prefix + "dossiers/")) continue;
        if (!entry.path.endsWith(".md")) continue;
        const relative = entry.path.slice(prefix.length);
        const bytes = new Uint8Array(await entry.file.arrayBuffer());
        files.set(relative, { text: Core.decodeUtf8(bytes), bytes });
      }
      const name = prefix ? prefix.replace(/\/$/, "").split("/").pop() : "katalog";
      await loadVaultData({
        indexText,
        files,
        name,
        sourceLabel: "Katalog (wybór plików)",
      });
    } catch (error) {
      showError("Nie udało się wczytać katalogu: " + error.message);
    }
  }

  async function openZipFile(event) {
    const file = (event.target.files || [])[0];
    event.target.value = "";
    if (!file) return;
    clearStartError();
    try {
      const entries = await Core.readZip(new Uint8Array(await file.arrayBuffer()));
      const extracted = Core.extractVaultFromEntries(entries);
      await loadVaultData({
        indexText: extracted.indexText,
        files: extracted.files,
        name: file.name || "ZIP vault",
        sourceLabel: "ZIP",
      });
    } catch (error) {
      showError("Nie udało się otworzyć ZIP-a: " + error.message);
    }
  }

  function normalizePath(path) {
    return String(path || "").replace(/\\/g, "/").replace(/^\.\//, "");
  }

  async function loadVaultData({ indexText, files, name, sourceLabel }) {
    let raw;
    try {
      raw = JSON.parse(indexText);
    } catch (error) {
      throw new Error("family-vault.json nie jest poprawnym JSON-em: " + error.message);
    }
    const index = Core.normalizeIndex(raw);
    const hashes = new Map();
    let hashAvailable = Boolean(window.crypto && window.crypto.subtle);
    let hashFailures = 0;
    if (hashAvailable) {
      for (const [path, entry] of files) {
        try {
          hashes.set(path, await Core.sha256Hex(entry.bytes));
        } catch (error) {
          hashes.set(path, null);
          hashFailures += 1;
        }
      }
    }
    const fileTexts = new Map();
    for (const [path, entry] of files) fileTexts.set(path, entry.text);
    const report = Core.validateIndex(index, fileTexts, hashes);
    if (!hashAvailable) {
      report.warnings.push("Weryfikacja SHA-256 jest niedostępna w tej przeglądarce.");
    } else if (hashFailures) {
      report.warnings.push(`Nie udało się policzyć SHA-256 dla ${hashFailures} plików.`);
    }
    const maps = buildMaps(index);
    state.vault = {
      index,
      files,
      hashes,
      report,
      maps,
      name: name || "vault",
      sourceLabel: sourceLabel || "Vault",
    };
    state.tab = "tree";
    state.selectedDossierId = null;
    state.selectedSourceId = null;
    state.personSearch = "";
    $("personSearch").value = "";
    state.rootId = Core.defaultRootId(index);
    state.selectedPersonId = state.rootId;
    state.zoom = 1;
    clearStartError();
    render();
  }

  function buildMaps(index) {
    const people = new Map(index.people.map((person) => [person.id, person]));
    const sources = new Map(index.sources.map((source) => [source.id, source]));
    const dossiers = new Map(index.dossiers.map((dossier) => [dossier.id, dossier]));
    const eventsByPerson = new Map();
    for (const event of index.events) {
      if (!eventsByPerson.has(event.personId)) eventsByPerson.set(event.personId, []);
      eventsByPerson.get(event.personId).push(event);
    }
    return { people, sources, dossiers, eventsByPerson };
  }

  function closeVault() {
    state.vault = null;
    state.tab = "tree";
    state.selectedPersonId = null;
    state.selectedDossierId = null;
    state.selectedSourceId = null;
    state.rootId = null;
    state.zoom = 1;
    state.personSearch = "";
    $("personSearch").value = "";
    $("startError").classList.add("hidden");
    $("startError").textContent = "";
    render();
  }

  function setTab(tab) {
    if (!state.vault) return;
    state.tab = tab;
    if (tab === "tree") {
      state.selectedDossierId = null;
      state.selectedSourceId = null;
      if (!state.selectedPersonId) state.selectedPersonId = state.rootId;
    } else if (tab === "documents") {
      state.selectedPersonId = null;
      state.selectedSourceId = null;
    } else if (tab === "sources") {
      state.selectedPersonId = null;
      state.selectedDossierId = null;
    } else {
      state.selectedPersonId = null;
      state.selectedDossierId = null;
      state.selectedSourceId = null;
    }
    render();
  }

  function selectPerson(personId) {
    if (!state.vault || !state.vault.maps.people.has(personId)) return;
    state.tab = "tree";
    state.selectedPersonId = personId;
    state.selectedDossierId = null;
    state.selectedSourceId = null;
    render();
  }

  function selectDossier(dossierId) {
    if (!state.vault || !state.vault.maps.dossiers.has(dossierId)) return;
    state.tab = "documents";
    state.selectedDossierId = dossierId;
    state.selectedPersonId = null;
    state.selectedSourceId = null;
    render();
  }

  function selectSource(sourceId) {
    if (!state.vault || !state.vault.maps.sources.has(sourceId)) return;
    state.tab = "sources";
    state.selectedSourceId = sourceId;
    state.selectedPersonId = null;
    state.selectedDossierId = null;
    render();
  }

  function handleWorkspaceClick(event) {
    const personTarget = event.target.closest("[data-person-id]");
    if (personTarget) {
      event.preventDefault();
      selectPerson(personTarget.dataset.personId);
      return;
    }
    const dossierTarget = event.target.closest("[data-dossier-id]");
    if (dossierTarget) {
      event.preventDefault();
      selectDossier(dossierTarget.dataset.dossierId);
      return;
    }
    const sourceTarget = event.target.closest("[data-source-id]");
    if (sourceTarget) {
      event.preventDefault();
      selectSource(sourceTarget.dataset.sourceId);
    }
  }

  function renderSidebar() {
    const index = state.vault.index;
    const people = Core.searchPeople(index, state.personSearch);
    $("peopleList").innerHTML = people.length
      ? people.map((person) => `
        <button type="button" class="person-item${person.id === state.selectedPersonId ? " active" : ""}" data-person-id="${esc(person.id)}">
          <span class="person-name"><span class="conf conf-${esc(person.confidence)}"></span>${esc(person.displayName || "NN")}</span>
          <span class="person-dates">${esc(Core.lifeDates(person))}</span>
        </button>`).join("")
      : `<div class="empty"><strong>Brak osób</strong>Zmień frazę wyszukiwania.</div>`;
    $("stats").textContent =
      `${index.people.length} osób · ${index.relationships.length} relacji · ` +
      `${index.events.length} wydarzeń · ${index.sources.length} źródeł · ${index.dossiers.length} dokumentów`;
  }

  function renderToolbar() {
    const index = state.vault.index;
    const maps = state.vault.maps;
    document.querySelectorAll(".tab").forEach((tab) => {
      const active = tab.dataset.tab === state.tab;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-selected", String(active));
    });
    $("treeControls").classList.toggle("hidden", state.tab !== "tree");
    $("docControls").classList.toggle(
      "hidden",
      !(state.tab === "documents" && state.selectedDossierId)
    );
    const select = $("rootSelect");
    const people = Core.sortPeople(index.people);
    if (!people.length) {
      select.innerHTML = '<option value="">—</option>';
      select.disabled = true;
      state.rootId = null;
      return;
    }
    select.disabled = false;
    if (!maps.people.has(state.rootId)) state.rootId = Core.defaultRootId(index);
    if (state.tab === "tree" && !state.selectedPersonId && state.rootId) {
      state.selectedPersonId = state.rootId;
    }
    select.innerHTML = people
      .map((person) => `<option value="${esc(person.id)}"${person.id === state.rootId ? " selected" : ""}>${esc(person.displayName || "NN")}</option>`)
      .join("");
  }

  function renderBanner() {
    const report = state.vault.report;
    const banner = $("banner");
    if (report.errors.length) {
      banner.className = "banner error";
      banner.textContent =
        `Walidacja: ${report.errors.length} błędów i ${report.warnings.length} ostrzeżeń. ` +
        "Szczegóły w zakładce Walidacja.";
    } else if (report.warnings.length) {
      banner.className = "banner warning";
      banner.textContent =
        `Walidacja: ${report.warnings.length} ostrzeżeń. Szczegóły w zakładce Walidacja.`;
    } else {
      banner.className = "banner hidden";
      banner.textContent = "";
    }
  }

  function renderMain() {
    if (state.tab === "tree") {
      $("mainView").innerHTML = renderTreeView();
    } else if (state.tab === "documents") {
      $("mainView").innerHTML = renderDocumentsView();
    } else if (state.tab === "sources") {
      $("mainView").innerHTML = renderSourcesView();
    } else {
      $("mainView").innerHTML = renderValidationView();
    }
  }

  function renderTreeView() {
    const index = state.vault.index;
    const maps = state.vault.maps;
    if (!index.people.length) {
      return '<div class="empty"><strong>Brak osób</strong>Vault nie zawiera jeszcze żadnych osób.</div>';
    }
    if (!state.rootId || !maps.people.has(state.rootId)) {
      state.rootId = Core.defaultRootId(index);
    }
    const layout = Core.layoutTree(index, state.rootId);
    if (!layout) {
      return '<div class="empty"><strong>Brak drzewa</strong>Nie udało się zbudować widoku od wybranego korzenia.</div>';
    }
    const svgPaths = layout.paths.map((path) => `<path d="${path}"/>`).join("");
    const cards = layout.nodes.map((node) => {
      const person = maps.people.get(node.id);
      if (!person) return "";
      const spouses = spouseNames(person.id);
      const selected = person.id === state.selectedPersonId ? " selected" : "";
      const left = node.cx - Core.TREE_CARD_WIDTH / 2;
      return `
        <button type="button" class="tree-card${selected}" data-person-id="${esc(person.id)}"
          style="left:${left}px;top:${node.y}px" title="${esc(person.displayName || "NN")}">
          <span class="tree-name"><span class="conf conf-${esc(person.confidence)}"></span>${esc(person.displayName || "NN")}</span>
          <span class="tree-dates">${esc(Core.lifeDates(person))}</span>
          <span class="tree-spouses">${spouses ? "⚭ " + esc(spouses) : "⚭ —"}</span>
        </button>`;
    }).join("");
    const width = layout.width;
    const height = layout.height;
    return `
      <div class="tree-viewport">
        <div class="tree-stage" style="width:${width * state.zoom}px;height:${height * state.zoom}px">
          <div class="tree-canvas" style="width:${width}px;height:${height}px;transform:scale(${state.zoom})">
            <svg class="tree-svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">${svgPaths}</svg>
            ${cards}
          </div>
        </div>
      </div>`;
  }

  function spouseNames(personId) {
    const index = state.vault.index;
    const maps = state.vault.maps;
    const names = [];
    for (const relationship of index.relationships) {
      if (relationship.type !== "spouse") continue;
      let otherId = null;
      if (relationship.personA === personId) otherId = relationship.personB;
      else if (relationship.personB === personId) otherId = relationship.personA;
      if (!otherId) continue;
      const other = maps.people.get(otherId);
      if (other) names.push(other.displayName || "NN");
    }
    return [...new Set(names)].join(", ");
  }

  function subjectNames(dossier) {
    const maps = state.vault.maps;
    const names = dossier.subjectIds
      .map((id) => maps.people.get(id))
      .filter(Boolean)
      .map((person) => person.displayName || "NN");
    return names.length ? names.join(", ") : "bez powiązanych osób";
  }

  function renderDocumentsView() {
    const maps = state.vault.maps;
    const dossiers = [...maps.dossiers.values()].sort((a, b) =>
      String(a.title || "").localeCompare(String(b.title || ""), "pl")
    );
    if (!state.selectedDossierId) {
      if (!dossiers.length) {
        return '<div class="empty"><strong>Brak dokumentów</strong>Vault nie zawiera jeszcze dokumentów Markdown.</div>';
      }
      const items = dossiers.map((dossier) => `
        <button type="button" class="doc-item" data-dossier-id="${esc(dossier.id)}">
          <span class="doc-title">${esc(dossier.title)}</span>
          <span class="doc-meta">${esc(KIND_PL[dossier.kind] || dossier.kind)} · ${esc(subjectNames(dossier))} · ${esc(PRIVACY_PL[dossier.privacy] || dossier.privacy)}</span>
          ${(dossier.tags || []).length ? `<span class="tags">${dossier.tags.map((tag) => `<span class="tag">${esc(tag)}</span>`).join("")}</span>` : ""}
        </button>`).join("");
      return `<div class="panel"><div class="panel-head"><h2>Dokumenty</h2><span class="muted">${dossiers.length} dokumentów</span></div><div class="doc-list">${items}</div></div>`;
    }
    const dossier = maps.dossiers.get(state.selectedDossierId);
    if (!dossier) {
      return '<div class="empty"><strong>Brak dokumentu</strong>Wybrany dokument nie istnieje w indeksie.</div>';
    }
    const entry = state.vault.files.get(dossier.file);
    const subjects = dossier.subjectIds
      .map((id) => personLink(id))
      .join(" ");
    const tags = (dossier.tags || []).length
      ? `<span class="tags">${dossier.tags.map((tag) => `<span class="tag">${esc(tag)}</span>`).join("")}</span>`
      : "";
    const content = entry
      ? Core.renderMarkdown(entry.text)
      : '<p class="error">Brak pliku Markdown wskazanego w indeksie.</p>';
    return `
      <article class="document-reader">
        <header class="doc-header">
          <div class="eyebrow">${esc(KIND_PL[dossier.kind] || dossier.kind)}</div>
          <h2>${esc(dossier.title)}</h2>
          <div class="doc-meta">${subjects ? `Osoby: ${subjects}` : "Bez powiązanych osób"}</div>
          ${tags}
        </header>
        <div class="markdown">${content}</div>
      </article>`;
  }

  function renderSourcesView() {
    const sources = [...state.vault.maps.sources.values()].sort((a, b) =>
      String(a.title || "").localeCompare(String(b.title || ""), "pl")
    );
    if (!sources.length) {
      return '<div class="empty"><strong>Brak źródeł</strong>Vault nie zawiera jeszcze źródeł.</div>';
    }
    const items = sources.map((source) => `
      <button type="button" class="source-item${source.id === state.selectedSourceId ? " active" : ""}" data-source-id="${esc(source.id)}">
        <span class="source-title">${esc(source.title || "(bez tytułu)")}</span>
        <span class="source-meta">${esc([source.author, source.date].filter(Boolean).join(" · ") || "brak autora i daty")}</span>
      </button>`).join("");
    return `<div class="panel"><div class="panel-head"><h2>Źródła</h2><span class="muted">${sources.length} źródeł</span></div><div class="source-list">${items}</div></div>`;
  }

  function renderValidationView() {
    const report = state.vault.report;
    const sections = [];
    if (!report.errors.length && !report.warnings.length) {
      sections.push('<div class="success">Vault przeszedł walidację: brak błędów i ostrzeżeń.</div>');
    }
    if (report.errors.length) {
      sections.push(
        `<h3>Błędy (${report.errors.length})</h3><ul class="error-list">` +
        report.errors.map((error) => `<li>${esc(error)}</li>`).join("") +
        "</ul>"
      );
    }
    if (report.warnings.length) {
      sections.push(
        `<h3>Ostrzeżenia (${report.warnings.length})</h3><ul class="warning-list">` +
        report.warnings.map((warning) => `<li>${esc(warning)}</li>`).join("") +
        "</ul>"
      );
    }
    return `<div class="panel validation"><div class="panel-head"><h2>Walidacja</h2><span class="muted">${esc(state.vault.name)}</span></div>${sections.join("")}</div>`;
  }

  function renderInspector() {
    const section = $("inspector");
    if (state.tab === "tree" && state.selectedPersonId) {
      section.innerHTML = renderPersonInspector(state.selectedPersonId);
      return;
    }
    if (state.tab === "documents" && state.selectedDossierId) {
      section.innerHTML = renderDossierInspector(state.selectedDossierId);
      return;
    }
    if (state.tab === "sources" && state.selectedSourceId) {
      section.innerHTML = renderSourceInspector(state.selectedSourceId);
      return;
    }
    let message = "Wybierz element, aby zobaczyć szczegóły.";
    if (state.tab === "tree") message = "Kliknij kartę osoby na drzewie lub wybierz osobę z listy.";
    else if (state.tab === "documents") message = "Wybierz dokument z listy.";
    else if (state.tab === "sources") message = "Wybierz źródło z listy.";
    else message = "Raport walidacji jest widoczny w głównym panelu.";
    section.innerHTML = `<div class="empty">${esc(message)}</div>`;
  }

  function personLink(personId) {
    const maps = state.vault.maps;
    const person = maps.people.get(personId);
    if (!person) return `<span class="muted">${esc(personId)}</span>`;
    return `<button type="button" class="link-button" data-person-id="${esc(personId)}">${esc(person.displayName || "NN")}</button>`;
  }

  function sourceLink(sourceId) {
    const maps = state.vault.maps;
    const source = maps.sources.get(sourceId);
    if (!source) return `<span class="muted">${esc(sourceId)}</span>`;
    return `<button type="button" class="link-button" data-source-id="${esc(sourceId)}">${esc(source.title || "(bez tytułu)")}</button>`;
  }

  function dossierLink(dossierId) {
    const maps = state.vault.maps;
    const dossier = maps.dossiers.get(dossierId);
    if (!dossier) return `<span class="muted">${esc(dossierId)}</span>`;
    return `<button type="button" class="link-button" data-dossier-id="${esc(dossierId)}">${esc(dossier.title)}</button>`;
  }

  function sourceLinks(sourceIds) {
    if (!sourceIds || !sourceIds.length) return "";
    return `<span class="muted">Źródła: </span>${sourceIds.map(sourceLink).join(", ")}`;
  }

  function eventSummary(event) {
    if (!event) return "—";
    const date = Core.formatDate(event.date);
    const place = event.place ? `<span class="fact-place">${esc(event.place)}</span>` : "";
    return `${esc(date)}${place}`;
  }

  function renderPersonInspector(personId) {
    const index = state.vault.index;
    const maps = state.vault.maps;
    const person = maps.people.get(personId);
    if (!person) {
      return '<div class="empty">Nie znaleziono osoby.</div>';
    }
    const altNames = (person.altNames || []).length
      ? `<p class="muted">Inne nazwiska: ${esc(person.altNames.join(", "))}</p>`
      : "";
    const notes = person.notes
      ? `<section class="inspector-section"><h3>Notatki</h3><p class="note">${esc(person.notes)}</p></section>`
      : "";
    const parents = index.relationships
      .filter((relationship) => relationship.type === "parent-child" && relationship.child === personId)
      .map((relationship) => ({
        person: maps.people.get(relationship.parent),
        label: PARENT_PL[relationship.qualifier] || relationship.qualifier,
      }))
      .filter((row) => row.person);
    const children = index.relationships
      .filter((relationship) => relationship.type === "parent-child" && relationship.parent === personId)
      .map((relationship) => ({
        person: maps.people.get(relationship.child),
        label: PARENT_PL[relationship.qualifier] || relationship.qualifier,
      }))
      .filter((row) => row.person);
    const spouses = index.relationships
      .filter((relationship) => relationship.type === "spouse" && (relationship.personA === personId || relationship.personB === personId))
      .map((relationship) => {
        const otherId = relationship.personA === personId ? relationship.personB : relationship.personA;
        return {
          person: maps.people.get(otherId),
          label: SPOUSE_PL[relationship.status] || relationship.status,
        };
      })
      .filter((row) => row.person);
    const relationRows = (rows) =>
      rows.length
        ? rows.map((row) => `<div class="relation-row"><button type="button" class="link-button" data-person-id="${esc(row.person.id)}">${esc(row.person.displayName || "NN")}</button><span class="muted">${esc(row.label)}</span></div>`).join("")
        : '<span class="muted">Brak.</span>';
    const relations = (parents.length || children.length || spouses.length)
      ? `<section class="inspector-section"><h3>Relacje</h3>
          <div class="relation-list">
            ${parents.length ? `<div><span class="muted">Rodzice</span>${relationRows(parents)}</div>` : ""}
            ${children.length ? `<div><span class="muted">Dzieci</span>${relationRows(children)}</div>` : ""}
            ${spouses.length ? `<div><span class="muted">Małżonkowie</span>${relationRows(spouses)}</div>` : ""}
          </div>
        </section>`
      : '<section class="inspector-section"><h3>Relacje</h3><span class="muted">Brak zarejestrowanych relacji.</span></section>';
    const events = [...(maps.eventsByPerson.get(personId) || [])].sort((a, b) => {
      const ay = a.date && a.date.year ? a.date.year : 9999;
      const by = b.date && b.date.year ? b.date.year : 9999;
      return ay - by;
    });
    const eventHtml = events.length
      ? events.map((event) => `
          <div class="event">
            <div class="event-date">${esc(Core.formatEventDate(event.date))}</div>
            <span class="event-title">${esc(event.title || EVENT_PL[event.type] || event.type)}</span>
            ${event.place ? `<div class="event-description">${esc(event.place)}</div>` : ""}
            ${event.description ? `<div class="event-description">${esc(event.description)}</div>` : ""}
            ${(event.sources || []).length ? `<div class="event-sources">${sourceLinks(event.sources)}</div>` : ""}
          </div>`).join("")
      : '<span class="muted">Brak wydarzeń.</span>';
    const sourceList = (person.sources || []).length
      ? `<div class="inline-list">${person.sources.map(sourceLink).join("")}</div>`
      : '<span class="muted">Brak źródeł.</span>';
    const personDossiers = index.dossiers
      .filter((dossier) => dossier.subjectIds.includes(personId))
      .sort((a, b) => String(a.title || "").localeCompare(String(b.title || ""), "pl"));
    const documentList = personDossiers.length
      ? `<div class="document-list">${personDossiers.map((dossier) => `
          <button type="button" class="link-button" data-dossier-id="${esc(dossier.id)}">${esc(dossier.title)}</button>`).join("")}</div>`
      : '<span class="muted">Brak powiązanych dokumentów.</span>';
    return `
      <div class="eyebrow">Osoba</div>
      <h2 class="inspector-title">${esc(person.displayName || "NN")}</h2>
      <div class="chips">
        <span class="chip"><span class="conf conf-${esc(person.confidence)}"></span>${esc(CONF_PL[person.confidence] || person.confidence)}</span>
        <span class="chip">${esc(SEX_PL[person.sex] || person.sex)}</span>
      </div>
      ${altNames}
      <section class="inspector-section">
        <h3>Fakty</h3>
        <dl class="facts">
          <dt>Urodzenie</dt><dd>${eventSummary(person.birth)}</dd>
          <dt>Śmierć</dt><dd>${eventSummary(person.death)}</dd>
          <dt>Pochówek</dt><dd>${eventSummary(person.burial)}</dd>
          <dt>Zawody</dt><dd>${(person.occupations || []).length ? esc(person.occupations.join(", ")) : "—"}</dd>
        </dl>
      </section>
      ${notes}
      ${relations}
      <section class="inspector-section"><h3>Chronologia</h3><div class="event-list">${eventHtml}</div></section>
      <section class="inspector-section"><h3>Źródła</h3>${sourceList}</section>
      <section class="inspector-section"><h3>Dokumenty</h3>${documentList}</section>`;
  }

  function renderDossierInspector(dossierId) {
    const maps = state.vault.maps;
    const dossier = maps.dossiers.get(dossierId);
    if (!dossier) return '<div class="empty">Nie znaleziono dokumentu.</div>';
    const subjects = dossier.subjectIds.length
      ? `<div class="inline-list">${dossier.subjectIds.map(personLink).join("")}</div>`
      : '<span class="muted">Brak powiązanych osób.</span>';
    const sources = (dossier.sources || []).length
      ? `<div class="inline-list">${dossier.sources.map(sourceLink).join("")}</div>`
      : '<span class="muted">Brak źródeł.</span>';
    const tags = (dossier.tags || []).length
      ? `<div class="tags">${dossier.tags.map((tag) => `<span class="tag">${esc(tag)}</span>`).join("")}</div>`
      : "";
    return `
      <div class="eyebrow">Dokument</div>
      <h2 class="inspector-title">${esc(dossier.title)}</h2>
      <div class="chips">
        <span class="chip">${esc(KIND_PL[dossier.kind] || dossier.kind)}</span>
        <span class="chip"><span class="conf conf-${esc(dossier.confidence)}"></span>${esc(CONF_PL[dossier.confidence] || dossier.confidence)}</span>
        <span class="chip">${esc(PRIVACY_PL[dossier.privacy] || dossier.privacy)}</span>
      </div>
      ${tags}
      <section class="inspector-section"><h3>Osoby</h3>${subjects}</section>
      <section class="inspector-section"><h3>Źródła</h3>${sources}</section>
      <section class="inspector-section">
        <h3>Plik</h3>
        <p class="muted">${esc(dossier.file)}</p>
        <p class="muted">Rozmiar: ${esc(dossier.sizeBytes)} B</p>
        <p class="muted">Aktualizacja: ${esc(dossier.updatedAt || "—")}</p>
      </section>`;
  }

  function renderSourceInspector(sourceId) {
    const index = state.vault.index;
    const maps = state.vault.maps;
    const source = maps.sources.get(sourceId);
    if (!source) return '<div class="empty">Nie znaleziono źródła.</div>';
    const url = Core.safeUrl(source.url);
    const urlHtml = url
      ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(url)}</a>`
      : (source.url ? esc(source.url) : "—");
    const linkedPeople = index.people.filter((person) => (person.sources || []).includes(sourceId));
    const linkedDossiers = index.dossiers.filter((dossier) => (dossier.sources || []).includes(sourceId));
    const linkedEvents = index.events.filter((event) => (event.sources || []).includes(sourceId));
    const people = linkedPeople.length
      ? `<div class="inline-list">${linkedPeople.map((person) => personLink(person.id)).join("")}</div>`
      : '<span class="muted">Brak.</span>';
    const dossiers = linkedDossiers.length
      ? `<div class="inline-list">${linkedDossiers.map((dossier) => dossierLink(dossier.id)).join("")}</div>`
      : '<span class="muted">Brak.</span>';
    const events = linkedEvents.length
      ? linkedEvents.map((event) => `<div class="relation-row">${esc(event.title || EVENT_PL[event.type] || event.type)} <span class="muted">${esc(Core.formatEventDate(event.date))}</span></div>`).join("")
      : '<span class="muted">Brak.</span>';
    return `
      <div class="eyebrow">Źródło</div>
      <h2 class="inspector-title">${esc(source.title || "(bez tytułu)")}</h2>
      <dl class="facts">
        <dt>Autor</dt><dd>${source.author ? esc(source.author) : "—"}</dd>
        <dt>Publikacja</dt><dd>${source.publication ? esc(source.publication) : "—"}</dd>
        <dt>Data</dt><dd>${source.date ? esc(source.date) : "—"}</dd>
        <dt>Dostęp</dt><dd>${source.accessed ? esc(source.accessed) : "—"}</dd>
        <dt>URL</dt><dd>${urlHtml}</dd>
        <dt>Cytowanie</dt><dd>${source.citation ? esc(source.citation) : "—"}</dd>
      </dl>
      ${source.notes ? `<section class="inspector-section"><h3>Notatki</h3><p class="note">${esc(source.notes)}</p></section>` : ""}
      <section class="inspector-section"><h3>Osoby</h3>${people}</section>
      <section class="inspector-section"><h3>Dokumenty</h3>${dossiers}</section>
      <section class="inspector-section"><h3>Wydarzenia</h3><div class="relation-list">${events}</div></section>`;
  }
})();

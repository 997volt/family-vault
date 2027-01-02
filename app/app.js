/* Family Vault — local browser editor (Phase 3). No user data lives here. */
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
  const RESEARCH_STATUS_PL = {
    open: "otwarte",
    in_progress: "w toku",
    resolved: "rozstrzygnięte",
    rejected: "odrzucone",
  };
  const SEARCH_OUTCOME_PL = {
    found: "znaleziono",
    no_match: "brak wyniku",
    partial: "częściowo",
    blocked: "zablokowane",
    error: "błąd",
  };
  const SEARCH_SCOPE_PL = {
    person: "osoba",
    family: "rodzina",
    place: "miejsce",
    collection: "kolekcja",
  };
  const SEARCH_PERFORMED_BY_PL = {
    user: "użytkownik",
    agent: "agent",
    unknown: "nieznany",
  };
  const LINK_STATUS_PL = {
    unknown: "nieznany",
    alive: "aktywny",
    dead: "martwy",
    changed: "zmieniony",
  };
  const CAPTURE_METHOD_PL = {
    browser_pdf: "PDF z przeglądarki",
    browser_screenshot: "zrzut ekranu",
    text_copy: "zapis tekstu",
    html_save: "zapis HTML",
    manual_upload: "import ręczny",
    other: "inny",
  };
  const DATEQ_PL = {
    exact: "dokładna",
    approx: "około",
    before: "przed",
    after: "po",
    unknown: "nieznana",
  };
  const DATE_QUALIFIERS = ["exact", "approx", "before", "after", "unknown"];
  const EVENT_PL = {
    residence: "miejsce zamieszkania",
    education: "edukacja",
    military: "służba wojskowa",
    occupation: "praca / zawód",
    transport: "transport",
    migration: "migracja",
    other: "inne",
  };
  const VALIDATION_KIND_PL = {
    person: "Osoba",
    relationship: "Relacja",
    event: "Wydarzenie",
    source: "Źródło",
    dossier: "Dokument",
    media: "Media",
    research: "Badanie",
    search: "Kwerenda",
  };
  const VALIDATION_FIELD_PL = {
    schema: "schemat",
    revision: "rewizja",
    meta: "metadane",
    people: "osoby",
    relationships: "relacje",
    events: "wydarzenia",
    sources: "źródła",
    dossiers: "dokumenty",
    media: "media",
    research: "badania",
    searches: "kwerendy",
    search: "kwerenda",
    provider: "serwis",
    collection: "zbiór",
    scope: "zakres",
    researchIds: "badania",
    query: "zapytanie",
    raw: "zapis zapytania",
    names: "nazwiska",
    places: "miejsca",
    dateFrom: "rok od",
    dateTo: "rok do",
    filters: "filtry",
    queryKey: "klucz zapytania",
    performedAt: "data wykonania",
    performedBy: "wykonawca",
    outcome: "wynik",
    blockedReason: "powód blokady",
    resultSummary: "podsumowanie wyniku",
    coverageNote: "uwaga o pokryciu",
    sourceIds: "źródła",
    reviewAfter: "sprawdzić po",
    retryOf: "powtórzenie kwerendy",
    role: "rola",
    capturedAt: "data wykonania kopii",
    capturedUrl: "adres w chwili kopiowania",
    captureMethod: "metoda kopiowania",
    captureNote: "notatka o kopii",
    linkStatus: "status linku",
    linkCheckedAt: "data sprawdzenia linku",
    id: "identyfikator",
    displayName: "nazwa wyświetlana",
    altNames: "inne nazwiska",
    sex: "płeć",
    confidence: "pewność",
    occupations: "zawody",
    notes: "notatki",
    birth: "urodzenie",
    death: "śmierć",
    burial: "pochówek",
    date: "data",
    text: "opis daty",
    year: "rok",
    month: "miesiąc",
    day: "dzień",
    qualifier: "kwalifikator",
    place: "miejsce",
    note: "notatka",
    title: "tytuł",
    author: "autor",
    publication: "publikacja",
    url: "URL",
    citation: "cytowanie",
    accessed: "data dostępu",
    file: "plik",
    contentHash: "suma kontrolna",
    sizeBytes: "rozmiar",
    contentType: "typ MIME",
    personId: "osoba",
    subjectIds: "osoby",
    dossierIds: "dokumenty",
    question: "pytanie",
    hypothesis: "hipoteza",
    status: "status",
    kind: "typ",
    privacy: "prywatność",
    tags: "tagi",
    parent: "rodzic",
    child: "dziecko",
    personA: "osoba A",
    personB: "osoba B",
    createdAt: "data utworzenia",
    updatedAt: "data aktualizacji",
  };
  const VALIDATION_ID_KINDS = {
    p: "person",
    r: "relationship",
    e: "event",
    s: "source",
    d: "dossier",
    m: "media",
    q: "research",
    w: "search",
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
    searchQuery: "",
    mediaUrls: new Map(),
    undoStack: [],
    redoStack: [],
    restoringHistory: false,
    peopleLimit: 200,
    documentLimit: 200,
    searchLimit: 100,
    ledgerPerson: "",
    ledgerProvider: "",
    ledgerOutcome: "",
    linkReviewFilter: "all",
    snapshotSourceId: "",
    dirty: false,
  };
  let toastTimer = null;
  let searchTimer = null;
  let saving = false;
  let editorReturnFocus = null;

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
    $("btnOpenZip").addEventListener("click", openZipPicker);
    $("btnStartZip").addEventListener("click", openZipPicker);
    $("btnStartFolder").addEventListener("click", openFolderPicker);
    $("btnNewVault").addEventListener("click", createNewVault);
    $("btnSave").addEventListener("click", saveVault);
    $("btnExportZip").addEventListener("click", openExportDialog);
    $("btnUndo").addEventListener("click", undoVault);
    $("btnRedo").addEventListener("click", redoVault);
    document.addEventListener("keydown", (event) => {
      if (!state.vault) return;
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        if (state.tab !== "search") setTab("search");
        const search = $("fullSearch");
        if (search) search.focus();
        return;
      }
      if (!(event.ctrlKey || event.metaKey) || event.key.toLowerCase() !== "z") return;
      if ($("editorDialog").open) return;
      const target = event.target;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.tagName === "SELECT" || target.isContentEditable)) return;
      event.preventDefault();
      if (event.shiftKey) redoVault();
      else undoVault();
    });
    $("btnNewPerson").addEventListener("click", () => openPersonEditor(null));
    $("btnClose").addEventListener("click", closeVault);
    $("zipInput").addEventListener("change", openZipFile);
    $("folderInput").addEventListener("change", openFolderFiles);
    $("mdInput").addEventListener("change", importMarkdownFile);
    $("mediaInput").addEventListener("change", importMediaFiles);
    $("snapshotInput").addEventListener("change", importSnapshotFiles);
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
    document.querySelector(".tabs").addEventListener("keydown", (event) => {
      if (!state.vault) return;
      const tabs = Array.from(document.querySelectorAll(".tab"));
      const current = tabs.findIndex((tab) => tab.dataset.tab === state.tab);
      if (current < 0) return;
      let next = null;
      if (event.key === "ArrowRight") next = (current + 1) % tabs.length;
      else if (event.key === "ArrowLeft") next = (current - 1 + tabs.length) % tabs.length;
      else if (event.key === "Home") next = 0;
      else if (event.key === "End") next = tabs.length - 1;
      if (next === null) return;
      event.preventDefault();
      const target = tabs[next];
      setTab(target.dataset.tab);
      target.focus();
    });
    $("workspace").addEventListener("click", handleWorkspaceClick);
    $("workspace").addEventListener("input", handleWorkspaceInput);
    const dialog = $("editorDialog");
    document.querySelectorAll(".tab").forEach((tab) => tab.setAttribute("aria-controls", "mainView"));
    dialog.addEventListener("close", () => {
      // A dialog can be closed and immediately reopened to show a report.
      // The close event is dispatched asynchronously, so ignore it if the
      // dialog has already been reopened; otherwise its content would be
      // wiped while the new modal is open.
      if (dialog.open) return;
      dialog.innerHTML = "";
      if (editorReturnFocus && document.contains(editorReturnFocus)) editorReturnFocus.focus();
      editorReturnFocus = null;
    });
    dialog.addEventListener("input", (event) => {
      if (event.target && event.target.id) clearFieldError(event.target.id);
    });
    dialog.addEventListener("change", (event) => {
      if (event.target && event.target.id) clearFieldError(event.target.id);
    });
    dialog.addEventListener("keydown", (event) => {
      if (event.key !== "Tab") return;
      const focusable = Array.from(dialog.querySelectorAll(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
      )).filter((element) => !element.hidden);
      if (!focusable.length) {
        event.preventDefault();
        return;
      }
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    });
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) closeEditor();
    });
    window.addEventListener("beforeunload", (event) => {
      if (state.dirty) {
        event.preventDefault();
        event.returnValue = "";
      }
    });
  }

  function esc(value) {
    return Core.escapeHtml(value);
  }

  function clone(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function plural(count, one, few, many) {
    return Core.polishPlural(count, one, few, many);
  }

  function confirmDiscardChanges() {
    if (!state.vault || !state.dirty) return true;
    return window.confirm("Masz niezapisane zmiany. Odrzucić je i kontynuować?");
  }

  function render() {
    const hasVault = Boolean(state.vault);
    $("startScreen").classList.toggle("hidden", hasVault);
    $("workspace").classList.toggle("hidden", !hasVault);
    $("btnClose").classList.toggle("hidden", !hasVault);
    const canSaveInPlace = hasVault && Boolean(state.vault.handle);
    $("btnSave").classList.toggle("hidden", !canSaveInPlace);
    $("btnExportZip").classList.toggle("hidden", !hasVault);
    $("btnUndo").classList.toggle("hidden", !hasVault);
    $("btnRedo").classList.toggle("hidden", !hasVault);
    $("btnUndo").disabled = !hasVault || state.undoStack.length <= 1;
    $("btnRedo").disabled = !hasVault || state.redoStack.length === 0;
    $("dirtyBadge").classList.toggle("hidden", !hasVault || !state.dirty);
    $("sourceBadge").classList.toggle("hidden", !hasVault);
    if (!hasVault) {
      $("sourceBadge").textContent = "";
      return;
    }
    $("btnSave").textContent = "Zapisz";
    $("btnSave").disabled = !state.dirty;
    $("sourceBadge").textContent = `${state.vault.sourceLabel}: ${state.vault.name}`;
    renderSidebar();
    renderToolbar();
    renderBanner();
    renderMain();
    renderInspector();
    if (state.tab === "tree" && state.selectedPersonId) {
      window.requestAnimationFrame(centerSelectedTreeCard);
    }
  }

  function centerSelectedTreeCard() {
    if (!state.vault || state.tab !== "tree") return;
    const viewport = $("mainView").querySelector(".tree-viewport");
    const card = viewport ? viewport.querySelector(".tree-card.selected") : null;
    if (!viewport || !card) return;
    const viewportRect = viewport.getBoundingClientRect();
    const cardRect = card.getBoundingClientRect();
    const deltaX = (cardRect.left + cardRect.width / 2) - (viewportRect.left + viewportRect.width / 2);
    const deltaY = (cardRect.top + cardRect.height / 2) - (viewportRect.top + viewportRect.height / 2);
    viewport.scrollLeft += deltaX;
    viewport.scrollTop += deltaY;
  }

  function revealInspectorIfStacked() {
    window.requestAnimationFrame(() => {
      const inspector = $("inspector");
      if (!inspector) return;
      if (inspector.getBoundingClientRect().top < window.innerHeight - 1) return;
      const reduceMotion = window.matchMedia &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      inspector.scrollIntoView({
        behavior: reduceMotion ? "auto" : "smooth",
        block: "start",
      });
    });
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

  function openZipPicker() {
    if (!confirmDiscardChanges()) return;
    $("zipInput").click();
  }

  function openFolderPicker() {
    if (!confirmDiscardChanges()) return;
    $("folderInput").click();
  }

  async function openDirectory() {
    if (!confirmDiscardChanges()) return;
    clearStartError();
    if (typeof window.showDirectoryPicker === "function") {
      try {
        const handle = await window.showDirectoryPicker({ mode: "readwrite" });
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

  async function readMediaFiles(handle) {
    const files = new Map();
    try {
      const mediaDirectory = await handle.getDirectoryHandle("media");
      for await (const idEntry of mediaDirectory.values()) {
        if (idEntry.kind !== "directory") continue;
        for await (const fileEntry of idEntry.values()) {
          if (fileEntry.kind !== "file") continue;
          const file = await fileEntry.getFile();
          const bytes = new Uint8Array(await file.arrayBuffer());
          files.set(`media/${idEntry.name}/${fileEntry.name}`, { text: "", bytes });
        }
      }
    } catch (error) {
      if (error.name !== "NotFoundError") throw error;
    }
    return files;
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
    for (const [path, entry] of await readMediaFiles(handle)) {
      files.set(path, entry);
    }
    const backups = await readBackupEntries(handle);
    await loadVaultData({
      indexText,
      files,
      name: handle.name || "vault",
      sourceLabel: "Katalog",
      handle,
      backups,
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
        if (entry.path.startsWith(prefix + "dossiers/") && entry.path.endsWith(".md")) {
          const relative = entry.path.slice(prefix.length);
          const bytes = new Uint8Array(await entry.file.arrayBuffer());
          files.set(relative, { text: Core.decodeUtf8(bytes), bytes });
        } else if (entry.path.startsWith(prefix + "media/")) {
          const relative = entry.path.slice(prefix.length);
          const bytes = new Uint8Array(await entry.file.arrayBuffer());
          files.set(relative, { text: "", bytes });
        }
      }
      const name = prefix ? prefix.replace(/\/$/, "").split("/").pop() : "katalog";
      await loadVaultData({
        indexText,
        files,
        name,
        sourceLabel: "Katalog (edycja w pamięci)",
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
        sourceLabel: "ZIP (edycja w pamięci)",
      });
    } catch (error) {
      showError("Nie udało się otworzyć ZIP-a: " + error.message);
    }
  }

  function normalizePath(path) {
    return String(path || "").replace(/\\/g, "/").replace(/^\.\//, "");
  }

  async function loadVaultData({ indexText, files, name, sourceLabel, handle, backups = [] }) {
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
      report.warnings.push(`Nie udało się policzyć SHA-256 dla ${hashFailures} ${plural(hashFailures, "pliku", "plików", "plików")}.`);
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
      handle: handle || null,
      backups,
      baseIndex: clone(index),
      baseFiles: new Map([...files].map(([path, entry]) => [path, entry.text])),
      baseHashes: new Map(hashes),
      deletedFiles: new Set(),
      searchIndex: null,
    };
    refreshSearchIndex();
    revokeMediaUrls();
    state.tab = "tree";
    state.selectedDossierId = null;
    state.selectedSourceId = null;
    state.personSearch = "";
    state.searchQuery = "";
    $("personSearch").value = "";
    state.rootId = Core.defaultRootId(index);
    state.selectedPersonId = state.rootId;
    state.zoom = 1;
    state.peopleLimit = 200;
    state.documentLimit = 200;
    state.searchLimit = 100;
    state.dirty = false;
    resetHistory();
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
    if (!confirmDiscardChanges()) return;
    revokeMediaUrls();
    state.vault = null;
    state.dirty = false;
    state.undoStack = [];
    state.redoStack = [];
    state.tab = "tree";
    state.selectedPersonId = null;
    state.selectedDossierId = null;
    state.selectedSourceId = null;
    state.rootId = null;
    state.zoom = 1;
    state.personSearch = "";
    state.searchQuery = "";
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
    revealInspectorIfStacked();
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
    const actionTarget = event.target.closest("[data-action]");
    if (actionTarget) {
      event.preventDefault();
      handleAction(actionTarget.dataset.action, actionTarget.dataset);
      return;
    }
    const openTabTarget = event.target.closest("[data-open-tab]");
    if (openTabTarget) {
      event.preventDefault();
      setTab(openTabTarget.dataset.openTab);
      return;
    }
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

  function handleWorkspaceInput(event) {
    if (!state.vault || !event.target) return;
    if (["ledgerPersonFilter", "ledgerProviderFilter", "ledgerOutcomeFilter"].includes(event.target.id)) {
      if (event.target.id === "ledgerPersonFilter") state.ledgerPerson = event.target.value;
      if (event.target.id === "ledgerProviderFilter") state.ledgerProvider = event.target.value;
      if (event.target.id === "ledgerOutcomeFilter") state.ledgerOutcome = event.target.value;
      render();
      return;
    }
    if (event.target.id === "linkReviewFilter") {
      state.linkReviewFilter = event.target.value;
      render();
      return;
    }
    if (event.target.id !== "fullSearch") return;
    state.searchQuery = event.target.value;
    window.clearTimeout(searchTimer);
    searchTimer = window.setTimeout(() => {
      if (!state.vault) return;
      const results = $("searchResults");
      if (results) results.innerHTML = renderSearchResults(state.searchQuery);
    }, 100);
  }

  function markdownTitle(text) {
    const match = /^\s{0,3}#\s+(.+?)\s*#*\s*$/m.exec(text);
    return match ? match[1].trim() : "";
  }

  function showReportDialog(title, body) {
    openEditor(`<div class="dialog-card">
      <div class="dialog-head"><h2>${esc(title)}</h2><button type="button" class="icon-button" data-dialog-cancel aria-label="Zamknij">×</button></div>
      <div class="dialog-body">${body}</div>
      <div class="dialog-actions"><button type="button" class="primary" data-dialog-cancel>Zamknij</button></div>
    </div>`);
  }

  function showImportReport(report) {
    const imported = report.imported.length
      ? `<h3>Zaimportowano (${report.imported.length})</h3><ul>${report.imported.map((item) =>
          `<li>${esc(item.title)} <span class="muted">· ${esc(item.file)}</span></li>`
        ).join("")}</ul>`
      : "";
    const failed = report.failed.length
      ? `<h3>Błędy (${report.failed.length})</h3><ul class="error-list">${report.failed.map((item) =>
          `<li>${esc(item.file)}: ${esc(item.error)}</li>`
        ).join("")}</ul>`
      : "";
    showReportDialog("Raport importu", imported + failed);
  }

  async function importMarkdownBatch(files) {
    if (!window.crypto || !window.crypto.subtle) {
      toast("Import dokumentów wymaga Web Crypto (SHA-256). Otwórz aplikację przez HTTPS albo localhost.");
      return;
    }
    const report = { imported: [], failed: [] };
    for (const file of files) {
      try {
        if (!file.name.toLowerCase().endsWith(".md")) {
          throw new Error("to nie jest plik .md");
        }
        const content = await file.text();
        const title = markdownTitle(content) || file.name.replace(/\.md$/i, "") || "Imported document";
        const id = uniqueId("d");
        const path = `dossiers/${id}.md`;
        const bytes = new TextEncoder().encode(content);
        const hash = await Core.sha256Hex(bytes);
        const now = new Date().toISOString();
        const metadata = {
          id,
          kind: "document",
          title,
          subjectIds: [],
          file: path,
          sources: [],
          tags: [],
          confidence: "unknown",
          privacy: "private",
          contentHash: hash,
          sizeBytes: bytes.length,
          createdAt: now,
          updatedAt: now,
        };
        state.vault.index.dossiers.push(metadata);
        state.vault.files.set(path, { text: content, bytes });
        state.vault.hashes.set(path, hash);
        report.imported.push({ title, file: file.name });
      } catch (error) {
        report.failed.push({ file: file.name, error: error.message });
      }
    }
    if (report.imported.length) {
      state.tab = "documents";
      state.selectedDossierId = null;
      state.selectedPersonId = null;
      state.selectedSourceId = null;
      afterEdit();
    }
    showImportReport(report);
  }

  async function importMarkdownFile(event) {
    const files = Array.from(event.target.files || []);
    event.target.value = "";
    if (!files.length || !state.vault) return;
    if (files.length > 1) {
      await importMarkdownBatch(files);
      return;
    }
    const file = files[0];
    try {
      const content = await file.text();
      const title = markdownTitle(content) || file.name.replace(/\.md$/i, "") || "Imported document";
      openDossierEditor(null, { title, content, kind: "document" });
    } catch (error) {
      toast("Nie udało się odczytać pliku Markdown: " + error.message);
    }
  }

  function revokeMediaUrls() {
    if (!state.mediaUrls) return;
    for (const url of state.mediaUrls.values()) {
      try {
        URL.revokeObjectURL(url);
      } catch (error) {
        // ignore revoke errors
      }
    }
    state.mediaUrls.clear();
  }

  function mediaUrl(media) {
    const entry = state.vault && state.vault.files.get(media.file);
    if (!entry) return "";
    let url = state.mediaUrls.get(media.file);
    if (!url) {
      const blob = new Blob([entry.bytes], { type: media.contentType || "application/octet-stream" });
      url = URL.createObjectURL(blob);
      state.mediaUrls.set(media.file, url);
    }
    return url;
  }

  function inferMediaKind(file) {
    const type = String(file.type || "").toLowerCase();
    const name = String(file.name || "").toLowerCase();
    if (type.startsWith("image/") || /\.(png|jpe?g|gif|webp|bmp|svg)$/i.test(name)) return "image";
    if (type === "application/pdf" || name.endsWith(".pdf")) return "pdf";
    if (type.startsWith("audio/")) return "audio";
    if (type.startsWith("video/")) return "video";
    return "other";
  }

  function safeMediaName(name) {
    const cleaned = String(name || "file").replace(/[^A-Za-z0-9._-]+/g, "_").replace(/^[._]+/, "");
    return cleaned || "file";
  }

  async function importMediaFiles(event) {
    const files = Array.from(event.target.files || []);
    event.target.value = "";
    const dossierId = state.selectedDossierId;
    if (!files.length || !state.vault || !dossierId) return;
    if (!window.crypto || !window.crypto.subtle) {
      toast("Import mediów wymaga Web Crypto (SHA-256). Otwórz aplikację przez HTTPS albo localhost.");
      return;
    }
    const failures = [];
    let imported = 0;
    for (const file of files) {
      try {
        const bytes = new Uint8Array(await file.arrayBuffer());
        const hash = await Core.sha256Hex(bytes);
        const mediaId = uniqueId("m");
        const fileName = safeMediaName(file.name);
        const path = `media/${mediaId}/${fileName}`;
        const now = new Date().toISOString();
        const media = {
          id: mediaId,
          dossierId,
          personId: "",
          sourceId: "",
          title: file.name || fileName,
          file: path,
          kind: inferMediaKind(file),
          description: "",
          privacy: "private",
          contentType: file.type || "",
          contentHash: hash,
          sizeBytes: bytes.length,
          createdAt: now,
          updatedAt: now,
        };
        state.vault.index.media = state.vault.index.media || [];
        state.vault.index.media.push(media);
        state.vault.files.set(path, { text: "", bytes });
        state.vault.hashes.set(path, hash);
        imported += 1;
      } catch (error) {
        failures.push(`${file.name}: ${error.message}`);
      }
    }
    if (imported) {
      afterEdit();
      const persistenceHint = state.vault.handle
        ? "Zapisz vault, aby utrwalić zmiany."
        : "Wyeksportuj ZIP, aby utrwalić zmiany.";
      toast(`Dodano ${imported} ${plural(imported, "plik", "pliki", "plików")} do sekcji media. ${persistenceHint}`);
    }
    if (failures.length) {
      showReportDialog(
        "Nie udało się dodać części mediów",
        `<ul class="error-list">${failures.map((failure) => `<li>${esc(failure)}</li>`).join("")}</ul>`
      );
    }
  }

  function deleteMedia(mediaId) {
    if (!state.vault) return;
    const media = (state.vault.index.media || []).find((item) => item.id === mediaId);
    if (!media) return;
    if (!window.confirm(`Usunąć media „${media.title || media.file}”?`)) return;
    state.vault.index.media = (state.vault.index.media || []).filter((item) => item.id !== mediaId);
    state.vault.files.delete(media.file);
    state.vault.hashes.delete(media.file);
    if (state.vault.baseFiles.has(media.file)) {
      state.vault.deletedFiles.add(media.file);
    }
    const url = state.mediaUrls.get(media.file);
    if (url) {
      URL.revokeObjectURL(url);
      state.mediaUrls.delete(media.file);
    }
    afterEdit();
  }

  function deleteResearch(researchId) {
    if (!state.vault) return;
    const item = (state.vault.index.research || []).find((entry) => entry.id === researchId);
    if (!item) return;
    if (!window.confirm(`Usunąć badanie „${item.question || researchId}”?`)) return;
    state.vault.index.research = (state.vault.index.research || []).filter((entry) => entry.id !== researchId);
    for (const search of state.vault.index.searches || []) {
      search.researchIds = (search.researchIds || []).filter((id) => id !== researchId);
    }
    afterEdit();
  }

  function deleteSearch(searchId) {
    if (!state.vault) return;
    const item = (state.vault.index.searches || []).find((entry) => entry.id === searchId);
    if (!item) return;
    if (!window.confirm(`Usunąć kwerendę „${item.provider || searchId}”?`)) return;
    state.vault.index.searches = (state.vault.index.searches || []).filter((entry) => entry.id !== searchId);
    for (const other of state.vault.index.searches) {
      if (other.retryOf === searchId) other.retryOf = "";
    }
    afterEdit();
  }

  function openSearchEditor(searchId) {
    const existing = searchId
      ? (state.vault.index.searches || []).find((item) => item.id === searchId)
      : null;
    if (searchId && !existing) return;
    const search = existing || {
      provider: "",
      collection: "",
      scope: "person",
      subjectIds: [],
      researchIds: [],
      query: { raw: "", names: [], places: [], dateFrom: null, dateTo: null, filters: {} },
      performedAt: new Date().toISOString(),
      performedBy: "user",
      outcome: "no_match",
      blockedReason: "",
      resultSummary: "",
      coverageNote: "",
      sourceIds: [],
      dossierIds: [],
      reviewAfter: "",
      retryOf: "",
      notes: "",
    };
    const query = search.query || {};
    const otherSearches = (state.vault.index.searches || [])
      .filter((item) => !existing || item.id !== existing.id)
      .sort((a, b) => String(b.performedAt || "").localeCompare(String(a.performedAt || "")));
    const retryOptions = `<option value="">— brak —</option>` + otherSearches.map((item) =>
      `<option value="${esc(item.id)}"${item.id === search.retryOf ? " selected" : ""}>${esc(`${item.provider || "?"} — ${(item.query && item.query.raw) || "(bez zapytania)"} (${item.performedAt || "?"})`)}</option>`
    ).join("");
    const body = `
      <div class="form-grid">
        <div class="field"><label for="ws_provider">Serwis/zbór</label><input id="ws_provider" value="${esc(search.provider || "")}" required></div>
        <div class="field"><label for="ws_collection">Kolekcja (opcjonalnie)</label><input id="ws_collection" value="${esc(search.collection || "")}"></div>
        <div class="field"><label for="ws_scope">Zakres</label><select id="ws_scope">${selectOptions(Object.keys(SEARCH_SCOPE_PL), SEARCH_SCOPE_PL, search.scope || "person")}</select></div>
        <div class="field"><label for="ws_outcome">Wynik</label><select id="ws_outcome">${selectOptions(Object.keys(SEARCH_OUTCOME_PL), SEARCH_OUTCOME_PL, search.outcome || "no_match")}</select></div>
        <div class="field"><label for="ws_performed_by">Wykonawca</label><select id="ws_performed_by">${selectOptions(Object.keys(SEARCH_PERFORMED_BY_PL), SEARCH_PERFORMED_BY_PL, search.performedBy || "user")}</select></div>
        <div class="field"><label for="ws_performed_at">Data wykonania (ISO)</label><input id="ws_performed_at" value="${esc(search.performedAt || "")}"></div>
        <div class="field full"><label for="ws_raw">Zapytanie (zapis dosłowny)</label><input id="ws_raw" value="${esc(query.raw || "")}"></div>
        <div class="field full"><label for="ws_names">Nazwiska/warianty (przecinkami)</label><input id="ws_names" value="${esc((query.names || []).join(", "))}"></div>
        <div class="field full"><label for="ws_places">Miejsca (przecinkami)</label><input id="ws_places" value="${esc((query.places || []).join(", "))}"></div>
        <div class="field"><label for="ws_date_from">Rok od</label><input id="ws_date_from" type="number" value="${esc(query.dateFrom == null ? "" : query.dateFrom)}"></div>
        <div class="field"><label for="ws_date_to">Rok do</label><input id="ws_date_to" type="number" value="${esc(query.dateTo == null ? "" : query.dateTo)}"></div>
        <div class="field full"><label for="ws_filters">Filtry (JSON)</label><textarea id="ws_filters" rows="3">${esc(JSON.stringify(query.filters || {}, null, 2))}</textarea></div>
        <div class="field full"><label for="ws_result_summary">Podsumowanie wyniku</label><textarea id="ws_result_summary" rows="3">${esc(search.resultSummary || "")}</textarea></div>
        <div class="field full"><label for="ws_coverage_note">Uwaga o pokryciu</label><textarea id="ws_coverage_note" rows="2">${esc(search.coverageNote || "")}</textarea></div>
        <div class="field full"><label for="ws_blocked_reason">Powód blokady (jeśli dotyczy)</label><input id="ws_blocked_reason" value="${esc(search.blockedReason || "")}"></div>
        <div class="field"><label for="ws_review_after">Sprawdzić po (RRRR-MM-DD, opcjonalnie)</label><input id="ws_review_after" type="date" value="${esc(search.reviewAfter || "")}"></div>
        <div class="field"><label for="ws_retry_of">Powtórzenie kwerendy</label><select id="ws_retry_of">${retryOptions}</select></div>
        <div class="field full"><label for="ws_notes">Notatki</label><textarea id="ws_notes" rows="3">${esc(search.notes || "")}</textarea></div>
        <div class="field full"><span>Osoby</span>${subjectCheckboxes(search.subjectIds || [], "ws_subjects")}</div>
        <div class="field full"><span>Badania</span>${researchCheckboxes(search.researchIds || [], "ws_research")}</div>
        <div class="field full"><span>Źródła</span>${sourceCheckboxes(search.sourceIds || [], "ws_sources")}</div>
        <div class="field full"><span>Dokumenty</span>${dossierCheckboxes(search.dossierIds || [], "ws_dossiers")}</div>
      </div>`;
    openEditor(formShell(existing ? "Edytuj kwerendę" : "Nowa kwerenda", body, "Zapisz kwerendę"), true);
    $("dialogSave").addEventListener("click", () => {
      const provider = requireText("ws_provider", "Serwis/zbór jest wymagany.");
      if (!provider) return;
      const filtersRaw = textValue("ws_filters");
      let filters = {};
      if (filtersRaw) {
        try {
          filters = JSON.parse(filtersRaw);
        } catch (error) {
          showFieldError("Filtry muszą być poprawnym JSON-em.", "ws_filters");
          return;
        }
        if (!filters || Array.isArray(filters) || typeof filters !== "object") {
          showFieldError("Filtry muszą być obiektem JSON.", "ws_filters");
          return;
        }
      }
      const dateFromText = textValue("ws_date_from");
      const dateToText = textValue("ws_date_to");
      const candidate = Core.normalizeSearch({
        id: existing ? existing.id : uniqueId("w"),
        provider,
        collection: textValue("ws_collection"),
        scope: textValue("ws_scope") || "person",
        subjectIds: checkedValues("ws_subjects"),
        researchIds: checkedValues("ws_research"),
        query: {
          raw: textValue("ws_raw"),
          names: splitComma(textValue("ws_names")),
          places: splitComma(textValue("ws_places")),
          dateFrom: dateFromText === "" ? null : Number(dateFromText),
          dateTo: dateToText === "" ? null : Number(dateToText),
          filters,
        },
        performedAt: textValue("ws_performed_at") || new Date().toISOString(),
        performedBy: textValue("ws_performed_by") || "user",
        outcome: textValue("ws_outcome") || "no_match",
        blockedReason: textValue("ws_blocked_reason"),
        resultSummary: textValue("ws_result_summary"),
        coverageNote: textValue("ws_coverage_note"),
        sourceIds: checkedValues("ws_sources"),
        dossierIds: checkedValues("ws_dossiers"),
        reviewAfter: textValue("ws_review_after"),
        retryOf: textValue("ws_retry_of"),
        notes: textValue("ws_notes"),
      });
      const validationError = firstValidationError("search", "searches", candidate);
      if (validationError) {
        const fieldId = validationError.includes(".query.dateFrom") ? "ws_date_from"
          : validationError.includes(".query.dateTo") ? "ws_date_to"
            : validationError.includes(".retryOf") ? "ws_retry_of"
              : validationError.includes(".query.filters") ? "ws_filters"
                : "ws_provider";
        showFieldError(humanizeValidationMessage(validationError), fieldId);
        return;
      }
      const duplicates = Core.findFreshSearchDuplicates(
        state.vault.index,
        candidate,
        existing ? existing.id : null
      );
      if (duplicates.length && !candidate.retryOf) {
        const question = `Istnieje świeża kwerenda z tym samym zapytaniem (${duplicates.map((item) => item.id).join(", ")}). Zapisać mimo to?`;
        if (!window.confirm(question)) return;
      }
      if (existing) {
        Object.assign(existing, candidate);
      } else {
        state.vault.index.searches = state.vault.index.searches || [];
        state.vault.index.searches.push(candidate);
      }
      closeEditor();
      afterEdit();
      toast(existing ? "Zaktualizowano kwerendę." : "Dodano kwerendę.");
    });
  }

  function openResearchEditor(researchId) {
    const existing = researchId
      ? (state.vault.index.research || []).find((item) => item.id === researchId)
      : null;
    if (researchId && !existing) return;
    const research = existing || {
      question: "",
      hypothesis: "",
      status: "open",
      notes: "",
      subjectIds: [],
      sources: [],
      dossierIds: [],
      confidence: "unknown",
    };
    const body = `
      <div class="form-grid">
        <div class="field full"><label for="re_question">Pytanie badawcze</label><input id="re_question" value="${esc(research.question || "")}"></div>
        <div class="field"><label for="re_status">Status</label><select id="re_status">${selectOptions(Object.keys(RESEARCH_STATUS_PL), RESEARCH_STATUS_PL, research.status || "open")}</select></div>
        <div class="field"><label for="re_confidence">Pewność</label><select id="re_confidence">${selectOptions(Object.keys(CONF_PL), CONF_PL, research.confidence || "unknown")}</select></div>
        <div class="field full"><label for="re_hypothesis">Hipoteza</label><textarea id="re_hypothesis" rows="4">${esc(research.hypothesis || "")}</textarea></div>
        <div class="field full"><label for="re_notes_research">Notatki</label><textarea id="re_notes_research" rows="4">${esc(research.notes || "")}</textarea></div>
        <div class="field full"><span>Osoby</span>${subjectCheckboxes(research.subjectIds || [])}</div>
        <div class="field full"><span>Źródła</span>${sourceCheckboxes(research.sources || [])}</div>
        <div class="field full"><span>Dokumenty</span>${dossierCheckboxes(research.dossierIds || [])}</div>
      </div>`;
    openEditor(formShell(existing ? "Edytuj badanie" : "Nowe badanie", body, "Zapisz badanie"));
    $("dialogSave").addEventListener("click", () => {
      const question = requireText("re_question", "Pytanie badawcze jest wymagane.");
      if (!question) return;
      const now = new Date().toISOString();
      const updated = {
        id: existing ? existing.id : uniqueId("q"),
        question,
        status: textValue("re_status"),
        confidence: textValue("re_confidence"),
        hypothesis: $("re_hypothesis").value,
        notes: $("re_notes_research").value,
        subjectIds: checkedValues("subjects"),
        sources: checkedValues("sources"),
        dossierIds: checkedValues("dossiers"),
        createdAt: existing && existing.createdAt ? existing.createdAt : now,
        updatedAt: now,
      };
      if (existing) {
        Object.assign(existing, updated);
      } else {
        state.vault.index.research = state.vault.index.research || [];
        state.vault.index.research.push(updated);
      }
      closeEditor();
      afterEdit();
      toast(existing ? "Zaktualizowano badanie." : "Dodano badanie.");
    });
  }

  function renderResearchView() {
    const index = state.vault.index;
    const items = [...(index.research || [])].sort((a, b) =>
      String(a.question || "").localeCompare(String(b.question || ""), "pl")
    );
    const newButton = '<button type="button" class="small primary" data-action="new-research">+ Nowe badanie</button>';
    const researchCards = items.map((item) => {
      const subjects = (item.subjectIds || [])
        .map((id) => state.vault.maps.people.get(id))
        .filter(Boolean)
        .map((person) => person.displayName || "NN")
        .join(", ");
      return `<article class="research-item">
        <div class="research-head">
          <h3>${esc(item.question)}</h3>
          <span class="chip">${esc(RESEARCH_STATUS_PL[item.status] || item.status)}</span>
        </div>
        ${item.hypothesis ? `<p class="research-hypothesis">${esc(item.hypothesis)}</p>` : ""}
        ${subjects ? `<div class="doc-meta">Osoby: ${esc(subjects)}</div>` : ""}
        ${item.notes ? `<p class="note">${esc(item.notes)}</p>` : ""}
        <div class="inline-actions">
          <button type="button" class="small" data-action="edit-research" data-research-id="${esc(item.id)}">Edytuj</button>
          <button type="button" class="small danger" data-action="delete-research" data-research-id="${esc(item.id)}">Usuń</button>
        </div>
      </article>`;
    }).join("");
    const researchBody = items.length
      ? `<div class="research-list">${researchCards}</div>`
      : '<div class="empty"><strong>Brak pytań badawczych</strong>Dodaj pierwsze pytanie i hipotezę, aby uporządkować poszukiwania.</div>';
    const researchPanel = `<div class="panel"><div class="panel-head"><h2>Badania</h2><span class="muted">${items.length} ${plural(items.length, "pytanie", "pytania", "pytań")}</span>${newButton}</div>${researchBody}</div>`;

    const searches = [...(index.searches || [])].sort((a, b) =>
      String(b.performedAt || "").localeCompare(String(a.performedAt || ""))
    );
    const providers = [...new Set(searches.map((item) => item.provider).filter(Boolean))]
      .sort((a, b) => a.localeCompare(b, "pl"));
    const people = Core.sortPeople(index.people);
    const personOptions = `<option value="">wszystkie osoby</option>` + people.map((person) =>
      `<option value="${esc(person.id)}"${person.id === state.ledgerPerson ? " selected" : ""}>${esc(person.displayName || "NN")}</option>`
    ).join("");
    const providerOptions = `<option value="">wszystkie serwisy</option>` + providers.map((provider) =>
      `<option value="${esc(provider)}"${provider === state.ledgerProvider ? " selected" : ""}>${esc(provider)}</option>`
    ).join("");
    const outcomeOptions = `<option value="">wszystkie wyniki</option>` + Object.keys(SEARCH_OUTCOME_PL).map((outcome) =>
      `<option value="${esc(outcome)}"${outcome === state.ledgerOutcome ? " selected" : ""}>${esc(SEARCH_OUTCOME_PL[outcome])}</option>`
    ).join("");
    const filtersHtml = searches.length ? `
      <div class="ledger-filters">
        <label for="ledgerPersonFilter">Osoba<select id="ledgerPersonFilter">${personOptions}</select></label>
        <label for="ledgerProviderFilter">Serwis<select id="ledgerProviderFilter">${providerOptions}</select></label>
        <label for="ledgerOutcomeFilter">Wynik<select id="ledgerOutcomeFilter">${outcomeOptions}</select></label>
      </div>` : "";
    const visibleSearches = searches.filter((item) => {
      if (state.ledgerPerson && !(item.subjectIds || []).includes(state.ledgerPerson)) return false;
      if (state.ledgerProvider && item.provider !== state.ledgerProvider) return false;
      if (state.ledgerOutcome && item.outcome !== state.ledgerOutcome) return false;
      return true;
    });
    const searchCards = visibleSearches.map((item) => {
      const query = item.query || {};
      const dateRange = [query.dateFrom, query.dateTo].filter((value) => value !== null && value !== undefined).join("–");
      const researchLinks = (item.researchIds || []).map((id) => {
        const researchItem = (index.research || []).find((entry) => entry.id === id);
        return researchItem
          ? `<button type="button" class="link-button" data-open-tab="research">${esc(researchItem.question || id)}</button>`
          : `<span class="muted">${esc(id)}</span>`;
      }).join(", ");
      const sourceLinksHtml = (item.sourceIds || []).map(sourceLink).join(", ");
      const dossierLinksHtml = (item.dossierIds || []).map(dossierLink).join(", ");
      return `<article class="research-item ledger-item">
        <div class="research-head">
          <h3>${esc(item.provider || "(bez serwisu)")}${item.collection ? ` · ${esc(item.collection)}` : ""}</h3>
          <span class="chip">${esc(SEARCH_OUTCOME_PL[item.outcome] || item.outcome)}</span>
        </div>
        ${query.raw ? `<p><strong>Zapytanie:</strong> ${esc(query.raw)}</p>` : ""}
        ${(query.names || []).length ? `<div class="doc-meta">Nazwiska: ${esc(query.names.join(", "))}</div>` : ""}
        ${(query.places || []).length ? `<div class="doc-meta">Miejsca: ${esc(query.places.join(", "))}</div>` : ""}
        ${dateRange ? `<div class="doc-meta">Lata: ${esc(dateRange)}</div>` : ""}
        <div class="doc-meta">${esc(item.performedAt || "")} · ${esc(SEARCH_PERFORMED_BY_PL[item.performedBy] || item.performedBy)} · zakres: ${esc(SEARCH_SCOPE_PL[item.scope] || item.scope)}</div>
        ${(item.subjectIds || []).length ? `<div class="doc-meta">Osoby: ${(item.subjectIds || []).map(personLink).join(", ")}</div>` : ""}
        ${item.resultSummary ? `<p>${esc(item.resultSummary)}</p>` : ""}
        ${item.coverageNote ? `<p class="note">${esc(item.coverageNote)}</p>` : ""}
        ${item.blockedReason ? `<p class="note">Powód blokady: ${esc(item.blockedReason)}</p>` : ""}
        ${item.reviewAfter ? `<div class="doc-meta">Sprawdzić po: ${esc(item.reviewAfter)}</div>` : ""}
        ${item.retryOf ? `<div class="doc-meta">Powtórzenie: ${esc(item.retryOf)}</div>` : ""}
        ${researchLinks ? `<div class="doc-meta">Badania: ${researchLinks}</div>` : ""}
        ${sourceLinksHtml ? `<div class="doc-meta">Źródła: ${sourceLinksHtml}</div>` : ""}
        ${dossierLinksHtml ? `<div class="doc-meta">Dokumenty: ${dossierLinksHtml}</div>` : ""}
        ${item.notes ? `<p class="note">${esc(item.notes)}</p>` : ""}
        <div class="inline-actions">
          <button type="button" class="small" data-action="edit-search" data-search-id="${esc(item.id)}">Edytuj</button>
          <button type="button" class="small danger" data-action="delete-search" data-search-id="${esc(item.id)}">Usuń</button>
        </div>
      </article>`;
    }).join("");
    const coverage = Core.searchCoverage(index)
      .filter((row) =>
        (!state.ledgerPerson || row.personId === state.ledgerPerson) &&
        (!state.ledgerProvider || row.provider === state.ledgerProvider) &&
        (!state.ledgerOutcome || row.lastOutcome === state.ledgerOutcome)
      );
    const coverageRows = coverage.map((row) => `<div class="coverage-row">
        <span>${personLink(row.personId)}</span>
        <span>${esc(row.provider || "—")}</span>
        <span>${esc(SEARCH_OUTCOME_PL[row.lastOutcome] || row.lastOutcome)}</span>
        <span>${esc(row.lastPerformedAt || "—")}</span>
        <span>${row.reviewAfter ? esc(row.reviewAfter) + (row.stale ? " · do ponowienia" : "") : "—"}</span>
      </div>`).join("");
    const coverageHtml = coverage.length ? `<div class="coverage-list">
        <div class="coverage-row coverage-head"><span>Osoba</span><span>Serwis</span><span>Ostatni wynik</span><span>Kiedy</span><span>Sprawdzić po</span></div>
        ${coverageRows}
      </div>` : '<div class="empty">Brak kwerend powiązanych z osobami dla wybranych filtrów.</div>';
    const searchCount = visibleSearches.length === searches.length
      ? `${searches.length} ${plural(searches.length, "kwerenda", "kwerendy", "kwerend")}`
      : `${visibleSearches.length} z ${searches.length} ${plural(searches.length, "kwerenda", "kwerendy", "kwerend")}`;
    const searchBody = searches.length
      ? `<div class="research-list">${searchCards || '<div class="empty">Brak kwerend dla wybranych filtrów.</div>'}</div>`
      : '<div class="empty"><strong>Brak kwerend</strong>Zapisuj wyniki wyszukiwań, także negatywnych i zablokowanych, aby nie powtarzać ich w przyszłości.</div>';
    const searchPanel = `<div class="panel">
      <div class="panel-head"><h2>Dziennik kwerend</h2><span class="muted">${esc(searchCount)}</span>
        <button type="button" class="small primary" data-action="new-search">+ Nowa kwerenda</button></div>
      ${filtersHtml}
      ${searchBody}
      <h3>Pokrycie osoby × serwis</h3>
      ${coverageHtml}
    </div>`;
    return researchPanel + searchPanel;
  }

  function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  function renderHistoryView() {
    if (!state.vault.handle) {
      return `<div class="panel"><div class="panel-head"><h2>Historia</h2></div><div class="empty">Historia kopii jest dostępna po otwarciu vaulta jako katalog (File System Access API).<br>W trybie ZIP kopie pozostają na dysku, ale nie są częścią paczki ZIP.</div></div>`;
    }
    const entries = state.vault.backups || [];
    if (!entries.length) {
      return `<div class="panel"><div class="panel-head"><h2>Historia</h2></div><div class="empty"><strong>Brak kopii zapasowych</strong>Kopie pojawią się tutaj po pierwszym zapisie.</div></div>`;
    }
    const labels = { index: "indeks", dossiers: "dokument", media: "media" };
    const rows = entries.map((entry) => `<article class="history-item">
      <div class="history-main">
        <strong>${esc(labels[entry.kind] || entry.kind)}</strong>
        <code>${esc(entry.path)}</code>
        <div class="doc-meta">${formatBytes(entry.size)} · ${esc(new Date(entry.lastModified).toLocaleString("pl-PL"))}</div>
      </div>
      <button type="button" class="small" data-action="restore-history" data-history-path="${esc(entry.path)}">Przywróć</button>
    </article>`).join("");
    return `<div class="panel"><div class="panel-head"><h2>Historia</h2><span class="muted">${entries.length} ${plural(entries.length, "kopia", "kopie", "kopii")}</span>
      <button type="button" class="small" data-action="download-backup-package">Pobierz paczkę kopii</button></div>
      <p class="field-note">Przywrócenie pokazuje podgląd zmian i działa na pamięci sesji; zapiszesz je przyciskiem Zapisz. Indeks dopasowuje też wersje dokumentów i mediów z kopii, jeśli są dostępne. Bieżąca wersja trafi do kopii przy następnym zapisie.</p>
      <div class="history-list">${rows}</div></div>`;
  }

  async function readHistoryEntryBytes(entry) {
    const file = await entry.handle.getFile();
    return new Uint8Array(await file.arrayBuffer());
  }

  function historyLineSummary(currentText, backupText) {
    if (currentText === backupText) return "Treść dokumentu jest identyczna.";
    const currentLines = currentText.split(/\r?\n/);
    const backupLines = backupText.split(/\r?\n/);
    let prefix = 0;
    while (prefix < currentLines.length && prefix < backupLines.length && currentLines[prefix] === backupLines[prefix]) prefix += 1;
    let suffix = 0;
    while (
      suffix < currentLines.length - prefix &&
      suffix < backupLines.length - prefix &&
      currentLines[currentLines.length - 1 - suffix] === backupLines[backupLines.length - 1 - suffix]
    ) suffix += 1;
    const currentChanged = currentLines.length - prefix - suffix;
    const backupChanged = backupLines.length - prefix - suffix;
    return `Linie: obecnie ${currentLines.length}, w kopii ${backupLines.length}; pierwsza różnica w linii ${prefix + 1}. Segment różniący się: obecnie ${currentChanged}, w kopii ${backupChanged} linii.`;
  }

  function historyIndexDiff(currentIndex, backupIndex) {
    const collections = [
      ["people", "osoby", "person"],
      ["relationships", "relacje", "relationship"],
      ["events", "wydarzenia", "event"],
      ["sources", "źródła", "source"],
      ["dossiers", "dokumenty", "dossier"],
      ["media", "media", "media"],
      ["research", "badania", "research"],
      ["searches", "kwerendy", "search"],
    ];
    const parts = [];
    for (const [key, label, kind] of collections) {
      const current = new Map((currentIndex[key] || []).map((item) => [item.id, item]));
      const backup = new Map((backupIndex[key] || []).map((item) => [item.id, item]));
      const added = [...backup.keys()].filter((id) => !current.has(id));
      const removed = [...current.keys()].filter((id) => !backup.has(id));
      const changed = [...backup.keys()].filter((id) => current.has(id) && JSON.stringify(current.get(id)) !== JSON.stringify(backup.get(id)));
      if (added.length || removed.length || changed.length) {
        const names = (ids, sourceIndex) => {
          const shown = ids.slice(0, 8)
            .map((id) => esc(entityNameFromIndex(kind, id, sourceIndex)))
            .join(", ");
          return `${shown}${ids.length > 8 ? "…" : ""}`;
        };
        const pieces = [];
        if (added.length) pieces.push(`dodane: ${added.length} (${names(added, backupIndex)})`);
        if (removed.length) pieces.push(`usunięte: ${removed.length} (${names(removed, currentIndex)})`);
        if (changed.length) pieces.push(`zmienione: ${changed.length} (${names(changed, currentIndex)})`);
        parts.push(`<li>${esc(label)} — ${pieces.join(", ")}</li>`);
      }
    }
    if (currentIndex.meta.title !== backupIndex.meta.title || currentIndex.meta.description !== backupIndex.meta.description) {
      parts.push("<li>metadane vaulta (tytuł/opis)</li>");
    }
    return parts.length ? `<ul>${parts.join("")}</ul>` : "<p>Indeks jest identyczny z bieżącym.</p>";
  }

  async function planIndexHistoryRestore(backupIndex) {
    const current = state.vault;
    const backupByKey = new Map();
    for (const entry of state.vault.backups || []) {
      if (entry.kind !== "dossiers" && entry.kind !== "media") continue;
      const id = entry.name.split(".")[0];
      const key = `${entry.kind}:${id}`;
      try {
        const bytes = await readHistoryEntryBytes(entry);
        const hash = await Core.sha256Hex(bytes);
        if (!backupByKey.has(key)) backupByKey.set(key, []);
        backupByKey.get(key).push({ entry, bytes, hash });
      } catch (error) {
        console.warn("Nie udało się odczytać kopii pliku", entry.path, error);
      }
    }
    const files = new Map([...current.files].map(([path, entry]) => [path, {
      text: entry.text,
      bytes: new Uint8Array(entry.bytes),
    }]));
    const hashes = new Map(current.hashes);
    const restoredFiles = [];
    const missingFiles = [];
    for (const dossier of backupIndex.dossiers || []) {
      const currentHash = hashes.get(dossier.file);
      if (currentHash === dossier.contentHash) continue;
      const candidates = (backupByKey.get(`dossiers:${dossier.id}`) || []).filter((candidate) => candidate.hash === dossier.contentHash);
      if (candidates.length) {
        const candidate = candidates[0];
        files.set(dossier.file, { text: Core.decodeUtf8(candidate.bytes), bytes: candidate.bytes });
        hashes.set(dossier.file, candidate.hash);
        restoredFiles.push({ path: dossier.file, source: candidate.entry.path });
      } else {
        missingFiles.push({ path: dossier.file, reason: "brak kopii o zgodnym hashu; bieżąca treść zostanie zachowana" });
      }
    }
    for (const media of backupIndex.media || []) {
      const currentHash = hashes.get(media.file);
      if (currentHash === media.contentHash) continue;
      const candidates = (backupByKey.get(`media:${media.id}`) || []).filter((candidate) => candidate.hash === media.contentHash);
      if (candidates.length) {
        const candidate = candidates[0];
        files.set(media.file, { text: "", bytes: candidate.bytes });
        hashes.set(media.file, candidate.hash);
        restoredFiles.push({ path: media.file, source: candidate.entry.path });
      } else {
        missingFiles.push({ path: media.file, reason: "brak kopii o zgodnym hashu; bieżący plik zostanie zachowany" });
      }
    }
    const restored = Core.normalizeIndex(backupIndex);
    restored.revision = current.index.revision;
    const texts = new Map([...files].map(([path, entry]) => [path, entry.text]));
    const report = Core.validateIndex(restored, texts, hashes);
    if (!report.ok) {
      throw new Error("kopia indeksu nie przechodzi walidacji z dostępnymi plikami: " + (report.errors[0] || "błąd"));
    }
    return { index: restored, files, hashes, restoredFiles, missingFiles };
  }

  async function restoreHistory(path) {
    if (!state.vault) return;
    const entry = (state.vault.backups || []).find((item) => item.path === path);
    if (!entry) return;
    try {
      const bytes = await readHistoryEntryBytes(entry);
      let body = "";
      let apply = null;
      if (entry.kind === "index") {
        const backupIndex = Core.normalizeIndex(JSON.parse(Core.decodeUtf8(bytes)));
        backupIndex.revision = state.vault.index.revision;
        const plan = await planIndexHistoryRestore(backupIndex);
        const fileRows = [
          ...plan.restoredFiles.map((item) => `<li>z kopii: <code>${esc(item.source)}</code> → <code>${esc(item.path)}</code></li>`),
          ...plan.missingFiles.map((item) => `<li>zachowuję bieżący: <code>${esc(item.path)}</code> (${esc(item.reason)})</li>`),
        ];
        body = `<p>Indeks zostanie przywrócony razem z dopasowanymi wersjami plików.</p>
          <h3>Zmiany indeksu</h3>${historyIndexDiff(state.vault.index, backupIndex)}
          <h3>Pliki</h3>${fileRows.length ? `<ul>${fileRows.join("")}</ul>` : "<p>Wszystkie pliki odpowiadają kopii indeksu.</p>"}`;
        apply = () => {
          revokeMediaUrls();
          state.vault.index = plan.index;
          state.vault.files = plan.files;
          state.vault.hashes = plan.hashes;
          state.vault.maps = buildMaps(plan.index);
          ensureSelectionValid();
          afterEdit();
          toast("Przywrócono indeks i dopasowane pliki z kopii.");
        };
      } else if (entry.kind === "dossiers") {
        const dossierId = entry.name.split(".")[0];
        const dossier = (state.vault.index.dossiers || []).find((item) => item.id === dossierId);
        if (!dossier) throw new Error("nie znaleziono dokumentu dla tej kopii");
        const text = Core.decodeUtf8(bytes);
        const currentEntry = state.vault.files.get(dossier.file);
        const currentText = currentEntry ? currentEntry.text : "";
        const hash = await Core.sha256Hex(bytes);
        body = `<p>Dokument <strong>${esc(dossier.title || dossier.id)}</strong>.</p>
          <p>${esc(historyLineSummary(currentText, text))}</p>
          <p class="field-note">Po przywróceniu bieżąca treść zostanie zapisana jako backup przy następnym zapisie.</p>`;
        apply = () => {
          state.vault.files.set(dossier.file, { text, bytes });
          state.vault.hashes.set(dossier.file, hash);
          dossier.contentHash = hash;
          dossier.sizeBytes = bytes.length;
          dossier.updatedAt = new Date().toISOString();
          afterEdit();
          toast("Przywrócono treść dokumentu z kopii.");
        };
      } else if (entry.kind === "media") {
        const mediaId = entry.name.split(".")[0];
        const media = (state.vault.index.media || []).find((item) => item.id === mediaId);
        if (!media) throw new Error("nie znaleziono media dla tej kopii");
        const currentEntry = state.vault.files.get(media.file);
        const currentSize = currentEntry ? currentEntry.bytes.length : 0;
        const hash = await Core.sha256Hex(bytes);
        body = `<p>Plik media <strong>${esc(media.title || media.id)}</strong>.</p>
          <p>Rozmiar: obecnie ${formatBytes(currentSize)}, w kopii ${formatBytes(bytes.length)}. Po przywróceniu plik wróci do pamięci sesji.</p>`;
        apply = () => {
          state.vault.files.set(media.file, { text: "", bytes });
          state.vault.hashes.set(media.file, hash);
          media.contentHash = hash;
          media.sizeBytes = bytes.length;
          media.updatedAt = new Date().toISOString();
          afterEdit();
          toast("Przywrócono plik media z kopii.");
        };
      }
      if (!apply) return;
      openEditor(formShell("Podgląd przywrócenia", body, "Przywróć"));
      $("dialogSave").addEventListener("click", () => {
        closeEditor();
        apply();
      });
    } catch (error) {
      toast("Nie udało się przygotować przywrócenia kopii: " + error.message);
    }
  }

  async function downloadBackupPackage() {
    if (!state.vault) return;
    const entries = state.vault.backups || [];
    if (!entries.length) {
      toast("Brak kopii do spakowania.");
      return;
    }
    try {
      const archiveEntries = new Map();
      for (const entry of entries) {
        archiveEntries.set(entry.path, await readHistoryEntryBytes(entry));
      }
      const archive = Core.writeZip(archiveEntries);
      downloadBytes(archive, "family-vault-backups.zip");
      toast(`Pobrano paczkę kopii zapasowych (${entries.length}).`);
    } catch (error) {
      toast("Nie udało się pobrać paczki kopii: " + error.message);
    }
  }

  function renderDataView() {
    return `<div class="panel"><div class="panel-head"><h2>Dane</h2><span class="muted">CSV / GEDCOM</span></div>
      <div class="data-grid">
        <article class="data-card">
          <h3>Import struktur</h3>
          <p>Zaimportuj osoby, relacje lub źródła z CSV albo podstawowe osoby i relacje z GEDCOM. Błędne wiersze zostaną opisane w raporcie, a poprawne trafią do jednej zmiany.</p>
          <button type="button" class="primary" data-action="import-structured">Wybierz plik CSV/GEDCOM</button>
        </article>
        <article class="data-card">
          <h3>Eksport struktur</h3>
          <p>Pobierz bieżące dane z pamięci sesji: osoby, relacje i źródła jako CSV albo podstawowy GEDCOM z osobami i rodzinami.</p>
          <div class="inline-actions">
            <button type="button" class="small" data-action="export-structured" data-kind="people">CSV osób</button>
            <button type="button" class="small" data-action="export-structured" data-kind="relationships">CSV relacji</button>
            <button type="button" class="small" data-action="export-structured" data-kind="sources">CSV źródeł</button>
            <button type="button" class="small" data-action="export-gedcom">GEDCOM</button>
          </div>
        </article>
      </div>
    </div>`;
  }

  function openStructuredImportDialog() {
    const body = `
      <div class="form-grid">
        <div class="field full"><label for="st_kind">Format danych</label>
          <select id="st_kind">
            <option value="people">CSV — osoby</option>
            <option value="relationships">CSV — relacje</option>
            <option value="sources">CSV — źródła</option>
            <option value="gedcom">GEDCOM — osoby i rodziny</option>
          </select>
        </div>
        <div class="field full"><label for="st_file">Plik</label>
          <input id="st_file" type="file" accept=".csv,.tsv,.txt,.ged,.gedcom,text/csv,text/plain">
        </div>
      </div>
      <p class="field-note">CSV: nagłówek w pierwszym wierszu, separatory przecinek/średnik/tab. GEDCOM: podstawowe INDI/FAM (HUSB/WIFE/CHIL).</p>`;
    openEditor(formShell("Import struktur", body, "Importuj"));
    $("dialogSave").addEventListener("click", async () => {
      const kind = textValue("st_kind");
      const input = $("st_file");
      const file = input && input.files ? input.files[0] : null;
      if (!file) {
        showFieldError("Wybierz plik do importu.", "st_file");
        return;
      }
      try {
        const bytes = new Uint8Array(await file.arrayBuffer());
        const text = Core.decodeUtf8(bytes);
        closeEditor();
        importStructured(kind, text);
      } catch (error) {
        showFieldError("Nie udało się odczytać pliku: " + error.message, "st_file");
      }
    });
  }

  function exportStructured(kind) {
    try {
      const text = Core.exportCsv(state.vault.index, kind);
      const filename = `family-vault-${kind}.csv`;
      downloadText(text, filename, "text/csv;charset=utf-8");
      toast(`Pobrano ${filename}.`);
    } catch (error) {
      toast("Nie udało się wyeksportować CSV: " + error.message);
    }
  }

  function exportGedcomDownload() {
    try {
      const text = Core.exportGedcom(state.vault.index);
      downloadText(text, "family-vault.ged", "application/x-gedcom;charset=utf-8");
      toast("Pobrano family-vault.ged.");
    } catch (error) {
      toast("Nie udało się wyeksportować GEDCOM: " + error.message);
    }
  }

  function importStructured(kind, text) {
    try {
      let report;
      if (kind === "gedcom") {
        report = importGedcomIntoState(text);
      } else {
        report = importCsvIntoState(kind, text);
      }
      if (report.imported > 0) afterEdit();
      const details = [];
      if (report.errors && report.errors.length) {
        details.push(`<p>Pominięte wiersze (${report.errors.length}):</p><ul>${report.errors.slice(0, 50).map((error) => `<li>${esc(error)}</li>`).join("")}</ul>`);
      }
      if (report.skipped && report.skipped.length) {
        details.push(`<p>Pominięte rodziny GEDCOM: ${esc(report.skipped.join(", "))}</p>`);
      }
      showReportDialog("Raport importu", `<p>Zaimportowano: <strong>${report.imported}</strong>${report.summary ? ` — ${esc(report.summary)}` : ""}.</p>${details.join("")}`);
    } catch (error) {
      showReportDialog("Błąd importu", `<p>${esc("Import nie powiódł się: " + humanizeImportError(error.message))}</p>`);
    }
  }

  function importCsvIntoState(kind, text) {
    const key = kind === "people" ? "people" : kind === "relationships" ? "relationships" : kind === "sources" ? "sources" : "";
    if (!key) throw new Error("nieznany typ CSV");
    const prefix = { people: "p", relationships: "r", sources: "s" }[key];
    const parsed = Core.parseCsv(text);
    const index = state.vault.index;
    const errors = [];
    const importedIds = [];
    for (const row of parsed.rows) {
      let record;
      try {
        record = Core.csvRecord(kind, row);
      } catch (error) {
        errors.push(`linia ${row._line}: ${humanizeImportError(error.message)}`);
        continue;
      }
      if (!record.id) record.id = uniqueId(prefix);
      index[key].push(record);
      const validation = Core.validateIndex(index, fileTexts(), state.vault.hashes);
      if (!validation.ok) {
        index[key].pop();
        const displayNames = {};
        if (kind === "people") {
          displayNames[`person:${record.id}`] = record.displayName || "NN";
        } else if (kind === "sources") {
          displayNames[`source:${record.id}`] = record.title || "(bez tytułu)";
        } else if (kind === "relationships") {
          const personLabel = (personId) => {
            const person = state.vault.maps.people.get(personId);
            return person ? (person.displayName || "NN") : personId;
          };
          displayNames[`relationship:${record.id}`] = record.type === "spouse"
            ? `${personLabel(record.personA)} – ${personLabel(record.personB)}`
            : `${personLabel(record.parent)} → ${personLabel(record.child)}`;
        }
        errors.push(`linia ${row._line}: ${humanizeImportError(validation.errors[0] || "błąd walidacji", displayNames)}`);
        continue;
      }
      importedIds.push(record.id);
    }
    return { imported: importedIds.length, errors, ids: importedIds };
  }

  function importGedcomIntoState(text) {
    const parsed = Core.parseGedcom(text);
    const index = state.vault.index;
    const beforePeople = index.people.length;
    const beforeRelationships = index.relationships.length;
    const xrefToId = new Map();
    const skipped = [];
    try {
      for (const person of parsed.people) {
        const id = uniqueId("p");
        xrefToId.set(person.xref, id);
        const names = person.names || [];
        const displayName = names.length
          ? names[0].replace(/\//g, " ").replace(/\s+/g, " ").trim() || "NN"
          : "NN";
        index.people.push(Core.normalizePerson({
          id,
          displayName,
          altNames: names.slice(1),
          sex: person.sex,
          birth: person.birth,
          death: person.death,
          burial: person.burial,
          notes: (person.notes || []).join("\n"),
        }));
      }
      for (const family of parsed.families) {
        const husband = family.husb && family.husb.length ? xrefToId.get(family.husb[0]) : null;
        const wife = family.wife && family.wife.length ? xrefToId.get(family.wife[0]) : null;
        if (husband && wife) {
          index.relationships.push(Core.normalizeRelationship({
            id: uniqueId("r"),
            type: "spouse",
            personA: husband,
            personB: wife,
          }));
        }
        const children = [];
        for (const childXref of family.chil || []) {
          if (xrefToId.has(childXref)) children.push(xrefToId.get(childXref));
          else if (!skipped.includes(family.xref)) skipped.push(family.xref);
        }
        for (const parent of [husband, wife].filter(Boolean)) {
          for (const child of children) {
            index.relationships.push(Core.normalizeRelationship({
              id: uniqueId("r"),
              type: "parent-child",
              parent,
              child,
            }));
          }
        }
      }
      const validation = Core.validateIndex(index, fileTexts(), state.vault.hashes);
      if (!validation.ok) throw new Error(validation.errors[0] || "błąd walidacji");
    } catch (error) {
      index.people.length = beforePeople;
      index.relationships.length = beforeRelationships;
      throw error;
    }
    return {
      imported: parsed.people.length + (index.relationships.length - beforeRelationships),
      skipped,
      summary: `${parsed.people.length} ${plural(parsed.people.length, "osoba", "osoby", "osób")}, ${index.relationships.length - beforeRelationships} ${plural(index.relationships.length - beforeRelationships, "relacja", "relacje", "relacji")}`,
    };
  }

  function isActiveMedia(media) {
    const type = String(media.contentType || "").toLowerCase();
    const file = String(media.file || "").toLowerCase();
    return /html|xhtml|svg|xml|javascript/.test(type) || /\.(html?|xhtml|svg|xml|js)$/.test(file);
  }

  function mediaPreviewLink(media, label = "Podgląd") {
    const url = mediaUrl(media);
    if (!url) return '<span class="muted">brak pliku</span>';
    if (isActiveMedia(media)) {
      return `<a class="media-link" href="${esc(url)}" download="${esc(media.title || "kopia")}">Pobierz</a>`;
    }
    return `<a class="media-link" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>`;
  }

  function renderMediaSection(dossierId) {
    const mediaItems = (state.vault.index.media || [])
      .filter((item) => item.dossierId === dossierId && item.role !== "source_snapshot")
      .sort((a, b) => String(a.createdAt || "").localeCompare(String(b.createdAt || "")));
    const rows = mediaItems.map((media) => {
      const url = mediaUrl(media);
      const preview = media.kind === "image" && url
        ? `<img class="media-thumb" src="${esc(url)}" alt="" loading="lazy" decoding="async">`
        : "";
      return `<div class="media-row">${preview}<div class="media-info"><strong>${esc(media.title || media.file)}</strong><span class="muted">${esc(media.file)} · ${esc(media.contentType || media.kind)}</span><span class="media-actions">${mediaPreviewLink(media)}<button type="button" class="small danger" data-action="delete-media" data-media-id="${esc(media.id)}">Usuń</button></span></div></div>`;
    }).join("");
    return `<section class="inspector-section">
      <h3>Media</h3>
      ${rows || '<span class="muted">Brak mediów.</span>'}
      <div class="inline-actions"><button type="button" class="small" data-action="add-media">Dodaj media</button></div>
    </section>`;
  }

  function renderSnapshotTimeline(sourceId) {
    let timeline;
    try {
      timeline = Core.snapshotTimeline(state.vault.index, sourceId);
    } catch (error) {
      return "";
    }
    if (!timeline.comparisons.length) return "";
    const labels = {
      changed: "Zmiana treści",
      unchanged: "Bez zmian w tekście",
      unavailable: "Brak tekstu do porównania",
    };
    const rows = timeline.comparisons.map((comparison) => {
      const status = comparison.status || "unavailable";
      const counts = status === "changed"
        ? `<span class="snapshot-change-count">+${comparison.addedWordCount} / −${comparison.removedWordCount} słów</span>`
        : "";
      const added = comparison.addedText
        ? `<div class="snapshot-change-text"><strong>Dodane słowa:</strong> ${esc(comparison.addedText)}</div>`
        : "";
      const removed = comparison.removedText
        ? `<div class="snapshot-change-text"><strong>Usunięte słowa:</strong> ${esc(comparison.removedText)}</div>`
        : "";
      return `<div class="snapshot-change snapshot-change-${esc(status)}">
        <div class="snapshot-change-head">
          <strong>${esc(labels[status] || status)}</strong>
          ${counts}
          <span class="muted">${esc(comparison.fromCapturedAt || "?")} → ${esc(comparison.toCapturedAt || "?")}</span>
        </div>
        ${added}
        ${removed}
      </div>`;
    }).join("");
    return `<div class="snapshot-timeline">
      <h4>Historia zmian (${timeline.snapshots.length} ${plural(timeline.snapshots.length, "kopia", "kopie", "kopii")})</h4>
      ${rows}
    </div>`;
  }

  function renderSourceSnapshotsSection(sourceId) {
    const source = state.vault.maps.sources.get(sourceId);
    const snapshots = (state.vault.index.media || [])
      .filter((item) => item.sourceId === sourceId && item.role === "source_snapshot")
      .sort((a, b) => String(b.capturedAt || "").localeCompare(String(a.capturedAt || "")));
    const rows = snapshots.map((media) => {
      const url = mediaUrl(media);
      const preview = media.kind === "image" && url
        ? `<img class="media-thumb" src="${esc(url)}" alt="" loading="lazy" decoding="async">`
        : "";
      const capturedUrl = Core.safeUrl(media.capturedUrl);
      const capturedHtml = capturedUrl
        ? `<a href="${esc(capturedUrl)}" target="_blank" rel="noopener noreferrer">${esc(capturedUrl)}</a>`
        : media.capturedUrl ? esc(media.capturedUrl) : "—";
      const note = media.captureNote ? `<span class="muted">${esc(media.captureNote)}</span>` : "";
      const extracted = String(media.extractedText || "");
      const textBlock = extracted
        ? `<details class="snapshot-text"><summary>Tekst kopii (${extracted.length} znaków)</summary><p>${esc(extracted.slice(0, 2500))}${extracted.length > 2500 ? "…" : ""}</p></details>`
        : '<span class="muted">Brak wyodrębnionego tekstu.</span>';
      return `<div class="media-row">${preview}<div class="media-info">
        <strong>${esc(media.title || media.file)}</strong>
        <span class="muted">${esc(media.capturedAt || "brak daty")} · ${esc(CAPTURE_METHOD_PL[media.captureMethod] || media.captureMethod || "brak metody")} · ${esc(PRIVACY_PL[media.privacy] || media.privacy)}</span>
        <span class="muted">Adres kopii: ${capturedHtml}</span>
        ${note}
        <span class="muted">${esc(media.file)} · ${esc(media.contentType || media.kind)} · ${esc(media.sizeBytes)} B</span>
        ${textBlock}
        <span class="media-actions">${mediaPreviewLink(media)}<button type="button" class="small danger" data-action="delete-media" data-media-id="${esc(media.id)}">Usuń kopię</button></span>
      </div></div>`;
    }).join("");
    const missingText = snapshots.some((media) => !String(media.extractedText || "").trim());
    return `<section class="inspector-section">
      <h3>Kopie źródła</h3>
      ${rows || '<span class="muted">Brak kopii źródła.</span>'}
      ${renderSnapshotTimeline(sourceId)}
      <p class="field-note">Kopia to załącznik do źródła. Aplikacja nie pobiera stron — plik dodajesz świadomie z przeglądarki lub zewnętrznego narzędzia.</p>
      <div class="inline-actions">
        <button type="button" class="small" data-action="add-source-snapshot" data-source-id="${esc(sourceId)}">Dodaj kopię źródła</button>
        ${missingText ? `<button type="button" class="small" data-action="extract-source-snapshot-text" data-source-id="${esc(sourceId)}">Wyodrębnij tekst kopii</button>` : ""}
      </div>
    </section>`;
  }

  function snapshotDefaultMethod(file) {
    const type = String(file.type || "").toLowerCase();
    const name = String(file.name || "").toLowerCase();
    if (type === "application/pdf" || name.endsWith(".pdf")) return "browser_pdf";
    if (type.startsWith("image/") || /\.(png|jpe?g|gif|webp|bmp|svg)$/i.test(name)) return "browser_screenshot";
    if (type.includes("html") || name.endsWith(".html") || name.endsWith(".htm")) return "html_save";
    if (type.startsWith("text/") || /\.(txt|md|text)$/i.test(name)) return "text_copy";
    return "manual_upload";
  }

  function openSnapshotDialog(sourceId, files) {
    const source = state.vault && state.vault.maps.sources.get(sourceId);
    if (!source || !files.length) return;
    const defaultMethod = snapshotDefaultMethod(files[0]);
    const body = `
      <div class="form-grid">
        <div class="field full"><p><strong>${esc(source.title || "(bez tytułu)")}</strong> — ${files.length} ${plural(files.length, "plik", "pliki", "plików")}.</p>
        <p class="field-note">Pliki zostaną zapisane jako kopie źródła (role: source_snapshot). Aplikacja nie pobiera stron z internetu.</p></div>
        <div class="field"><label for="sn_captured_at">Data wykonania kopii (ISO)</label><input id="sn_captured_at" value="${esc(new Date().toISOString())}"></div>
        <div class="field"><label for="sn_capture_method">Metoda kopiowania</label><select id="sn_capture_method">${selectOptions(Object.keys(CAPTURE_METHOD_PL), CAPTURE_METHOD_PL, defaultMethod)}</select></div>
        <div class="field full"><label for="sn_captured_url">Adres z chwili kopiowania</label><input id="sn_captured_url" value="${esc(source.url || "")}"></div>
        <div class="field"><label for="sn_privacy">Prywatność</label><select id="sn_privacy">${selectOptions(Object.keys(PRIVACY_PL), PRIVACY_PL, "private")}</select></div>
        <div class="field full"><label for="sn_capture_note">Notatka o kopii</label><textarea id="sn_capture_note" rows="3" placeholder="np. widok po pełnym wczytaniu; bez logowania"></textarea></div>
      </div>`;
    openEditor(formShell("Dodaj kopię źródła", body, "Zapisz kopię"));
    $("dialogSave").addEventListener("click", async () => {
      const capturedAt = textValue("sn_captured_at");
      if (!capturedAt || Number.isNaN(Date.parse(capturedAt))) {
        showFieldError("Podaj poprawną datę kopii (ISO).", "sn_captured_at");
        return;
      }
      if (!window.crypto || !window.crypto.subtle) {
        showFieldError("Import kopii wymaga Web Crypto (SHA-256). Otwórz aplikację przez HTTPS albo localhost.", "sn_captured_at");
        return;
      }
      const captureMethod = textValue("sn_capture_method") || "manual_upload";
      const capturedUrl = textValue("sn_captured_url");
      const captureNote = textValue("sn_capture_note");
      const privacy = textValue("sn_privacy") || "private";
      const failures = [];
      let imported = 0;
      for (const file of files) {
        try {
          const bytes = new Uint8Array(await file.arrayBuffer());
          const hash = await Core.sha256Hex(bytes);
          const mediaId = uniqueId("m");
          const fileName = safeMediaName(file.name);
          const path = `media/${mediaId}/${fileName}`;
          const now = new Date().toISOString();
          const extractedText = await Core.extractSnapshotText(bytes, file.type || "", file.name || fileName);
          const media = Core.normalizeMedia({
            id: mediaId,
            dossierId: "",
            personId: "",
            sourceId,
            title: `${source.title || "kopia źródła"} — ${file.name || fileName}`,
            file: path,
            kind: inferMediaKind(file),
            description: "",
            privacy,
            role: "source_snapshot",
            capturedAt,
            capturedUrl,
            captureMethod,
            captureNote,
            extractedText,
            contentType: file.type || "",
            contentHash: hash,
            sizeBytes: bytes.length,
            createdAt: now,
            updatedAt: now,
          });
          state.vault.index.media = state.vault.index.media || [];
          state.vault.index.media.push(media);
          state.vault.files.set(path, { text: "", bytes });
          state.vault.hashes.set(path, hash);
          imported += 1;
        } catch (error) {
          failures.push(`${file.name}: ${error.message}`);
        }
      }
      if (imported) {
        closeEditor();
        afterEdit();
        const persistenceHint = state.vault.handle
          ? "Zapisz vault, aby utrwalić zmiany."
          : "Wyeksportuj ZIP, aby utrwalić zmiany.";
        toast(`Dodano ${imported} ${plural(imported, "kopię", "kopie", "kopii")} źródła. ${persistenceHint}`);
      }
      if (failures.length) {
        showReportDialog(
          "Nie udało się dodać części kopii",
          `<ul class="error-list">${failures.map((failure) => `<li>${esc(failure)}</li>`).join("")}</ul>`
        );
      }
    });
  }

  async function extractSourceSnapshotText(sourceId) {
    const snapshots = (state.vault.index.media || []).filter(
      (item) => item.sourceId === sourceId && item.role === "source_snapshot"
    );
    if (!snapshots.length) return;
    const failures = [];
    let updated = 0;
    for (const media of snapshots) {
      const entry = state.vault.files.get(media.file);
      if (!entry) {
        failures.push(`${media.title || media.file}: brak pliku w pamięci`);
        continue;
      }
      try {
        const bytes = entry.bytes || new TextEncoder().encode(entry.text || "");
        const text = await Core.extractSnapshotText(
          bytes,
          media.contentType || "",
          media.file.split("/").pop() || media.file
        );
        if (text !== String(media.extractedText || "")) {
          media.extractedText = text;
          media.updatedAt = new Date().toISOString();
          updated += 1;
        }
      } catch (error) {
        failures.push(`${media.title || media.file}: ${error.message}`);
      }
    }
    if (updated) {
      afterEdit();
      toast(`Wyodrębniono tekst z ${updated} ${plural(updated, "kopii", "kopii", "kopii")}.`);
    }
    if (failures.length) {
      showReportDialog(
        "Nie udało się wyodrębnić tekstu z części kopii",
        `<ul class="error-list">${failures.map((failure) => `<li>${esc(failure)}</li>`).join("")}</ul>`
      );
    }
  }

  async function importSnapshotFiles(event) {
    const files = Array.from(event.target.files || []);
    event.target.value = "";
    const sourceId = state.snapshotSourceId;
    state.snapshotSourceId = "";
    if (!files.length || !state.vault || !sourceId) return;
    openSnapshotDialog(sourceId, files);
  }

  async function createNewVault() {
    clearStartError();
    if (typeof window.showDirectoryPicker !== "function") {
      const archive = Core.writeZip(new Map([
        ["family-vault.json", JSON.stringify(Core.emptyIndex(), null, 2) + "\n"],
      ]));
      downloadBytes(archive, "family-vault.zip");
      toast("Pobrano pusty vault ZIP. Otwórz go przyciskiem Otwórz ZIP.");
      return;
    }
    try {
      const handle = await window.showDirectoryPicker({ mode: "readwrite" });
      for await (const entry of handle.values()) {
        throw new Error("wybrany katalog nie jest pusty; wybierz pusty katalog");
      }
      await handle.getDirectoryHandle("dossiers", { create: true });
      await handle.getDirectoryHandle("backups", { create: true });
      await handle.getDirectoryHandle("media", { create: true });
      await writeFileToDirectory(handle, "family-vault.json", JSON.stringify(Core.emptyIndex(), null, 2) + "\n");
      await loadDirectoryHandle(handle);
      toast("Utworzono nowy vault.");
    } catch (error) {
      if (error.name === "AbortError") return;
      showError("Nie udało się utworzyć vaulta: " + error.message);
    }
  }

  function handleAction(action, dataset) {
    switch (action) {
      case "new-person":
        openPersonEditor(null);
        break;
      case "edit-person":
        if (state.selectedPersonId) openPersonEditor(state.selectedPersonId);
        break;
      case "delete-person":
        deletePerson();
        break;
      case "new-relation":
        openRelationEditor();
        break;
      case "edit-relation":
        if (dataset.relationId) openRelationEditor(dataset.relationId);
        break;
      case "delete-relation":
        if (dataset.relationId) deleteRelation(dataset.relationId);
        break;
      case "new-event":
        openEventEditor(null);
        break;
      case "edit-event":
        if (dataset.eventId) openEventEditor(dataset.eventId);
        break;
      case "delete-event":
        if (dataset.eventId) deleteEvent(dataset.eventId);
        break;
      case "new-dossier":
        openDossierEditor(null);
        break;
      case "import-markdown":
        $("mdInput").click();
        break;
      case "edit-dossier":
        if (dataset.dossierId) openDossierEditor(dataset.dossierId);
        break;
      case "delete-dossier":
        if (dataset.dossierId) deleteDossier(dataset.dossierId);
        break;
      case "add-media":
        $("mediaInput").click();
        break;
      case "add-source-snapshot":
        if (dataset.sourceId || state.selectedSourceId) {
          state.snapshotSourceId = dataset.sourceId || state.selectedSourceId;
          $("snapshotInput").click();
        }
        break;
      case "extract-source-snapshot-text":
        if (dataset.sourceId || state.selectedSourceId) {
          extractSourceSnapshotText(dataset.sourceId || state.selectedSourceId);
        }
        break;
      case "delete-media":
        if (dataset.mediaId) deleteMedia(dataset.mediaId);
        break;
      case "new-research":
        openResearchEditor(null);
        break;
      case "edit-research":
        if (dataset.researchId) openResearchEditor(dataset.researchId);
        break;
      case "delete-research":
        if (dataset.researchId) deleteResearch(dataset.researchId);
        break;
      case "new-search":
        openSearchEditor(null);
        break;
      case "edit-search":
        if (dataset.searchId) openSearchEditor(dataset.searchId);
        break;
      case "delete-search":
        if (dataset.searchId) deleteSearch(dataset.searchId);
        break;
      case "restore-history":
        if (dataset.historyPath) restoreHistory(dataset.historyPath);
        break;
      case "download-backup-package":
        downloadBackupPackage();
        break;
      case "import-structured":
        openStructuredImportDialog();
        break;
      case "export-structured":
        if (dataset.kind) exportStructured(dataset.kind);
        break;
      case "export-gedcom":
        exportGedcomDownload();
        break;
      case "show-more-people":
        state.peopleLimit += 200;
        renderSidebar();
        break;
      case "show-more-documents":
        state.documentLimit += 200;
        render();
        break;
      case "show-more-search":
        state.searchLimit += 100;
        $("searchResults").innerHTML = renderSearchResults(state.searchQuery);
        break;
      case "new-source":
        openSourceEditor(null);
        break;
      case "edit-source":
        if (dataset.sourceId) openSourceEditor(dataset.sourceId);
        break;
      case "delete-source":
        if (dataset.sourceId) deleteSource(dataset.sourceId);
        break;
      case "mark-link-checked":
        if (dataset.sourceId) markLinkChecked(dataset.sourceId);
        break;
      default:
        break;
    }
  }

  function fileTexts() {
    return new Map([...state.vault.files].map(([path, entry]) => [path, entry.text]));
  }

  function refreshReport() {
    state.vault.report = Core.validateIndex(state.vault.index, fileTexts(), state.vault.hashes);
  }

  function refreshSearchIndex() {
    state.vault.searchIndex = Core.buildSearchIndex(state.vault.index, fileTexts());
  }

  function afterEdit() {
    if (!state.vault) return;
    state.vault.maps = buildMaps(state.vault.index);
    refreshReport();
    refreshSearchIndex();
    pushHistorySnapshot();
    state.dirty = true;
    render();
  }

  async function readBackupEntries(handle) {
    let backups;
    try {
      backups = await handle.getDirectoryHandle("backups");
    } catch (error) {
      if (error.name !== "NotFoundError") console.warn("Nie udało się odczytać katalogu backups", error);
      return [];
    }
    const entries = [];
    async function addEntry(fileHandle, path, kind) {
      const file = await fileHandle.getFile();
      entries.push({
        path,
        name: fileHandle.name,
        kind,
        size: file.size,
        lastModified: file.lastModified,
        handle: fileHandle,
      });
    }
    for await (const entry of backups.values()) {
      if (entry.kind === "file") {
        await addEntry(entry, `backups/${entry.name}`, "index");
      } else if (entry.kind === "directory" && (entry.name === "dossiers" || entry.name === "media")) {
        for await (const child of entry.values()) {
          if (child.kind === "file") {
            await addEntry(child, `backups/${entry.name}/${child.name}`, entry.name);
          }
        }
      }
    }
    return entries.sort((a, b) => b.lastModified - a.lastModified);
  }

  function snapshotVaultState() {
    if (!state.vault) return null;
    return {
      index: clone(state.vault.index),
      files: new Map([...state.vault.files].map(([path, entry]) => [
        path,
        {
          text: entry.text,
          bytes: entry.bytes ? new Uint8Array(entry.bytes) : new TextEncoder().encode(entry.text || ""),
        },
      ])),
      hashes: new Map(state.vault.hashes),
      deletedFiles: new Set(state.vault.deletedFiles),
    };
  }

  function vaultMatchesBase() {
    if (!state.vault) return true;
    if (JSON.stringify(state.vault.index) !== JSON.stringify(state.vault.baseIndex)) return false;
    if (state.vault.deletedFiles.size) return false;
    if (state.vault.hashes.size !== state.vault.baseHashes.size) return false;
    for (const [path, hash] of state.vault.hashes) {
      if (state.vault.baseHashes.get(path) !== hash) return false;
    }
    return true;
  }

  function ensureSelectionValid() {
    if (!state.vault) return;
    const maps = state.vault.maps;
    if (state.selectedPersonId && !maps.people.has(state.selectedPersonId)) {
      state.rootId = Core.defaultRootId(state.vault.index);
      state.selectedPersonId = state.rootId;
    }
    if (state.selectedDossierId && !maps.dossiers.has(state.selectedDossierId)) {
      state.selectedDossierId = null;
    }
    if (state.selectedSourceId && !maps.sources.has(state.selectedSourceId)) {
      state.selectedSourceId = null;
    }
  }

  function restoreVaultSnapshot(snapshot) {
    if (!snapshot || !state.vault) return;
    state.restoringHistory = true;
    revokeMediaUrls();
    state.vault.index = clone(snapshot.index);
    state.vault.files = new Map([...snapshot.files].map(([path, entry]) => [
      path,
      { text: entry.text, bytes: new Uint8Array(entry.bytes) },
    ]));
    state.vault.hashes = new Map(snapshot.hashes);
    state.vault.deletedFiles = new Set(snapshot.deletedFiles);
    state.vault.maps = buildMaps(state.vault.index);
    refreshReport();
    refreshSearchIndex();
    ensureSelectionValid();
    state.dirty = !vaultMatchesBase();
    render();
    state.restoringHistory = false;
  }

  function resetHistory() {
    if (!state.vault) {
      state.undoStack = [];
      state.redoStack = [];
      return;
    }
    state.undoStack = [snapshotVaultState()];
    state.redoStack = [];
  }

  function pushHistorySnapshot() {
    if (!state.vault || state.restoringHistory) return;
    state.undoStack.push(snapshotVaultState());
    if (state.undoStack.length > 25) state.undoStack.shift();
    state.redoStack = [];
  }

  function undoVault() {
    if (!state.vault || state.undoStack.length <= 1) return;
    const current = state.undoStack.pop();
    state.redoStack.push(current);
    restoreVaultSnapshot(state.undoStack[state.undoStack.length - 1]);
  }

  function redoVault() {
    if (!state.vault || !state.redoStack.length) return;
    const next = state.redoStack.pop();
    state.undoStack.push(next);
    restoreVaultSnapshot(next);
  }

  function deletePerson() {
    const person = state.vault && state.vault.maps.people.get(state.selectedPersonId);
    if (!person) return;
    if (!window.confirm(`Usunąć osobę „${person.displayName || "NN"}” wraz z jej relacjami i wydarzeniami?`)) return;
    const index = state.vault.index;
    const id = person.id;
    index.people = index.people.filter((item) => item.id !== id);
    index.relationships = index.relationships.filter((relationship) => {
      if (relationship.type === "parent-child") return relationship.parent !== id && relationship.child !== id;
      if (relationship.type === "spouse") return relationship.personA !== id && relationship.personB !== id;
      return true;
    });
    index.events = index.events.filter((event) => event.personId !== id);
    for (const dossier of index.dossiers) dossier.subjectIds = dossier.subjectIds.filter((subjectId) => subjectId !== id);
    for (const media of index.media || []) {
      if (media.personId === id) media.personId = "";
    }
    for (const research of index.research || []) {
      research.subjectIds = (research.subjectIds || []).filter((subjectId) => subjectId !== id);
    }
    for (const search of index.searches || []) {
      search.subjectIds = (search.subjectIds || []).filter((subjectId) => subjectId !== id);
    }
    state.rootId = Core.defaultRootId(index);
    state.selectedPersonId = state.rootId;
    state.selectedDossierId = null;
    state.selectedSourceId = null;
    state.tab = "tree";
    afterEdit();
  }

  function markLinkChecked(sourceId) {
    if (!state.vault) return;
    const source = state.vault.maps.sources.get(sourceId);
    if (!source) return;
    const checkedAt = new Date().toISOString().slice(0, 10);
    source.linkCheckedAt = checkedAt;
    if (!source.linkStatus || source.linkStatus === "unknown") source.linkStatus = "alive";
    afterEdit();
    toast(`Oznaczono link jako sprawdzony (${checkedAt}).`);
  }

  function deleteSource(sourceId) {
    if (!state.vault) return;
    const source = state.vault.maps.sources.get(sourceId);
    if (!source) return;
    const snapshots = (state.vault.index.media || []).filter(
      (item) => item.sourceId === sourceId && item.role === "source_snapshot"
    );
    const suffix = snapshots.length
      ? ` Usunie to również ${snapshots.length} ${plural(snapshots.length, "kopię źródła", "kopie źródła", "kopii źródła")} (backupy zostaną zachowane w backups/media).`
      : "";
    if (!window.confirm(`Usunąć źródło „${source.title || "(bez tytułu)"}”?${suffix}`)) return;
    const index = state.vault.index;
    const snapshotIds = new Set(snapshots.map((item) => item.id));
    for (const media of snapshots) {
      state.vault.files.delete(media.file);
      state.vault.hashes.delete(media.file);
      if (state.vault.baseFiles.has(media.file)) {
        state.vault.deletedFiles.add(media.file);
      }
      const url = state.mediaUrls.get(media.file);
      if (url) {
        URL.revokeObjectURL(url);
        state.mediaUrls.delete(media.file);
      }
    }
    index.media = (index.media || []).filter((item) => !snapshotIds.has(item.id));
    index.sources = index.sources.filter((item) => item.id !== sourceId);
    for (const person of index.people) person.sources = (person.sources || []).filter((id) => id !== sourceId);
    for (const relationship of index.relationships) relationship.sources = (relationship.sources || []).filter((id) => id !== sourceId);
    for (const event of index.events) event.sources = (event.sources || []).filter((id) => id !== sourceId);
    for (const dossier of index.dossiers) dossier.sources = (dossier.sources || []).filter((id) => id !== sourceId);
    for (const research of index.research || []) {
      research.sources = (research.sources || []).filter((id) => id !== sourceId);
    }
    for (const media of index.media || []) {
      if (media.sourceId === sourceId) media.sourceId = "";
    }
    for (const search of index.searches || []) {
      search.sourceIds = (search.sourceIds || []).filter((reference) => reference !== sourceId);
    }
    state.selectedSourceId = null;
    afterEdit();
  }

  function deleteDossier(dossierId) {
    if (!state.vault) return;
    const dossier = state.vault.maps.dossiers.get(dossierId);
    if (!dossier) return;
    if (!window.confirm(`Usunąć dokument „${dossier.title || "(bez tytułu)"}”, jego media i plik Markdown? Kopie zostaną zachowane w backups/.`)) return;
    const path = dossier.file;
    state.vault.index.dossiers = state.vault.index.dossiers.filter((item) => item.id !== dossierId);
    state.vault.files.delete(path);
    state.vault.hashes.delete(path);
    if (state.vault.baseFiles.has(path)) {
      state.vault.deletedFiles.add(path);
    }
    const attachedMedia = (state.vault.index.media || []).filter((item) => item.dossierId === dossierId);
    for (const media of attachedMedia) {
      state.vault.files.delete(media.file);
      state.vault.hashes.delete(media.file);
      if (state.vault.baseFiles.has(media.file)) {
        state.vault.deletedFiles.add(media.file);
      }
      const url = state.mediaUrls.get(media.file);
      if (url) {
        URL.revokeObjectURL(url);
        state.mediaUrls.delete(media.file);
      }
    }
    state.vault.index.media = (state.vault.index.media || []).filter((item) => item.dossierId !== dossierId);
    for (const research of state.vault.index.research || []) {
      research.dossierIds = (research.dossierIds || []).filter((dossierRef) => dossierRef !== dossierId);
    }
    for (const search of state.vault.index.searches || []) {
      search.dossierIds = (search.dossierIds || []).filter((dossierRef) => dossierRef !== dossierId);
    }
    state.selectedDossierId = null;
    afterEdit();
  }

  function deleteEvent(eventId) {
    if (!state.vault) return;
    const index = state.vault.index;
    const event = index.events.find((item) => item.id === eventId);
    if (!event) return;
    if (!window.confirm(`Usunąć wydarzenie „${event.title || event.type}”?`)) return;
    index.events = index.events.filter((item) => item.id !== eventId);
    afterEdit();
  }

  function deleteRelation(relationId) {
    if (!state.vault) return;
    const index = state.vault.index;
    const relationship = index.relationships.find((item) => item.id === relationId);
    if (!relationship) return;
    if (!window.confirm("Usunąć tę relację?")) return;
    index.relationships = index.relationships.filter((item) => item.id !== relationId);
    afterEdit();
  }

  function uniqueId(prefix) {
    const index = state.vault.index;
    const used = new Set([
      ...index.people.map((item) => item.id),
      ...index.relationships.map((item) => item.id),
      ...index.events.map((item) => item.id),
      ...index.sources.map((item) => item.id),
      ...index.dossiers.map((item) => item.id),
      ...(index.media || []).map((item) => item.id),
      ...(index.research || []).map((item) => item.id),
      ...(index.searches || []).map((item) => item.id),
    ]);
    let id;
    do {
      const random = (window.crypto && window.crypto.randomUUID)
        ? window.crypto.randomUUID().replace(/-/g, "").slice(0, 12)
        : Math.random().toString(36).slice(2, 14);
      id = `${prefix}_${random}`;
    } while (used.has(id));
    return id;
  }

  function splitComma(value) {
    return String(value || "").split(",").map((item) => item.trim()).filter(Boolean);
  }

  function textValue(id) {
    const element = $(id);
    return element ? element.value.trim() : "";
  }

  function clearFieldErrors() {
    const dialog = $("editorDialog");
    if (!dialog) return;
    dialog.querySelectorAll(".field-error").forEach((node) => node.remove());
    dialog.querySelectorAll('[aria-invalid="true"]').forEach((field) => {
      field.removeAttribute("aria-invalid");
      field.removeAttribute("aria-describedby");
    });
  }

  function clearFieldError(fieldId) {
    const field = $(fieldId);
    if (!field) return;
    const describedBy = field.getAttribute("aria-describedby");
    if (describedBy) {
      const error = document.getElementById(describedBy);
      if (error && error.classList.contains("field-error")) error.remove();
      field.removeAttribute("aria-describedby");
    }
    if (field.getAttribute("aria-invalid") === "true") field.removeAttribute("aria-invalid");
  }

  function showFieldError(message, fieldId = "") {
    const dialog = $("editorDialog");
    if (!dialog) return;
    clearFieldErrors();
    const field = fieldId ? $(fieldId) : null;
    const error = document.createElement("p");
    error.className = "field-error";
    error.id = field ? `${fieldId}-error` : "editorDialogError";
    error.setAttribute("role", "alert");
    error.textContent = message;
    if (field) {
      const container = field.closest(".field") || field.parentElement;
      (container || dialog).appendChild(error);
      field.setAttribute("aria-invalid", "true");
      field.setAttribute("aria-describedby", error.id);
      if (typeof field.scrollIntoView === "function") field.scrollIntoView({ block: "nearest" });
      if (typeof field.focus === "function") field.focus();
    } else {
      const body = dialog.querySelector(".dialog-body");
      (body || dialog).prepend(error);
    }
  }

  function requireText(fieldId, message) {
    clearFieldErrors();
    const value = textValue(fieldId);
    if (!value) {
      showFieldError(message, fieldId);
      return "";
    }
    return value;
  }

  function firstValidationError(kind, collection, candidate) {
    const probe = clone(state.vault.index);
    const items = probe[collection] || [];
    const position = items.findIndex((item) => item.id === candidate.id);
    if (position >= 0) items[position] = candidate;
    else items.push(candidate);
    const report = Core.validateIndex(probe, fileTexts(), state.vault.hashes);
    const prefix = `${kind} ${candidate.id}`;
    return report.errors.find((error) =>
      error === prefix || error.startsWith(`${prefix}.`) || error.startsWith(`${prefix}:`)
    ) || "";
  }

  function fieldForValidationError(message, kind) {
    const text = String(message || "").toLowerCase();
    if (kind === "person") {
      for (const life of ["birth", "death", "burial"]) {
        if (text.includes(`.${life}.date.year`)) return `pe_${life}_year`;
        if (text.includes(`.${life}.date`)) return `pe_${life}_text`;
        if (text.includes(`.${life}.place`)) return `pe_${life}_place`;
        if (text.includes(`.${life}.note`)) return `pe_${life}_note`;
      }
      if (text.includes("death date must not precede birth date")) return "pe_death_year";
      if (text.includes(".displayname")) return "pe_name";
    }
    if (kind === "event") {
      if (text.includes(".date.year")) return "ee_year";
      if (text.includes(".date")) return "ee_text";
      if (text.includes(".place")) return "ee_place";
      if (text.includes(".title")) return "ee_title";
      if (text.includes(".description")) return "ee_description";
    }
    return "";
  }

  function checkedValues(name) {
    return [...document.querySelectorAll(`#editorDialog input[name="${name}"]:checked`)].map((input) => input.value);
  }

  function selectOptions(values, labels, selected) {
    return values.map((value) =>
      `<option value="${esc(value)}"${value === selected ? " selected" : ""}>${esc(labels[value] || value)}</option>`
    ).join("");
  }

  function sourceCheckboxes(selectedIds, name = "sources") {
    const sources = [...state.vault.maps.sources.values()].sort((a, b) =>
      String(a.title || "").localeCompare(String(b.title || ""), "pl")
    );
    if (!sources.length) return '<div class="check-empty">Brak źródeł.</div>';
    return `<div class="check-grid">${sources.map((source) =>
      `<label><input type="checkbox" name="${esc(name)}" value="${esc(source.id)}"${selectedIds.includes(source.id) ? " checked" : ""}>${esc(source.title || "(bez tytułu)")}</label>`
    ).join("")}</div>`;
  }

  function subjectCheckboxes(selectedIds, name = "subjects") {
    const people = Core.sortPeople(state.vault.index.people);
    if (!people.length) return '<div class="check-empty">Brak osób.</div>';
    return `<div class="check-grid">${people.map((person) =>
      `<label><input type="checkbox" name="${esc(name)}" value="${esc(person.id)}"${selectedIds.includes(person.id) ? " checked" : ""}>${esc(person.displayName || "NN")}</label>`
    ).join("")}</div>`;
  }

  function dossierCheckboxes(selectedIds, name = "dossiers") {
    const dossiers = [...state.vault.maps.dossiers.values()].sort((a, b) =>
      String(a.title || "").localeCompare(String(b.title || ""), "pl")
    );
    if (!dossiers.length) return '<div class="check-empty">Brak dokumentów.</div>';
    return `<div class="check-grid">${dossiers.map((dossier) =>
      `<label><input type="checkbox" name="${esc(name)}" value="${esc(dossier.id)}"${selectedIds.includes(dossier.id) ? " checked" : ""}>${esc(dossier.title || "(bez tytułu)")}</label>`
    ).join("")}</div>`;
  }

  function researchCheckboxes(selectedIds, name = "research") {
    const items = [...(state.vault.index.research || [])].sort((a, b) =>
      String(a.question || "").localeCompare(String(b.question || ""), "pl")
    );
    if (!items.length) return '<div class="check-empty">Brak badań.</div>';
    return `<div class="check-grid">${items.map((item) =>
      `<label><input type="checkbox" name="${esc(name)}" value="${esc(item.id)}"${selectedIds.includes(item.id) ? " checked" : ""}>${esc(item.question || "(bez pytania)")}</label>`
    ).join("")}</div>`;
  }

  function eventInputs(prefix, event, includeNote = false) {
    const date = event && event.date ? event.date : {};
    const noteField = includeNote
      ? `<div class="field full"><label for="${prefix}_note">Notatka daty</label><textarea id="${prefix}_note" rows="2">${esc(event && event.note ? event.note : "")}</textarea></div>`
      : "";
    return `
      <div class="field"><label for="${prefix}_text">Data (tekst)</label><input id="${prefix}_text" value="${esc(date.text || "")}"></div>
      <div class="field"><label for="${prefix}_year">Rok</label><input id="${prefix}_year" type="number" min="1" max="2200" value="${esc(date.year == null ? "" : date.year)}"></div>
      <div class="field"><label for="${prefix}_qual">Kwalifikator</label><select id="${prefix}_qual">${selectOptions(DATE_QUALIFIERS, DATEQ_PL, date.qualifier || "unknown")}</select></div>
      <div class="field"><label for="${prefix}_place">Miejsce</label><input id="${prefix}_place" value="${esc(event && event.place ? event.place : "")}"></div>${noteField}`;
  }

  function readEvent(prefix, oldEvent) {
    const text = textValue(`${prefix}_text`);
    const yearRaw = textValue(`${prefix}_year`);
    const year = yearRaw && Number.isFinite(Number(yearRaw)) ? Number(yearRaw) : null;
    const qualifier = textValue(`${prefix}_qual`) || "unknown";
    const place = textValue(`${prefix}_place`);
    const noteInput = $(`${prefix}_note`);
    const note = noteInput ? noteInput.value : (oldEvent && oldEvent.note ? oldEvent.note : "");
    if (!text && year === null && !place && !note) return null;
    const oldDate = oldEvent && oldEvent.date ? oldEvent.date : {};
    return {
      ...(oldEvent || {}),
      date: { ...oldDate, text, year, qualifier },
      place,
      note,
    };
  }

  function formShell(title, body, saveLabel, wide = false) {
    return `
      <div class="dialog-card">
        <div class="dialog-head">
          <h2>${esc(title)}</h2>
          <button type="button" class="icon-button" data-dialog-cancel aria-label="Zamknij">×</button>
        </div>
        <div class="dialog-body">${body}</div>
        <div class="dialog-actions">
          <button type="button" data-dialog-cancel>Anuluj</button>
          <button id="dialogSave" type="button" class="primary">${esc(saveLabel)}</button>
        </div>
      </div>`;
  }

  function openEditor(html, wide = false) {
    const dialog = $("editorDialog");
    editorReturnFocus = document.activeElement;
    dialog.classList.toggle("wide", wide);
    dialog.setAttribute("aria-modal", "true");
    dialog.innerHTML = html;
    const heading = dialog.querySelector("h2");
    if (heading) {
      heading.id = "editorDialogTitle";
      dialog.setAttribute("aria-labelledby", "editorDialogTitle");
      dialog.removeAttribute("aria-label");
    } else {
      dialog.removeAttribute("aria-labelledby");
      dialog.setAttribute("aria-label", "Edytor");
    }
    dialog.showModal();
    dialog.querySelectorAll("[data-dialog-cancel]").forEach((button) => {
      button.addEventListener("click", closeEditor);
    });
    const firstField = dialog.querySelector("input, select, textarea");
    const firstFocusable = firstField || dialog.querySelector("button");
    if (firstFocusable) firstFocusable.focus();
  }

  function closeEditor() {
    const dialog = $("editorDialog");
    if (dialog.open) dialog.close();
    dialog.innerHTML = "";
  }

  function openPersonEditor(personId) {
    const existing = personId ? state.vault.maps.people.get(personId) : null;
    if (personId && !existing) return;
    const person = existing || {
      displayName: "",
      altNames: [],
      sex: "U",
      confidence: "unknown",
      birth: null,
      death: null,
      burial: null,
      occupations: [],
      notes: "",
      sources: [],
    };
    const body = `
      <div class="form-grid">
        <div class="field full"><label for="pe_name">Nazwa wyświetlana</label><input id="pe_name" value="${esc(person.displayName || "")}"></div>
        <div class="field"><label for="pe_alt">Inne nazwiska (przecinkami)</label><input id="pe_alt" value="${esc((person.altNames || []).join(", "))}"></div>
        <div class="field"><label for="pe_sex">Płeć</label><select id="pe_sex">${selectOptions(Object.keys(SEX_PL), SEX_PL, person.sex || "U")}</select></div>
        <div class="field"><label for="pe_conf">Pewność</label><select id="pe_conf">${selectOptions(Object.keys(CONF_PL), CONF_PL, person.confidence || "unknown")}</select></div>
        <div class="form-section">Urodzenie</div>
        ${eventInputs("pe_birth", person.birth, true)}
        <div class="form-section">Śmierć</div>
        ${eventInputs("pe_death", person.death, true)}
        <div class="form-section">Pochówek</div>
        ${eventInputs("pe_burial", person.burial, true)}
        <div class="field full"><label for="pe_occ">Zawody (przecinkami)</label><input id="pe_occ" value="${esc((person.occupations || []).join(", "))}"></div>
        <div class="field full"><label for="pe_notes">Notatki</label><textarea id="pe_notes" rows="5">${esc(person.notes || "")}</textarea></div>
        <div class="field full"><span>Źródła</span>${sourceCheckboxes(person.sources || [])}</div>
      </div>`;
    openEditor(formShell(existing ? "Edytuj osobę" : "Nowa osoba", body, "Zapisz osobę"));
    $("dialogSave").addEventListener("click", () => {
      const name = requireText("pe_name", "Nazwa osoby jest wymagana.");
      if (!name) return;
      const updated = Core.normalizePerson({
        id: existing ? existing.id : uniqueId("p"),
        displayName: name,
        altNames: splitComma(textValue("pe_alt")),
        sex: textValue("pe_sex"),
        confidence: textValue("pe_conf"),
        birth: readEvent("pe_birth", existing && existing.birth),
        death: readEvent("pe_death", existing && existing.death),
        burial: readEvent("pe_burial", existing && existing.burial),
        occupations: splitComma(textValue("pe_occ")),
        notes: $("pe_notes").value,
        sources: checkedValues("sources"),
      });
      const validationError = firstValidationError("person", "people", updated);
      if (validationError) {
        showFieldError(
          humanizeValidationMessage(validationError, {
            [`person:${updated.id}`]: updated.displayName || "NN",
          }),
          fieldForValidationError(validationError, "person")
        );
        return;
      }
      if (existing) {
        Object.assign(existing, updated);
      } else {
        state.vault.index.people.push(updated);
        state.selectedPersonId = updated.id;
        state.selectedDossierId = null;
        state.selectedSourceId = null;
        state.tab = "tree";
        if (!state.rootId) state.rootId = updated.id;
      }
      closeEditor();
      afterEdit();
      toast(existing ? "Zaktualizowano osobę." : "Dodano osobę.");
    });
  }

  function openEventEditor(eventId) {
    const existing = eventId ? state.vault.maps.eventsByPerson.get(state.selectedPersonId)?.find((event) => event.id === eventId) || state.vault.index.events.find((event) => event.id === eventId) : null;
    if (eventId && !existing) return;
    const personId = existing ? existing.personId : state.selectedPersonId;
    const person = personId ? state.vault.maps.people.get(personId) : null;
    if (!personId || !person) {
      toast("Najpierw wybierz osobę.");
      return;
    }
    const event = existing || {
      type: "other",
      date: null,
      title: "",
      description: "",
      place: "",
      sources: [],
      confidence: "unknown",
    };
    const body = `
      <p class="field-note">Osoba: ${esc(person.displayName || "NN")}</p>
      <div class="form-grid">
        <div class="field"><label for="ee_type">Typ wydarzenia</label><select id="ee_type">${selectOptions(Object.keys(EVENT_PL), EVENT_PL, event.type || "other")}</select></div>
        <div class="field"><label for="ee_conf">Pewność</label><select id="ee_conf">${selectOptions(Object.keys(CONF_PL), CONF_PL, event.confidence || "unknown")}</select></div>
        <div class="form-section">Data i miejsce</div>
        ${eventInputs("ee", event)}
        <div class="field full"><label for="ee_title">Tytuł</label><input id="ee_title" value="${esc(event.title || "")}"></div>
        <div class="field full"><label for="ee_description">Opis</label><textarea id="ee_description" rows="4">${esc(event.description || "")}</textarea></div>
        <div class="field full"><span>Źródła</span>${sourceCheckboxes(event.sources || [])}</div>
      </div>`;
    openEditor(formShell(existing ? "Edytuj wydarzenie" : "Nowe wydarzenie", body, "Zapisz wydarzenie"));
    $("dialogSave").addEventListener("click", () => {
      const title = requireText("ee_title", "Tytuł wydarzenia jest wymagany.");
      if (!title) return;
      const eventDate = readEvent("ee", existing && existing.date ? existing : null);
      const updated = {
        id: existing ? existing.id : uniqueId("e"),
        personId,
        type: textValue("ee_type"),
        date: eventDate ? eventDate.date : null,
        title,
        description: $("ee_description").value,
        place: eventDate ? eventDate.place : "",
        sources: checkedValues("sources"),
        confidence: textValue("ee_conf"),
      };
      const validationError = firstValidationError("event", "events", updated);
      if (validationError) {
        showFieldError(
          humanizeValidationMessage(validationError, {
            [`event:${updated.id}`]: updated.title || "(bez tytułu)",
          }),
          fieldForValidationError(validationError, "event")
        );
        return;
      }
      if (existing) {
        Object.assign(existing, updated);
      } else {
        state.vault.index.events.push(updated);
      }
      closeEditor();
      afterEdit();
      toast(existing ? "Zaktualizowano wydarzenie." : "Dodano wydarzenie.");
    });
  }

  function openSourceEditor(sourceId) {
    const existing = sourceId ? state.vault.maps.sources.get(sourceId) : null;
    if (sourceId && !existing) return;
    const source = existing || {
      title: "",
      author: "",
      publication: "",
      date: "",
      url: "",
      citation: "",
      accessed: "",
      notes: "",
      linkStatus: "unknown",
      linkCheckedAt: "",
      reviewIntervalDays: 0,
    };
    const body = `
      <div class="form-grid">
        <div class="field full"><label for="se_title">Tytuł</label><input id="se_title" value="${esc(source.title || "")}"></div>
        <div class="field"><label for="se_author">Autor</label><input id="se_author" value="${esc(source.author || "")}"></div>
        <div class="field"><label for="se_publication">Publikacja</label><input id="se_publication" value="${esc(source.publication || "")}"></div>
        <div class="field"><label for="se_date">Data</label><input id="se_date" value="${esc(source.date || "")}"></div>
        <div class="field"><label for="se_accessed">Dostęp</label><input id="se_accessed" value="${esc(source.accessed || "")}"></div>
        <div class="field"><label for="se_link_status">Status linku</label><select id="se_link_status">${selectOptions(Object.keys(LINK_STATUS_PL), LINK_STATUS_PL, source.linkStatus || "unknown")}</select></div>
        <div class="field"><label for="se_link_checked">Sprawdzono link (RRRR-MM-DD)</label><input id="se_link_checked" value="${esc(source.linkCheckedAt || "")}"></div>
        <div class="field"><label for="se_review_interval">Przegląd co (dni; 0 = domyślnie 365)</label><input id="se_review_interval" type="number" min="0" max="3650" step="1" value="${esc(source.reviewIntervalDays || 0)}"></div>
        <div class="field full"><label for="se_url">URL</label><input id="se_url" value="${esc(source.url || "")}"></div>
        <div class="field full"><label for="se_citation">Cytowanie</label><textarea id="se_citation" rows="3">${esc(source.citation || "")}</textarea></div>
        <div class="field full"><label for="se_notes">Notatki</label><textarea id="se_notes" rows="3">${esc(source.notes || "")}</textarea></div>
      </div>`;
    openEditor(formShell(existing ? "Edytuj źródło" : "Nowe źródło", body, "Zapisz źródło"));
    $("dialogSave").addEventListener("click", () => {
      const title = requireText("se_title", "Tytuł źródła jest wymagany.");
      if (!title) return;
      const intervalRaw = textValue("se_review_interval");
      const reviewIntervalDays = intervalRaw === "" ? 0 : Number(intervalRaw);
      if (!Number.isInteger(reviewIntervalDays) || reviewIntervalDays < 0 || reviewIntervalDays > 3650) {
        showFieldError("Interwał przeglądu musi być liczbą całkowitą od 0 do 3650 dni.", "se_review_interval");
        return;
      }
      const updated = {
        id: existing ? existing.id : uniqueId("s"),
        title,
        author: textValue("se_author"),
        publication: textValue("se_publication"),
        date: textValue("se_date"),
        url: textValue("se_url"),
        citation: $("se_citation").value,
        accessed: textValue("se_accessed"),
        notes: $("se_notes").value,
        linkStatus: textValue("se_link_status") || "unknown",
        linkCheckedAt: textValue("se_link_checked"),
        reviewIntervalDays,
      };
      if (existing) {
        Object.assign(existing, updated);
      } else {
        state.vault.index.sources.push(updated);
        state.tab = "sources";
        state.selectedSourceId = updated.id;
        state.selectedPersonId = null;
        state.selectedDossierId = null;
      }
      closeEditor();
      afterEdit();
      toast(existing ? "Zaktualizowano źródło." : "Dodano źródło.");
    });
  }

  function openRelationEditor(relationId = null) {
    const selectedId = state.selectedPersonId;
    if (!selectedId) return;
    const index = state.vault.index;
    const existing = relationId ? index.relationships.find((item) => item.id === relationId) : null;
    if (relationId && !existing) return;
    let defaultType = "parent";
    let defaultOther = "";
    if (existing) {
      if (existing.type === "spouse") {
        defaultType = "spouse";
        defaultOther = existing.personA === selectedId ? existing.personB : existing.personA;
      } else if (existing.parent === selectedId) {
        defaultType = "child";
        defaultOther = existing.child;
      } else {
        defaultType = "parent";
        defaultOther = existing.parent;
      }
    }
    const others = Core.sortPeople(index.people).filter((person) => person.id !== selectedId);
    if (!others.length) {
      toast("Brak innych osób, z którymi można utworzyć relację.");
      return;
    }
    const otherOptions = others.map((person) =>
      `<option value="${esc(person.id)}"${person.id === defaultOther ? " selected" : ""}>${esc(person.displayName || "NN")}</option>`
    ).join("");
    const body = `
      <div class="form-grid">
        <div class="field"><label for="re_type">Typ relacji</label><select id="re_type">
          <option value="parent"${defaultType === "parent" ? " selected" : ""}>inna osoba jest rodzicem wybranej</option>
          <option value="child"${defaultType === "child" ? " selected" : ""}>inna osoba jest dzieckiem wybranej</option>
          <option value="spouse"${defaultType === "spouse" ? " selected" : ""}>małżonek / partner</option>
        </select></div>
        <div class="field"><label for="re_other">Inna osoba</label><select id="re_other">${otherOptions}</select></div>
        <div class="field" id="re_qualifier_field"><label for="re_qualifier">Kwalifikator (rodzic/dziecko)</label><select id="re_qualifier">${selectOptions(Object.keys(PARENT_PL), PARENT_PL, existing && existing.qualifier ? existing.qualifier : "unknown")}</select></div>
        <div class="field hidden" id="re_status_field"><label for="re_status">Status (małżonek)</label><select id="re_status">${selectOptions(Object.keys(SPOUSE_PL), SPOUSE_PL, existing && existing.status ? existing.status : "unknown")}</select></div>
        <div class="field"><label for="re_conf">Pewność</label><select id="re_conf">${selectOptions(Object.keys(CONF_PL), CONF_PL, existing && existing.confidence ? existing.confidence : "unknown")}</select></div>
        <div class="field full"><label for="re_notes">Notatki</label><textarea id="re_notes" rows="3">${esc(existing && existing.notes ? existing.notes : "")}</textarea></div>
        <div class="field full"><span>Źródła</span>${sourceCheckboxes(existing && existing.sources ? existing.sources : [])}</div>
      </div>`;
    openEditor(formShell(existing ? "Edytuj relację" : "Nowa relacja", body, existing ? "Zapisz relację" : "Dodaj relację"));
    const typeSelect = $("re_type");
    const updateVisibility = () => {
      const spouse = typeSelect.value === "spouse";
      $("re_qualifier_field").classList.toggle("hidden", spouse);
      $("re_status_field").classList.toggle("hidden", !spouse);
    };
    typeSelect.addEventListener("change", updateVisibility);
    updateVisibility();
    $("dialogSave").addEventListener("click", () => {
      const type = textValue("re_type");
      const otherId = textValue("re_other");
      const relationship = {
        id: existing ? existing.id : uniqueId("r"),
        type: type === "spouse" ? "spouse" : "parent-child",
        confidence: textValue("re_conf"),
        notes: $("re_notes").value,
        sources: checkedValues("sources"),
      };
      if (type === "spouse") {
        relationship.personA = selectedId;
        relationship.personB = otherId;
        relationship.status = textValue("re_status");
      } else if (type === "parent") {
        relationship.parent = otherId;
        relationship.child = selectedId;
        relationship.qualifier = textValue("re_qualifier");
      } else {
        relationship.parent = selectedId;
        relationship.child = otherId;
        relationship.qualifier = textValue("re_qualifier");
      }
      const probe = clone(index);
      if (existing) {
        const position = probe.relationships.findIndex((item) => item.id === existing.id);
        probe.relationships[position] = relationship;
      } else {
        probe.relationships.push(relationship);
      }
      const report = Core.validateIndex(probe, fileTexts(), state.vault.hashes);
      const existingErrors = new Set(state.vault.report.errors);
      const newErrors = report.errors.filter((error) =>
        !existingErrors.has(error) || error.includes(relationship.id)
      );
      if (newErrors.length) {
        const selectedPerson = state.vault.maps.people.get(selectedId);
        const otherPerson = state.vault.maps.people.get(otherId);
        const relationLabel = `${selectedPerson ? (selectedPerson.displayName || "NN") : selectedId} – ${otherPerson ? (otherPerson.displayName || "NN") : otherId}`;
        showFieldError(
          humanizeValidationMessage(newErrors[0] || "Nieprawidłowa relacja.", {
            [`relationship:${relationship.id}`]: relationLabel,
          }),
          "re_other"
        );
        return;
      }
      if (existing) {
        const position = index.relationships.findIndex((item) => item.id === existing.id);
        index.relationships[position] = relationship;
      } else {
        index.relationships.push(relationship);
      }
      closeEditor();
      afterEdit();
      toast(existing ? "Zaktualizowano relację." : "Dodano relację.");
    });
  }

  function openDossierEditor(dossierId, prefill = null) {
    const existing = dossierId ? state.vault.maps.dossiers.get(dossierId) : null;
    if (dossierId && !existing) return;
    const dossier = existing || {
      title: prefill && prefill.title ? prefill.title : "",
      kind: prefill && prefill.kind ? prefill.kind : "biography",
      subjectIds: [],
      sources: [],
      tags: [],
      confidence: "unknown",
      privacy: "private",
    };
    const existingEntry = existing ? state.vault.files.get(existing.file) : null;
    const content = existingEntry
      ? existingEntry.text
      : (prefill && typeof prefill.content === "string" ? prefill.content : "");
    const body = `
      <div class="form-grid">
        <div class="field full"><label for="de_title">Tytuł</label><input id="de_title" value="${esc(dossier.title || "")}"></div>
        <div class="field"><label for="de_kind">Typ dokumentu</label><select id="de_kind">${selectOptions(Object.keys(KIND_PL), KIND_PL, dossier.kind || "other")}</select></div>
        <div class="field"><label for="de_conf">Pewność</label><select id="de_conf">${selectOptions(Object.keys(CONF_PL), CONF_PL, dossier.confidence || "unknown")}</select></div>
        <div class="field"><label for="de_privacy">Prywatność</label><select id="de_privacy">${selectOptions(Object.keys(PRIVACY_PL), PRIVACY_PL, dossier.privacy || "private")}</select></div>
        <div class="field"><label for="de_tags">Tagi (przecinkami)</label><input id="de_tags" value="${esc((dossier.tags || []).join(", "))}"></div>
        <div class="field full"><span>Osoby</span>${subjectCheckboxes(dossier.subjectIds || [])}</div>
        <div class="field full"><span>Źródła</span>${sourceCheckboxes(dossier.sources || [])}</div>
      </div>
      <div class="doc-editor-grid">
        <div class="field"><label for="de_content">Treść Markdown</label><textarea id="de_content" class="code" spellcheck="false">${esc(content)}</textarea></div>
        <div class="doc-editor-preview"><h3>Podgląd</h3><div id="de_preview" class="markdown"></div></div>
      </div>`;
    openEditor(formShell(existing ? "Edytuj dokument" : (prefill ? "Importuj dokument" : "Nowy dokument"), body, "Zapisz dokument", true), true);
    const updatePreview = () => {
      $("de_preview").innerHTML = Core.renderMarkdown($("de_content").value);
    };
    $("de_content").addEventListener("input", updatePreview);
    updatePreview();
    $("dialogSave").addEventListener("click", async () => {
      const title = requireText("de_title", "Tytuł dokumentu jest wymagany.");
      if (!title) return;
      if (!window.crypto || !window.crypto.subtle) {
        showFieldError("Zapis dokumentu wymaga Web Crypto (SHA-256). Otwórz aplikację przez HTTPS albo localhost.");
        return;
      }
      const contentValue = $("de_content").value;
      const bytes = new TextEncoder().encode(contentValue);
      try {
        const hash = await Core.sha256Hex(bytes);
        const id = existing ? existing.id : uniqueId("d");
        const file = `dossiers/${id}.md`;
        const now = new Date().toISOString();
        const metadata = {
          ...(existing || {}),
          id,
          kind: textValue("de_kind"),
          title,
          subjectIds: checkedValues("subjects"),
          file,
          sources: checkedValues("sources"),
          tags: splitComma(textValue("de_tags")),
          confidence: textValue("de_conf"),
          privacy: textValue("de_privacy"),
          contentHash: hash,
          sizeBytes: bytes.length,
          createdAt: existing && existing.createdAt ? existing.createdAt : now,
          updatedAt: now,
        };
        state.vault.files.set(file, { text: contentValue, bytes });
        state.vault.hashes.set(file, hash);
        if (existing) {
          const position = state.vault.index.dossiers.findIndex((item) => item.id === id);
          state.vault.index.dossiers[position] = metadata;
        } else {
          state.vault.index.dossiers.push(metadata);
        }
        state.tab = "documents";
        state.selectedDossierId = id;
        state.selectedPersonId = null;
        state.selectedSourceId = null;
        closeEditor();
        afterEdit();
        toast(existing ? "Zaktualizowano dokument." : "Dodano dokument.");
      } catch (error) {
        showFieldError("Nie udało się zapisać dokumentu: " + error.message);
      }
    });
  }

  function downloadBytes(bytes, filename) {
    const blob = new Blob([bytes], { type: "application/zip" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function downloadText(text, filename, type) {
    const blob = new Blob([text], { type: type || "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  const PRIVACY_EXPORT_ORDER = { public: 0, family: 1, private: 2 };

  function buildFilteredExport(privacy, redactions) {
    const source = clone(state.vault.index);
    const limit = PRIVACY_EXPORT_ORDER[privacy] ?? 2;
    const omittedDossiers = [];
    const keptDossiers = [];
    for (const dossier of source.dossiers || []) {
      if ((PRIVACY_EXPORT_ORDER[dossier.privacy] ?? 2) > limit) omittedDossiers.push(dossier.id);
      else keptDossiers.push(dossier);
    }
    const keptDossierIds = new Set(keptDossiers.map((dossier) => dossier.id));
    const omittedMedia = [];
    const keptMedia = [];
    for (const media of source.media || []) {
      if ((PRIVACY_EXPORT_ORDER[media.privacy] ?? 2) > limit) {
        omittedMedia.push(media.id);
      } else if (media.dossierId && !keptDossierIds.has(media.dossierId)) {
        omittedMedia.push(media.id);
      } else {
        keptMedia.push(media);
      }
    }
    const omittedDossierSet = new Set(omittedDossiers);
    source.dossiers = keptDossiers;
    source.media = keptMedia;
    const omittedSearches = [];
    if (privacy !== "private") {
      for (const search of source.searches || []) omittedSearches.push(search.id);
      source.searches = [];
    }
    for (const research of source.research || []) {
      research.dossierIds = (research.dossierIds || []).filter((id) => !omittedDossierSet.has(id));
    }
    if (redactions.has("notes")) {
      for (const collection of ["people", "relationships", "sources", "research"]) {
        for (const item of source[collection] || []) item.notes = "";
      }
      for (const item of source.searches || []) {
        item.notes = "";
        item.resultSummary = "";
        item.coverageNote = "";
        item.blockedReason = "";
      }
    }
    if (redactions.has("urls")) {
      for (const item of source.sources || []) item.url = "";
    }
    if (redactions.has("citations")) {
      for (const item of source.sources || []) item.citation = "";
    }
    if (redactions.has("descriptions")) {
      for (const item of source.events || []) item.description = "";
      for (const item of source.media || []) item.description = "";
    }
    const texts = new Map();
    const hashes = new Map();
    for (const dossier of keptDossiers) {
      const entry = state.vault.files.get(dossier.file);
      if (!entry) throw new Error("Brak treści dokumentu " + dossier.file);
      texts.set(dossier.file, entry.text);
      hashes.set(dossier.file, state.vault.hashes.get(dossier.file));
    }
    for (const media of keptMedia) {
      const entry = state.vault.files.get(media.file);
      if (!entry) throw new Error("Brak pliku media " + media.file);
      texts.set(media.file, "");
      hashes.set(media.file, state.vault.hashes.get(media.file));
    }
    const report = Core.validateIndex(source, texts, hashes);
    if (!report.ok) throw new Error("Wybrany eksport nie przechodzi walidacji: " + (report.errors[0] || "błąd"));
    const entries = new Map();
    entries.set("family-vault.json", new TextEncoder().encode(JSON.stringify(source, null, 2) + "\n"));
    for (const dossier of keptDossiers) {
      entries.set(dossier.file, state.vault.files.get(dossier.file).bytes);
    }
    for (const media of keptMedia) {
      entries.set(media.file, state.vault.files.get(media.file).bytes);
    }
    return {
      index: source,
      entries,
      omitted: { dossiers: omittedDossiers, media: omittedMedia, searches: omittedSearches },
      redacted: [...redactions].sort(),
      report,
    };
  }

  async function exportFilteredZip(privacy, redactions) {
    try {
      const result = buildFilteredExport(privacy, redactions);
      const archive = Core.writeZip(result.entries);
      downloadBytes(archive, `family-vault-${privacy}.zip`);
      const details = [];
      if (result.omitted.dossiers.length) details.push(`Pominięto dokumenty: ${result.omitted.dossiers.join(", ")}`);
      if (result.omitted.media.length) details.push(`Pominięto media: ${result.omitted.media.join(", ")}`);
      if (result.omitted.searches && result.omitted.searches.length) details.push(`Pominięto kwerendy: ${result.omitted.searches.join(", ")}`);
      if (result.redacted.length) details.push(`Wyczyszczone pola: ${result.redacted.join(", ")}`);
      if (details.length) {
        showReportDialog("Raport eksportu", `<p>Wybrano poziom: <strong>${esc(privacy)}</strong>.</p><ul>${details.map((item) => `<li>${esc(item)}</li>`).join("")}</ul><p class="field-note">Treść plików Markdown nie jest częściowo redagowana.</p>`);
      } else {
        toast("Pobrano ZIP.");
      }
    } catch (error) {
      toast("Nie udało się wyeksportować ZIP-a: " + error.message);
    }
  }

  function openExportDialog() {
    const body = `
      <div class="form-grid">
        <div class="field full"><label for="ex_privacy">Maksymalna widoczność</label>
          <select id="ex_privacy">
            <option value="public">public — tylko dokumenty i media publiczne</option>
            <option value="family">family — publiczne + rodzinne</option>
            <option value="private" selected>private — wszystkie dane</option>
          </select>
        </div>
        <div class="field full"><span>Redaguj pola indeksu (treść dokumentów pozostaje bez zmian)</span>
          <div class="check-grid">
            <label><input type="checkbox" name="redact" value="notes">notatki</label>
            <label><input type="checkbox" name="redact" value="urls">URL-e źródeł</label>
            <label><input type="checkbox" name="redact" value="citations">cytowania</label>
            <label><input type="checkbox" name="redact" value="descriptions">opisy wydarzeń i mediów</label>
          </div>
        </div>
      </div>
      <p class="field-note">Eksport obejmuje indeks, wskazane pliki dossiers/ i media/. Backupy i audyt nie są pakowane.</p>`;
    openEditor(formShell("Eksport ZIP", body, "Eksportuj ZIP"));
    $("dialogSave").addEventListener("click", () => {
      const privacy = textValue("ex_privacy");
      const redactions = new Set(checkedValues("redact"));
      closeEditor();
      exportFilteredZip(privacy, redactions);
    });
  }

  async function writeFileToDirectory(directory, name, data) {
    const fileHandle = await directory.getFileHandle(name, { create: true });
    const writable = await fileHandle.createWritable();
    try {
      await writable.write(data);
      await writable.close();
    } catch (error) {
      try {
        if (typeof writable.abort === "function") await writable.abort();
      } catch (abortError) {
        // ignore rollback error of a failed write
      }
      throw error;
    }
  }

  async function readOptionalBytes(directory, name) {
    try {
      const fileHandle = await directory.getFileHandle(name);
      const file = await fileHandle.getFile();
      return new Uint8Array(await file.arrayBuffer());
    } catch (error) {
      if (error.name === "NotFoundError") return null;
      throw error;
    }
  }

  function parseVaultPath(path) {
    if (path.startsWith("dossiers/") && path.endsWith(".md")) {
      const fileName = path.slice("dossiers/".length);
      if (fileName && !fileName.includes("/")) {
        return {
          kind: "dossier",
          id: fileName.slice(0, -".md".length),
          parentParts: ["dossiers"],
          fileName,
        };
      }
    }
    if (path.startsWith("media/")) {
      const parts = path.split("/");
      if (parts.length === 3 && parts[1] && parts[2]) {
        return {
          kind: "media",
          id: parts[1],
          parentParts: ["media", parts[1]],
          fileName: parts[2],
        };
      }
    }
    throw new Error("Nieobsługiwana ścieżka pliku: " + path);
  }

  async function getVaultParentDirectory(root, parsed, create = true) {
    let directory = root;
    for (const part of parsed.parentParts) {
      directory = await directory.getDirectoryHandle(part, { create });
    }
    return directory;
  }

  async function readOptionalVaultFile(root, path) {
    const parsed = parseVaultPath(path);
    let directory;
    try {
      directory = await getVaultParentDirectory(root, parsed, false);
    } catch (error) {
      if (error.name === "NotFoundError") return null;
      throw error;
    }
    return readOptionalBytes(directory, parsed.fileName);
  }

  async function writeVaultFile(root, path, data) {
    const parsed = parseVaultPath(path);
    const directory = await getVaultParentDirectory(root, parsed, true);
    await writeFileToDirectory(directory, parsed.fileName, data);
  }

  async function removeVaultFile(root, path) {
    const parsed = parseVaultPath(path);
    const directory = await getVaultParentDirectory(root, parsed, false);
    await directory.removeEntry(parsed.fileName);
  }

  async function backupMedia(root, mediaId, fileName, currentBytes) {
    const backups = await root.getDirectoryHandle("backups", { create: true });
    const mediaBackups = await backups.getDirectoryHandle("media", { create: true });
    const dot = fileName.lastIndexOf(".");
    const suffix = dot >= 0 ? fileName.slice(dot) : "";
    const name = `${mediaId}.${timestampToken()}${suffix}`;
    await writeFileToDirectory(mediaBackups, name, currentBytes);
    await pruneDirectory(mediaBackups, `${mediaId}.`, suffix, 5);
  }

  function timestampToken() {
    return `${new Date().toISOString().replace(/[-:.]/g, "")}-${Math.random().toString(36).slice(2, 8)}`;
  }

  async function pruneDirectory(directory, prefix, suffix, keep) {
    const names = [];
    for await (const entry of directory.values()) {
      if (entry.kind === "file" && entry.name.startsWith(prefix) && entry.name.endsWith(suffix)) {
        names.push(entry.name);
      }
    }
    names.sort();
    for (const name of names.slice(0, Math.max(0, names.length - keep))) {
      try {
        await directory.removeEntry(name);
      } catch (error) {
        // Pruning is housekeeping; keep the save result even if it fails.
      }
    }
  }

  async function backupIndex(root, currentBytes) {
    const backups = await root.getDirectoryHandle("backups", { create: true });
    const name = `family-vault.json.${timestampToken()}.bak`;
    await writeFileToDirectory(backups, name, currentBytes);
    await pruneDirectory(backups, "family-vault.json.", ".bak", 20);
  }

  async function backupDossier(root, dossierId, currentBytes) {
    const backups = await root.getDirectoryHandle("backups", { create: true });
    const dossierBackups = await backups.getDirectoryHandle("dossiers", { create: true });
    const name = `${dossierId}.${timestampToken()}.md`;
    await writeFileToDirectory(dossierBackups, name, currentBytes);
    await pruneDirectory(dossierBackups, `${dossierId}.`, ".md", 5);
  }

  async function saveToDirectory() {
    const root = state.vault.handle;
    if (!root) throw new Error("Brak uchwytu katalogu.");
    const currentBytes = await readOptionalBytes(root, "family-vault.json");
    if (!currentBytes) throw new Error("Brak pliku family-vault.json w katalogu vaulta.");
    let currentIndex;
    try {
      currentIndex = Core.normalizeIndex(JSON.parse(Core.decodeUtf8(currentBytes)));
    } catch (error) {
      throw new Error("Nie można odczytać aktualnego indeksu: " + error.message);
    }
    if (currentIndex.revision !== state.vault.index.revision) {
      throw new Error(
        `Konflikt rewizji: plik family-vault.json ma rewizję ${currentIndex.revision}, ` +
        `a ta karta pracuje na rewizji ${state.vault.index.revision}. Odrzuć zmiany i otwórz vault ponownie.`
      );
    }
    const report = Core.validateIndex(state.vault.index, fileTexts(), state.vault.hashes);
    if (!report.ok) throw new Error("Baza nie przechodzi walidacji: " + (report.errors[0] || "błąd"));

    const changes = [];
    for (const [path, entry] of state.vault.files) {
      const parsed = parseVaultPath(path);
      const baseHash = state.vault.baseHashes.get(path);
      if (parsed.kind === "dossier") {
        const baseText = state.vault.baseFiles.get(path);
        if (baseText === entry.text) continue;
      } else {
        const currentHash = state.vault.hashes.get(path);
        if (baseHash && currentHash && baseHash === currentHash) continue;
      }
      const current = await readOptionalVaultFile(root, path);
      if (baseHash === undefined) {
        if (current !== null) throw new Error(`Konflikt: plik ${path} już istnieje.`);
        changes.push({ path, parsed, entry, isNew: true, old: null });
      } else {
        if (current === null) throw new Error(`Brak pliku ${path}.`);
        const actualHash = await Core.sha256Hex(current);
        if (actualHash !== baseHash) {
          throw new Error(`Konflikt: plik ${path} został zmieniony poza aplikacją.`);
        }
        changes.push({ path, parsed, entry, isNew: false, old: current });
      }
    }

    const deletions = [];
    for (const path of state.vault.deletedFiles) {
      if (!state.vault.baseFiles.has(path)) continue;
      const parsed = parseVaultPath(path);
      const baseHash = state.vault.baseHashes.get(path);
      if (!baseHash) throw new Error("Brak sumy kontrolnej usuwanego pliku: " + path);
      const current = await readOptionalVaultFile(root, path);
      if (current === null) throw new Error(`Brak pliku ${path} do usunięcia.`);
      const actualHash = await Core.sha256Hex(current);
      if (actualHash !== baseHash) {
        throw new Error(`Konflikt: plik ${path} został zmieniony poza aplikacją.`);
      }
      deletions.push({ path, parsed, old: current });
    }

    const updatedAt = new Date().toISOString();
    const newIndex = clone(state.vault.index);
    newIndex.revision = state.vault.index.revision + 1;
    newIndex.meta.updatedAt = updatedAt;
    for (const change of changes) {
      const bytes = change.entry.bytes || new TextEncoder().encode(change.entry.text);
      let hash = state.vault.hashes.get(change.path);
      if (!hash) {
        hash = await Core.sha256Hex(bytes);
        state.vault.hashes.set(change.path, hash);
      }
      let metadata;
      if (change.parsed.kind === "dossier") {
        metadata = newIndex.dossiers.find((dossier) => dossier.file === change.path);
      } else {
        metadata = (newIndex.media || []).find((item) => item.file === change.path);
      }
      if (!metadata) throw new Error("Brak metadanych pliku dla " + change.path);
      metadata.contentHash = hash;
      metadata.sizeBytes = bytes.length;
      metadata.updatedAt = updatedAt;
    }
    const newReport = Core.validateIndex(newIndex, fileTexts(), state.vault.hashes);
    if (!newReport.ok) throw new Error("Nowa wersja nie przechodzi walidacji: " + (newReport.errors[0] || "błąd"));

    await backupIndex(root, currentBytes);
    for (const change of changes) {
      if (!change.old) continue;
      if (change.parsed.kind === "dossier") {
        await backupDossier(root, change.parsed.id, change.old);
      } else {
        await backupMedia(root, change.parsed.id, change.parsed.fileName, change.old);
      }
    }
    for (const deletion of deletions) {
      if (deletion.parsed.kind === "dossier") {
        await backupDossier(root, deletion.parsed.id, deletion.old);
      } else {
        await backupMedia(root, deletion.parsed.id, deletion.parsed.fileName, deletion.old);
      }
    }

    const written = [];
    const removed = [];
    try {
      for (const change of changes) {
        await writeVaultFile(
          root,
          change.path,
          change.entry.bytes || new TextEncoder().encode(change.entry.text)
        );
        written.push(change);
      }
      for (const deletion of deletions) {
        await removeVaultFile(root, deletion.path);
        removed.push(deletion);
      }
      await writeFileToDirectory(root, "family-vault.json", JSON.stringify(newIndex, null, 2) + "\n");
    } catch (error) {
      for (const deletion of removed.reverse()) {
        try {
          await writeVaultFile(root, deletion.path, deletion.old);
        } catch (rollbackError) {
          console.error("Nie udało się przywrócić usuniętego pliku", rollbackError);
        }
      }
      for (const change of written.reverse()) {
        try {
          if (change.isNew) await removeVaultFile(root, change.path);
          else if (change.old) await writeVaultFile(root, change.path, change.old);
        } catch (rollbackError) {
          console.error("Nie udało się cofnąć zapisu pliku", rollbackError);
        }
      }
      throw error;
    }

    state.vault.index = newIndex;
    state.vault.maps = buildMaps(newIndex);
    state.vault.report = newReport;
    state.vault.baseIndex = clone(newIndex);
    state.vault.baseFiles = new Map([...state.vault.files].map(([path, entry]) => [path, entry.text]));
    state.vault.baseHashes = new Map(state.vault.hashes);
    state.vault.deletedFiles.clear();
    state.dirty = false;
    resetHistory();
    try {
      state.vault.backups = await readBackupEntries(root);
    } catch (error) {
      console.warn("Nie udało się odświeżyć listy kopii", error);
    }
    render();
    toast("Zapisano vault.");
  }

  async function exportZip() {
    const report = Core.validateIndex(state.vault.index, fileTexts(), state.vault.hashes);
    if (!report.ok) throw new Error("Baza nie przechodzi walidacji: " + (report.errors[0] || "błąd"));
    for (const path of state.vault.deletedFiles) {
      if (!state.vault.baseFiles.has(path)) continue;
      const isDossier = /^dossiers\/[^/]+\.md$/.test(path);
      const isMedia = /^media\/[^/]+\/[^/]+$/.test(path);
      if (!isDossier && !isMedia) {
        throw new Error("Nieobsługiwana ścieżka usuwania: " + path);
      }
    }

    const updatedAt = new Date().toISOString();
    const newIndex = clone(state.vault.index);
    newIndex.revision = state.vault.index.revision + 1;
    newIndex.meta.updatedAt = updatedAt;
    for (const dossier of newIndex.dossiers) {
      const entry = state.vault.files.get(dossier.file);
      if (!entry) throw new Error("Brak treści dokumentu: " + dossier.file);
      const bytes = entry.bytes || new TextEncoder().encode(entry.text);
      dossier.sizeBytes = bytes.length;
      const hash = state.vault.hashes.get(dossier.file);
      if (hash) dossier.contentHash = hash;
    }
    const newReport = Core.validateIndex(newIndex, fileTexts(), state.vault.hashes);
    if (!newReport.ok) throw new Error("Nowa wersja nie przechodzi walidacji: " + (newReport.errors[0] || "błąd"));
    const encoder = new TextEncoder();
    const entries = new Map();
    entries.set("family-vault.json", encoder.encode(JSON.stringify(newIndex, null, 2) + "\n"));
    for (const [path, entry] of state.vault.files) {
      entries.set(path, entry.bytes || encoder.encode(entry.text));
    }
    const archive = Core.writeZip(entries);
    const filename = state.vault.name && state.vault.name.endsWith(".zip")
      ? state.vault.name
      : "family-vault.zip";
    downloadBytes(archive, filename);
    state.vault.index = newIndex;
    state.vault.maps = buildMaps(newIndex);
    state.vault.report = newReport;
    state.vault.baseIndex = clone(newIndex);
    state.vault.baseFiles = new Map([...state.vault.files].map(([path, entry]) => [path, entry.text]));
    state.vault.baseHashes = new Map(state.vault.hashes);
    state.vault.deletedFiles.clear();
    state.dirty = false;
    resetHistory();
    render();
    toast("Pobrano nowy ZIP. Zastąp nim plik źródłowy.");
  }

  async function saveVault() {
    if (!state.vault) return;
    if (saving) return;
    if (!state.dirty) {
      toast("Brak zmian do zapisania.");
      return;
    }
    saving = true;
    $("btnSave").disabled = true;
    try {
      if (state.vault.handle) await saveToDirectory();
      else await exportZip();
    } catch (error) {
      toast("Nie udało się zapisać: " + error.message);
    } finally {
      saving = false;
      if (state.vault) render();
    }
  }

  function renderSidebar() {
    const index = state.vault.index;
    const people = Core.searchPeople(index, state.personSearch);
    const visible = people.slice(0, state.peopleLimit);
    const more = people.length > visible.length
      ? `<button type="button" class="small more-button" data-action="show-more-people">Pokaż więcej osób (${people.length - visible.length})</button>`
      : "";
    $("peopleList").innerHTML = people.length
      ? visible.map((person) => `
        <button type="button" class="person-item${person.id === state.selectedPersonId ? " active" : ""}" data-person-id="${esc(person.id)}">
          <span class="person-name"><span class="conf conf-${esc(person.confidence)}"></span>${esc(person.displayName || "NN")}</span>
          <span class="person-dates">${esc(Core.lifeDates(person))}</span>
        </button>`).join("") + more
      : `<div class="empty"><strong>Brak osób</strong>Zmień frazę wyszukiwania.</div>`;
    $("stats").textContent =
      `${index.people.length} ${plural(index.people.length, "osoba", "osoby", "osób")} · ` +
      `${index.relationships.length} ${plural(index.relationships.length, "relacja", "relacje", "relacji")} · ` +
      `${index.events.length} ${plural(index.events.length, "wydarzenie", "wydarzenia", "wydarzeń")} · ` +
      `${index.sources.length} ${plural(index.sources.length, "źródło", "źródła", "źródeł")} · ` +
      `${index.dossiers.length} ${plural(index.dossiers.length, "dokument", "dokumenty", "dokumentów")} · ` +
      `${(index.media || []).length} ${plural((index.media || []).length, "medium", "media", "mediów")}`;
  }

  function renderToolbar() {
    const index = state.vault.index;
    const maps = state.vault.maps;
    document.querySelectorAll(".tab").forEach((tab) => {
      const active = tab.dataset.tab === state.tab;
      tab.classList.toggle("active", active);
      tab.setAttribute("aria-selected", String(active));
      tab.tabIndex = active ? 0 : -1;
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
        `Walidacja: ${report.errors.length} ${plural(report.errors.length, "błąd", "błędy", "błędów")} i ` +
        `${report.warnings.length} ${plural(report.warnings.length, "ostrzeżenie", "ostrzeżenia", "ostrzeżeń")}. ` +
        "Szczegóły w zakładce Walidacja.";
    } else if (report.warnings.length) {
      banner.className = "banner warning";
      banner.textContent =
        `Walidacja: ${report.warnings.length} ${plural(report.warnings.length, "ostrzeżenie", "ostrzeżenia", "ostrzeżeń")}. ` +
        "Szczegóły w zakładce Walidacja.";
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
    } else if (state.tab === "research") {
      $("mainView").innerHTML = renderResearchView();
    } else if (state.tab === "history") {
      $("mainView").innerHTML = renderHistoryView();
    } else if (state.tab === "data") {
      $("mainView").innerHTML = renderDataView();
    } else if (state.tab === "search") {
      $("mainView").innerHTML = renderSearchView();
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
    const newDossierButton = `<span class="toolbar-actions">
      <button type="button" class="small" data-action="import-markdown">Importuj .md</button>
      <button type="button" class="small primary" data-action="new-dossier">+ Nowy dokument</button>
    </span>`;
    if (!state.selectedDossierId) {
      if (!dossiers.length) {
        return `<div class="panel"><div class="panel-head"><h2>Dokumenty</h2>${newDossierButton}</div><div class="empty"><strong>Brak dokumentów</strong>Vault nie zawiera jeszcze dokumentów Markdown.</div></div>`;
      }
      const visible = dossiers.slice(0, state.documentLimit);
      const items = visible.map((dossier) => `
        <button type="button" class="doc-item" data-dossier-id="${esc(dossier.id)}">
          <span class="doc-title">${esc(dossier.title)}</span>
          <span class="doc-meta">${esc(KIND_PL[dossier.kind] || dossier.kind)} · ${esc(subjectNames(dossier))} · ${esc(PRIVACY_PL[dossier.privacy] || dossier.privacy)}</span>
          ${(dossier.tags || []).length ? `<span class="tags">${dossier.tags.map((tag) => `<span class="tag">${esc(tag)}</span>`).join("")}</span>` : ""}
        </button>`).join("");
      const more = dossiers.length > visible.length
        ? `<button type="button" class="small more-button" data-action="show-more-documents">Pokaż więcej dokumentów (${dossiers.length - visible.length})</button>`
        : "";
      return `<div class="panel"><div class="panel-head"><h2>Dokumenty</h2><span class="muted">${dossiers.length} ${plural(dossiers.length, "dokument", "dokumenty", "dokumentów")}</span>${newDossierButton}</div><div class="doc-list">${items}${more}</div></div>`;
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
          <div class="inline-actions">
            <button type="button" class="small" data-action="edit-dossier" data-dossier-id="${esc(dossier.id)}">Edytuj dokument</button>
            <button type="button" class="small danger" data-action="delete-dossier" data-dossier-id="${esc(dossier.id)}">Usuń dokument</button>
          </div>
        </header>
        <div class="markdown">${content}</div>
      </article>`;
  }

  function renderLinkReviewPanel(sources) {
    if (!sources.length) return "";
    const review = Core.linkReview(state.vault.index);
    const byId = state.vault.maps.sources;
    const counts = review.counts;
    const chips = [
      `<span class="chip">linki: ${counts.withUrl}</span>`,
      `<span class="chip">bez kopii: ${counts.withoutSnapshot}</span>`,
      counts.deadOrChanged ? `<span class="chip chip-warn">martwe/zmienione: ${counts.deadOrChanged}</span>` : "",
      counts.textChanged ? `<span class="chip chip-warn">zmieniona treść kopii: ${counts.textChanged}</span>` : "",
      counts.unchecked ? `<span class="chip chip-warn">bez sprawdzenia: ${counts.unchecked}</span>` : "",
      counts.stale ? `<span class="chip chip-warn">przeterminowane: ${counts.stale}</span>` : "",
      counts.snapshotStale ? `<span class="chip chip-warn">nieświeże kopie: ${counts.snapshotStale}</span>` : "",
      counts.singleSnapshot ? `<span class="chip chip-warn">tylko 1 kopia: ${counts.singleSnapshot}</span>` : "",
    ].filter(Boolean).join("");
    const group = (title, items, meta) => {
      if (!items.length) return "";
      const rows = items.map((row) => {
        const source = byId.get(row.sourceId);
        const titleText = source ? source.title || "(bez tytułu)" : row.title || row.sourceId;
        const rowMeta = meta(row);
        return `<div class="link-review-item-row">
          <button type="button" class="link-review-item" data-source-id="${esc(row.sourceId)}">
            <strong>${esc(titleText)}</strong>
            <span class="muted">${esc(rowMeta)}</span>
          </button>
          <button type="button" class="small link-review-mark" data-action="mark-link-checked" data-source-id="${esc(row.sourceId)}" title="Ustawia dzisiejszą datę sprawdzenia; nieznany status zmienia na aktywny">Sprawdzone</button>
        </div>`;
      }).join("");
      return `<details class="link-review-group" open>
        <summary>${esc(title)} <span class="muted">${items.length}</span></summary>
        <div class="link-review-list">${rows}</div>
      </details>`;
    };
    const critical = review.sources.filter(
      (row) => row.deadOrChanged || row.textChanged || row.unchecked || row.stale
    );
    const staleSnapshots = review.sources.filter((row) => row.snapshotStale);
    const singleSnapshots = review.sources.filter((row) => row.singleSnapshot);
    const missing = review.sources.filter((row) => row.missingSnapshot);
    const filter = state.linkReviewFilter || "all";
    const criticalGroup = group("Martwe, zmienione lub do sprawdzenia", critical, (row) => {
      const parts = [
        LINK_STATUS_PL[row.linkStatus] || row.linkStatus,
        row.linkCheckedAt || "brak daty sprawdzenia",
        row.stale ? "termin przeglądu minął" : "",
        row.textChanged ? "treść kopii zmieniła się od poprzedniej" : "",
        row.snapshotCount ? `${row.snapshotCount} ${plural(row.snapshotCount, "kopia", "kopie", "kopii")}` : "brak kopii",
      ];
      return parts.filter(Boolean).join(" · ");
    });
    const staleGroup = group("Nieświeże kopie", staleSnapshots, (row) => {
      const parts = [
        `najnowsza kopia: ${row.latestSnapshotAt || "brak daty"}`,
        `przegląd co ${row.reviewIntervalDays} ${plural(row.reviewIntervalDays, "dzień", "dni", "dni")}`,
      ];
      return parts.join(" · ");
    });
    const singleGroup = group("Tylko jedna kopia", singleSnapshots, (row) => {
      const parts = [
        `kopia z ${row.latestSnapshotAt || "brak daty"}`,
        row.snapshotStale ? "do odświeżenia" : "",
      ];
      return parts.filter(Boolean).join(" · ");
    });
    const missingGroup = group("Bez kopii źródła", missing, (row) => {
      const parts = [
        LINK_STATUS_PL[row.linkStatus] || row.linkStatus,
        row.linkCheckedAt ? `sprawdzono ${row.linkCheckedAt}` : "brak daty sprawdzenia",
      ];
      return parts.join(" · ");
    });
    const allGroups = [criticalGroup, staleGroup, singleGroup, missingGroup];
    const groups = {
      all: allGroups.join(""),
      critical: criticalGroup,
      stale: staleGroup,
      single: singleGroup,
      missing: missingGroup,
    }[filter] || allGroups.join("");
    const filterOptions = selectOptions(
      ["all", "critical", "stale", "single", "missing"],
      { all: "wszystkie", critical: "wymagające uwagi", stale: "nieświeże kopie", single: "tylko jedna kopia", missing: "bez kopii" },
      filter
    );
    return `<div class="panel link-review-panel">
      <div class="panel-head"><h2>Przegląd linków</h2><span class="muted">${esc(review.today)} · ${review.maxAgeDays} dni</span>
        <label class="link-review-filter">Pokaż <select id="linkReviewFilter">${filterOptions}</select></label>
      </div>
      <div class="link-review-summary">${chips}</div>
      ${groups || (filter !== "all" ? '<div class="empty">Brak źródeł w wybranym filtrze.</div>' : (review.counts.withUrl ? '<div class="empty">Wszystkie linki są sprawdzone i mają kopie source_snapshot.</div>' : '<div class="empty">Brak źródeł z adresem URL.</div>'))}
      <p class="field-note">Widok wyliczany z pól linkStatus/linkCheckedAt, interwału przeglądu i kopii źródła. Nie sprawdza linków w sieci. Przycisk „Sprawdzone” ustawia dzisiejszą datę i zmienia nieznany status na aktywny.</p>
    </div>`;
  }

  function renderSourcesView() {
    const sources = [...state.vault.maps.sources.values()].sort((a, b) =>
      String(a.title || "").localeCompare(String(b.title || ""), "pl")
    );
    const newSourceButton = '<button type="button" class="small primary" data-action="new-source">+ Nowe źródło</button>';
    if (!sources.length) {
      return `<div class="panel"><div class="panel-head"><h2>Źródła</h2>${newSourceButton}</div><div class="empty"><strong>Brak źródeł</strong>Vault nie zawiera jeszcze źródeł.</div></div>`;
    }
    const items = sources.map((source) => `
      <button type="button" class="source-item${source.id === state.selectedSourceId ? " active" : ""}" data-source-id="${esc(source.id)}">
        <span class="source-title">${esc(source.title || "(bez tytułu)")}</span>
        <span class="source-meta">${esc([source.author, source.date].filter(Boolean).join(" · ") || "brak autora i daty")}</span>
      </button>`).join("");
    return renderLinkReviewPanel(sources) + `<div class="panel"><div class="panel-head"><h2>Źródła</h2><span class="muted">${sources.length} ${plural(sources.length, "źródło", "źródła", "źródeł")}</span>${newSourceButton}</div><div class="source-list">${items}</div></div>`;
  }

  function renderSearchResults(query) {
    const result = Core.searchAll(state.vault.index, fileTexts(), query, state.vault.searchIndex);
    const maps = state.vault.maps;
    const sections = [];
    let truncated = false;
    const cap = (items) => {
      if (items.length > state.searchLimit) {
        truncated = true;
        return items.slice(0, state.searchLimit);
      }
      return items;
    };
    if (result.people.length) {
      sections.push(`<section class="search-group">
        <h3>Osoby <span class="muted">${result.people.length}</span></h3>
        <div class="search-list">${cap(result.people).map((person) => `
          <button type="button" class="search-item" data-person-id="${esc(person.id)}">
            <span class="search-item-title">${esc(person.displayName || "NN")}</span>
            <span class="search-item-meta">${esc(Core.lifeDates(person))}</span>
          </button>`).join("")}</div>
      </section>`);
    }
    if (result.events.length) {
      sections.push(`<section class="search-group">
        <h3>Wydarzenia <span class="muted">${result.events.length}</span></h3>
        <div class="search-list">${cap(result.events).map((event) => {
          const person = maps.people.get(event.personId);
          return `<button type="button" class="search-item" data-person-id="${esc(event.personId)}">
            <span class="search-item-title">${esc(event.title || EVENT_PL[event.type] || event.type)}</span>
            <span class="search-item-meta">${esc([Core.formatEventDate(event.date), person ? (person.displayName || "NN") : ""].filter(Boolean).join(" · "))}</span>
          </button>`;
        }).join("")}</div>
      </section>`);
    }
    if (result.sources.length) {
      sections.push(`<section class="search-group">
        <h3>Źródła <span class="muted">${result.sources.length}</span></h3>
        <div class="search-list">${cap(result.sources).map((source) => `
          <button type="button" class="search-item" data-source-id="${esc(source.id)}">
            <span class="search-item-title">${esc(source.title || "(bez tytułu)")}</span>
            <span class="search-item-meta">${esc([source.author, source.date].filter(Boolean).join(" · ") || "brak autora i daty")}</span>
          </button>`).join("")}</div>
      </section>`);
    }
    if (result.dossiers.length) {
      sections.push(`<section class="search-group">
        <h3>Dokumenty <span class="muted">${result.dossiers.length}</span></h3>
        <div class="search-list">${cap(result.dossiers).map((dossier) => `
          <button type="button" class="search-item search-doc" data-dossier-id="${esc(dossier.id)}">
            <span class="search-item-title">${esc(dossier.title || "(bez tytułu)")}</span>
            <span class="search-item-meta">${esc(KIND_PL[dossier.kind] || dossier.kind)}${dossier.snippet ? " · " + esc(dossier.snippet) : ""}</span>
          </button>`).join("")}</div>
      </section>`);
    }
    if (result.snapshots && result.snapshots.length) {
      sections.push(`<section class="search-group">
        <h3>Kopie źródeł <span class="muted">${result.snapshots.length}</span></h3>
        <div class="search-list">${cap(result.snapshots).map((snapshot) => `
          <button type="button" class="search-item" data-source-id="${esc(snapshot.sourceId)}">
            <span class="search-item-title">${esc(snapshot.title || snapshot.sourceTitle || "Kopia źródła")}</span>
            <span class="search-item-meta">${esc([snapshot.sourceTitle, snapshot.capturedAt, snapshot.snippet].filter(Boolean).join(" · "))}</span>
          </button>`).join("")}</div>
      </section>`);
    }
    if (result.research.length) {
      sections.push(`<section class="search-group">
        <h3>Badania <span class="muted">${result.research.length}</span></h3>
        <div class="search-list">${cap(result.research).map((item) => `
          <button type="button" class="search-item" data-action="edit-research" data-research-id="${esc(item.id)}">
            <span class="search-item-title">${esc(item.question || item.id)}</span>
            <span class="search-item-meta">${esc(RESEARCH_STATUS_PL[item.status] || item.status)}${item.hypothesis ? " · " + esc(item.hypothesis) : ""}</span>
          </button>`).join("")}</div>
      </section>`);
    }
    const total = result.people.length + result.events.length + result.sources.length + result.dossiers.length + result.research.length + (result.snapshots ? result.snapshots.length : 0);
    if (!total) {
      return `<div class="empty"><strong>Brak wyników</strong>Nie znaleziono dopasowań w osobach, wydarzeniach, źródłach, kopiach ani treści dokumentów.</div>`;
    }
    if (truncated) {
      sections.push(`<div class="inline-actions"><button type="button" class="small" data-action="show-more-search">Pokaż więcej wyników (${state.searchLimit + 100} na grupę)</button></div>`);
    }
    return `<div class="search-summary muted">Znaleziono ${total} ${plural(total, "wynik", "wyniki", "wyników")}.</div>${sections.join("")}`;
  }

  function renderSearchView() {
    return `<div class="panel search-panel">
      <div class="panel-head"><h2>Szukaj</h2><span class="muted">osoby · wydarzenia · źródła · dokumenty</span></div>
      <div class="search-box"><input id="fullSearch" type="search" placeholder="Szukaj w całym vaultcie, w tym w treści dokumentów i kopii źródeł..." value="${esc(state.searchQuery)}" aria-label="Szukaj w vaultcie"></div>
      <div id="searchResults" class="search-results" aria-live="polite">${renderSearchResults(state.searchQuery)}</div>
    </div>`;
  }

  function entityNameFromIndex(kind, id, index) {
    if (!index) return id;
    const people = index.people || [];
    const personName = (personId) => {
      const person = people.find((item) => item.id === personId);
      return person ? (person.displayName || "NN") : personId;
    };
    if (kind === "relationship") {
      const relationship = (index.relationships || []).find((item) => item.id === id);
      if (!relationship) return id;
      if (relationship.type === "spouse") {
        return `${personName(relationship.personA)} – ${personName(relationship.personB)}`;
      }
      return `${personName(relationship.parent)} → ${personName(relationship.child)}`;
    }
    const collections = {
      person: people,
      event: index.events,
      source: index.sources,
      dossier: index.dossiers,
      media: index.media,
      research: index.research,
      search: index.searches,
    };
    const item = (collections[kind] || []).find((entry) => entry.id === id);
    if (!item) return id;
    if (kind === "person") return item.displayName || "NN";
    if (kind === "research") return item.question || "(bez pytania)";
    if (kind === "search") return `${item.provider || "?"} — ${(item.query && item.query.raw) || "(bez zapytania)"}`;
    if (kind === "event") return item.title || "(bez tytułu)";
    if (kind === "media") return item.title || item.file || "(bez nazwy)";
    return item.title || "(bez tytułu)";
  }

  function entityName(kind, id) {
    return state.vault ? entityNameFromIndex(kind, id, state.vault.index) : id;
  }

  function validationEntityLink(kind, id) {
    const name = esc(entityName(kind, id) || id);
    if (!state.vault) return `<span>${name}</span>`;
    const maps = state.vault.maps;
    if (kind === "person" && maps.people.has(id)) {
      return `<button type="button" class="link-button" data-person-id="${esc(id)}">${name}</button>`;
    }
    if (kind === "source" && maps.sources.has(id)) {
      return `<button type="button" class="link-button" data-source-id="${esc(id)}">${name}</button>`;
    }
    if (kind === "dossier" && maps.dossiers.has(id)) {
      return `<button type="button" class="link-button" data-dossier-id="${esc(id)}">${name}</button>`;
    }
    if (kind === "event") {
      const event = (state.vault.index.events || []).find((item) => item.id === id);
      if (event && maps.people.has(event.personId)) {
        return `<button type="button" class="link-button" data-person-id="${esc(event.personId)}">${name}</button>`;
      }
    }
    if (kind === "relationship") {
      const relationship = (state.vault.index.relationships || []).find((item) => item.id === id);
      const personId = relationship ? (relationship.parent || relationship.personA) : "";
      if (personId && maps.people.has(personId)) {
        return `<button type="button" class="link-button" data-person-id="${esc(personId)}">${name}</button>`;
      }
    }
    if (kind === "media") {
      const media = (state.vault.index.media || []).find((item) => item.id === id);
      if (media && media.dossierId && maps.dossiers.has(media.dossierId)) {
        return `<button type="button" class="link-button" data-dossier-id="${esc(media.dossierId)}">${name}</button>`;
      }
    }
    if (kind === "research" || kind === "search") {
      return `<button type="button" class="link-button" data-open-tab="research">${name}</button>`;
    }
    return `<span>${name}</span>`;
  }

  function translateFieldPath(path) {
    const clean = String(path || "").replace(/^:/, "").replace(/^\./, "");
    if (!clean) return "";
    return clean.split(".").map((token) => {
      const match = /^([A-Za-z0-9_]+)(\[\d+\])?$/.exec(token);
      if (!match) return token;
      const label = VALIDATION_FIELD_PL[match[1]] || match[1];
      return label + (match[2] || "");
    }).join(" › ");
  }

  function translateValidationPhrase(phrase) {
    const text = String(phrase || "").trim();
    const exact = {
      "expected a string": "musi być tekstem",
      "expected a string or null": "musi być tekstem lub puste",
      "expected an object": "musi być obiektem",
      "expected an object or null": "musi być obiektem lub puste",
      "expected a list": "musi być listą",
      "expected a list of strings": "musi być listą tekstów",
      "expected strings": "musi być tekstem",
      "must not be empty": "nie może być puste",
      "expected an integer or null": "musi być liczbą całkowitą lub puste",
      "expected a non-negative integer": "musi być liczbą całkowitą nieujemną",
      "invalid calendar date": "nieprawidłowa data kalendarzowa",
      "month/day require a year": "miesiąc i dzień wymagają podania roku",
      "day requires a month": "dzień wymaga podania miesiąca",
      "empty date object": "pusta data",
      "expected sha256:<64 hex characters>": "musi być sumą SHA-256 w formacie sha256:<64 znaki hex>",
      "expected media/<id>/<filename>": "musi mieć postać media/<id>/<nazwa pliku>",
      "inline content is not allowed in variant B": "treść osadzona w indeksie nie jest dozwolona",
      "duplicate parent-child relationship": "zduplikowana relacja rodzic–dziecko",
      "duplicate spouse relationship": "zduplikowana relacja małżeńska",
      "a person cannot be their own parent": "osoba nie może być swoim rodzicem",
      "a person cannot be their own spouse": "osoba nie może być swoim małżonkiem",
      "contentHash does not match media file": "suma kontrolna nie odpowiada plikowi mediów",
      "contentHash does not match file content": "suma kontrolna nie odpowiada treści pliku",
      "sizeBytes does not match file size": "rozmiar nie odpowiada rozmiarowi pliku",
      "death date must not precede birth date": "data śmierci nie może poprzedzać daty urodzenia",
      "expected YYYY-MM-DD": "musi mieć format RRRR-MM-DD",
      "a search cannot retry itself": "kwerenda nie może wskazywać sama siebie jako poprzedniej",
      "does not match canonical query": "nie zgadza się z kanoniczną postacią zapytania",
      "dateFrom must not exceed dateTo": "rok początkowy nie może być późniejszy niż końcowy",
      "expected ISO date or timestamp": "musi być datą lub znacznikiem czasu ISO",
      "a source snapshot requires a source": "kopia źródła wymaga powiązanego źródła",
      "a source snapshot requires capture date": "kopia źródła wymaga daty wykonania",
      "a source snapshot requires capture method": "kopia źródła wymaga metody kopiowania",
    };
    if (Object.prototype.hasOwnProperty.call(exact, text)) return exact[text];
    let match;
    if ((match = /^expected one of (.+)$/.exec(text))) return `musi być jedną z wartości: ${match[1]}`;
    if ((match = /^expected (\d+)\.\.(\d+)$/.exec(text))) return `musi mieścić się w zakresie ${match[1]}–${match[2]}`;
    if ((match = /^expected (.+) or (.+)$/.exec(text))) return `musi być ${match[1]} albo ${match[2]}`;
    if ((match = /^expected "(.+)"$/.exec(text))) return `oczekiwano „${match[1]}”`;
    if ((match = /^expected (dossiers\/\S+)$/.exec(text))) return `oczekiwano pliku ${match[1]}`;
    if ((match = /^invalid ([a-z-]+) id (.+)$/.exec(text))) return `nieprawidłowy identyfikator (${match[1]}): ${match[2]}`;
    if ((match = /^duplicate id (.+)$/.exec(text))) return `zduplikowany identyfikator ${match[1]}`;
    if ((match = /^unknown (parent|child|person|source|subject|dossier|personA|personB|research|search) (.+)$/.exec(text))) {
      const names = {
        parent: "nieznany rodzic",
        child: "nieznane dziecko",
        person: "nieznana osoba",
        source: "nieznane źródło",
        subject: "nieznana osoba",
        dossier: "nieznany dokument",
        personA: "nieznana osoba",
        personB: "nieznana osoba",
        research: "nieznane badanie",
        search: "nieznana kwerenda",
      };
      return `${names[match[1]] || "nieznana wartość"} ${match[2]}`;
    }
    if ((match = /^missing dossier file (.+)$/.exec(text))) return `brak pliku dokumentu ${match[1]}`;
    if ((match = /^missing media file (.+)$/.exec(text))) return `brak pliku mediów ${match[1]}`;
    if ((match = /^orphan dossier file: (.+)$/.exec(text))) return `osierocony plik dokumentu: ${match[1]}`;
    if ((match = /^orphan media file: (.+)$/.exec(text))) return `osierocony plik mediów: ${match[1]}`;
    if ((match = /^parent-child cycle involving (.+)$/.exec(text))) return `cykl relacji rodzic–dziecko obejmuje ${match[1]}`;
    return text;
  }

  function replaceValidationIds(value) {
    return String(value || "").replace(/"([psredmqw]_[A-Za-z0-9_-]+)"/g, (match, id) => {
      const kind = VALIDATION_ID_KINDS[id[0]];
      return kind ? `„${entityName(kind, id)}”` : match;
    });
  }

  function humanizeValidationDetail(rawDetail) {
    const value = String(rawDetail || "");
    const whole = translateValidationPhrase(value);
    if (whole !== value) return replaceValidationIds(whole);
    const colon = value.indexOf(": ");
    const rawPath = colon >= 0 ? value.slice(0, colon) : "";
    const message = colon >= 0 ? value.slice(colon + 2) : value;
    const path = translateFieldPath(rawPath);
    const translated = replaceValidationIds(translateValidationPhrase(message));
    return path ? `${path}: ${translated}` : translated;
  }

  function parseValidationEntity(raw) {
    const match = /^(person|relationship|event|source|dossier|media|research|search) ([A-Za-z0-9_-]+)(.*)$/s.exec(raw);
    if (match) return { kind: match[1], id: match[2], rest: match[3] };
    const idOnly = /^([psredmqw]_[A-Za-z0-9_-]+): (.*)$/s.exec(raw);
    if (idOnly) {
      const kind = VALIDATION_ID_KINDS[idOnly[1][0]];
      if (kind) return { kind, id: idOnly[1], rest: `: ${idOnly[2]}` };
    }
    return null;
  }

  function formatValidationEntry(raw) {
    const entity = parseValidationEntity(raw);
    if (!entity) return `<li>${esc(humanizeValidationDetail(raw))}</li>`;
    const label = VALIDATION_KIND_PL[entity.kind] || entity.kind;
    const name = validationEntityLink(entity.kind, entity.id);
    const detail = humanizeValidationDetail(entity.rest);
    return `<li><strong>${esc(label)}</strong> ${name}${detail ? ` — ${esc(detail)}` : ""}</li>`;
  }

  function humanizeValidationMessage(raw, displayNames = null) {
    const entity = parseValidationEntity(raw);
    if (!entity) return humanizeValidationDetail(raw);
    const label = VALIDATION_KIND_PL[entity.kind] || entity.kind;
    const key = `${entity.kind}:${entity.id}`;
    const name = displayNames && Object.prototype.hasOwnProperty.call(displayNames, key)
      ? displayNames[key]
      : entityName(entity.kind, entity.id);
    const detail = humanizeValidationDetail(entity.rest);
    return `${label} ${name}${detail ? ` — ${detail}` : ""}`;
  }

  function humanizeImportError(message, displayNames = null) {
    const text = String(message || "");
    if (/^(person|relationship|event|source|dossier|media|research|search) [A-Za-z0-9_-]+/.test(text)) {
      return humanizeValidationMessage(text, displayNames);
    }
    const yearMatch = /^(birth|death|burial)Year must be an integer$/.exec(text);
    if (yearMatch) {
      const labels = { birth: "urodzenia", death: "śmierci", burial: "pochówku" };
      return `rok daty ${labels[yearMatch[1]]} musi być liczbą całkowitą`;
    }
    if (text === "relationship type must be parent-child or spouse") {
      return "typ relacji musi być „rodzic–dziecko” albo „małżeństwo”";
    }
    if (text === "CSV content must not be empty") return "plik CSV jest pusty";
    if (text === "CSV must have a header row") return "plik CSV musi mieć wiersz nagłówka";
    if (text === "CSV has an unterminated quoted field") return "plik CSV ma niedomknięte pole w cudzysłowie";
    if (text === "GEDCOM content must not be empty") return "plik GEDCOM jest pusty";
    const lineMatch = /^invalid GEDCOM line: (.+)$/s.exec(text);
    if (lineMatch) return `nieprawidłowa linia GEDCOM: ${lineMatch[1]}`;
    if (/^unsupported CSV kind: /.test(text)) return "nieobsługiwany typ CSV";
    return text;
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
        report.errors.map(formatValidationEntry).join("") +
        "</ul>"
      );
    }
    if (report.warnings.length) {
      sections.push(
        `<h3>Ostrzeżenia (${report.warnings.length})</h3><ul class="warning-list">` +
        report.warnings.map(formatValidationEntry).join("") +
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
    else if (state.tab === "research") message = "Pytania badawcze i dziennik kwerend są widoczne w głównym panelu.";
    else if (state.tab === "history") message = "Kopie zapasowe i ich przywracanie są w głównym panelu.";
    else if (state.tab === "data") message = "Import struktur CSV/GEDCOM jest w głównym panelu.";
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
        relationship,
        person: maps.people.get(relationship.parent),
        label: PARENT_PL[relationship.qualifier] || relationship.qualifier,
      }))
      .filter((row) => row.person);
    const children = index.relationships
      .filter((relationship) => relationship.type === "parent-child" && relationship.parent === personId)
      .map((relationship) => ({
        relationship,
        person: maps.people.get(relationship.child),
        label: PARENT_PL[relationship.qualifier] || relationship.qualifier,
      }))
      .filter((row) => row.person);
    const spouses = index.relationships
      .filter((relationship) => relationship.type === "spouse" && (relationship.personA === personId || relationship.personB === personId))
      .map((relationship) => {
        const otherId = relationship.personA === personId ? relationship.personB : relationship.personA;
        return {
          relationship,
          person: maps.people.get(otherId),
          label: SPOUSE_PL[relationship.status] || relationship.status,
        };
      })
      .filter((row) => row.person);
    const relationRows = (rows) =>
      rows.length
        ? rows.map((row) => `<div class="relation-row"><button type="button" class="link-button" data-person-id="${esc(row.person.id)}">${esc(row.person.displayName || "NN")}</button><span class="muted">${esc(row.label)}</span><span class="relation-actions"><button type="button" data-action="edit-relation" data-relation-id="${esc(row.relationship.id)}">Edytuj</button><button type="button" data-action="delete-relation" data-relation-id="${esc(row.relationship.id)}">Usuń</button></span></div>`).join("")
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
            <div class="event-topline">
              <div class="event-date">${esc(Core.formatEventDate(event.date))}</div>
              <span class="event-actions">
                <button type="button" data-action="edit-event" data-event-id="${esc(event.id)}">Edytuj</button>
                <button type="button" data-action="delete-event" data-event-id="${esc(event.id)}">Usuń</button>
              </span>
            </div>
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
      <div class="inline-actions">
        <button type="button" class="small primary" data-action="edit-person">Edytuj osobę</button>
        <button type="button" class="small danger" data-action="delete-person">Usuń osobę</button>
        <button type="button" class="small" data-action="new-relation">Dodaj relację</button>
        <button type="button" class="small" data-action="new-event">Dodaj wydarzenie</button>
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
      <div class="inline-actions">
        <button type="button" class="small primary" data-action="edit-dossier" data-dossier-id="${esc(dossier.id)}">Edytuj dokument</button>
        <button type="button" class="small danger" data-action="delete-dossier" data-dossier-id="${esc(dossier.id)}">Usuń dokument</button>
      </div>
      ${tags}
      <section class="inspector-section"><h3>Osoby</h3>${subjects}</section>
      <section class="inspector-section"><h3>Źródła</h3>${sources}</section>
      ${renderMediaSection(dossier.id)}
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
    const linkStatus = LINK_STATUS_PL[source.linkStatus] || source.linkStatus || "nieznany";
    return `
      <div class="eyebrow">Źródło</div>
      <h2 class="inspector-title">${esc(source.title || "(bez tytułu)")}</h2>
      <div class="inline-actions">
        ${source.url || source.canonicalUrl ? `<button type="button" class="small" data-action="mark-link-checked" data-source-id="${esc(source.id)}">Oznacz jako sprawdzone</button>` : ""}
        <button type="button" class="small primary" data-action="edit-source" data-source-id="${esc(source.id)}">Edytuj źródło</button>
        <button type="button" class="small danger" data-action="delete-source" data-source-id="${esc(source.id)}">Usuń źródło</button>
      </div>
      <dl class="facts">
        <dt>Autor</dt><dd>${source.author ? esc(source.author) : "—"}</dd>
        <dt>Publikacja</dt><dd>${source.publication ? esc(source.publication) : "—"}</dd>
        <dt>Data</dt><dd>${source.date ? esc(source.date) : "—"}</dd>
        <dt>Dostęp</dt><dd>${source.accessed ? esc(source.accessed) : "—"}</dd>
        <dt>URL</dt><dd>${urlHtml}</dd>
        <dt>Status linku</dt><dd>${esc(linkStatus)}${source.linkCheckedAt ? ` · sprawdzono ${esc(source.linkCheckedAt)}` : ""}</dd>
        <dt>Przegląd</dt><dd>${source.reviewIntervalDays > 0 ? `co ${esc(source.reviewIntervalDays)} ${plural(source.reviewIntervalDays, "dzień", "dni", "dni")}` : "domyślnie co 365 dni"}</dd>
        <dt>Cytowanie</dt><dd>${source.citation ? esc(source.citation) : "—"}</dd>
      </dl>
      ${source.notes ? `<section class="inspector-section"><h3>Notatki</h3><p class="note">${esc(source.notes)}</p></section>` : ""}
      ${renderSourceSnapshotsSection(sourceId)}
      <section class="inspector-section"><h3>Osoby</h3>${people}</section>
      <section class="inspector-section"><h3>Dokumenty</h3>${dossiers}</section>
      <section class="inspector-section"><h3>Wydarzenia</h3><div class="relation-list">${events}</div></section>`;
  }
})();

// Portflow coach dashboard: small enhancements; every page also works without JavaScript.

// Spec 063: live updates over Server-Sent Events (/events). The server sends the whole state of a
// kind ("portflow", "update", "release", "pull", "export", "advice:<id>") when it changes, and
// all of them when the connection opens. One tab (the leader) keeps the connection open and passes
// every message on to the other tabs over a BroadcastChannel; a browser allows only six open
// connections to the dashboard, so one per tab would block the pages from about six tabs on.
// The leader sends a heartbeat every 2 s; a tab that hears none for 6 s becomes the leader. When two
// tabs lead, the visible one stays (else the lowest id); a closing leader hands over at once.
// Parts of the page use it with live.on(kind, handler); a handler gets the newest state, also a
// state it already had, so a handler reacts to what the state is, not to the message itself.
const live = (() => {
  "use strict";
  const HEARTBEAT_MS = 2000;
  const SILENCE_MS = 6000;
  const handlers = [];
  const last = new Map();   // key -> the newest state of that kind
  const matches = (prefix, key) => key === prefix || key.startsWith(`${prefix}:`);
  const deliver = (key, data) => {
    last.set(key, data);
    handlers.forEach(([prefix, handler]) => {
      if (!matches(prefix, key)) return;
      try { handler(data, key); } catch (error) { console.error(error); }
    });
  };
  const on = (prefix, handler) => {
    handlers.push([prefix, handler]);
    last.forEach((data, key) => { if (matches(prefix, key)) handler(data, key); });   // a part loaded later
  };

  const id = `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
  const channel = "BroadcastChannel" in window ? new BroadcastChannel("dashboard-live") : null;
  const send = (message) => { if (channel) channel.postMessage(message); };
  const visible = () => !document.hidden;
  let source = null;
  let leading = false;
  let beat = null;
  let claim = null;
  let heard = 0;   // when the last heartbeat of a leader came in

  const pass = (key, data) => { deliver(key, data); send({ type: "event", key, data }); };
  const open = () => {
    source = new EventSource("/events");
    source.onmessage = (event) => {
      const message = JSON.parse(event.data);
      pass(message.key, message.data);
    };
    source.onopen = () => pass("connection", { up: true });
    source.onerror = () => {
      pass("connection", { up: false });
      // The browser tries again by itself, except after an answer that is not an event stream.
      if (source && source.readyState === EventSource.CLOSED) {
        source = null;
        setTimeout(() => { if (leading && !source) open(); }, 3000);
      }
    };
  };
  const heartbeat = () => send({ type: "beat", id, visible: visible() });
  const lead = () => {
    clearTimeout(claim);
    claim = null;
    if (leading) return;
    leading = true;
    open();
    heartbeat();
    beat = setInterval(heartbeat, HEARTBEAT_MS);
  };
  const follow = () => {
    if (!leading) return;
    leading = false;
    clearInterval(beat);
    if (source) source.close();
    source = null;
    heard = Date.now();
  };
  const claimSoon = (spread) => {
    if (leading || claim) return;
    claim = setTimeout(lead, Math.random() * spread);
  };
  // The other leader stays when it is visible and this tab is not; with equal visibility the lowest id.
  const otherWins = (message) => (message.visible !== visible() ? message.visible : message.id < id);

  if (!channel) {
    lead();
  } else {
    channel.onmessage = ({ data: message }) => {
      if (message.type === "beat") {
        heard = Date.now();
        clearTimeout(claim);
        claim = null;
        if (leading && message.id !== id && otherWins(message)) follow();
      } else if (message.type === "event") {
        deliver(message.key, message.data);
      } else if (message.type === "hello" && leading) {
        heartbeat();   // there is a leader: the new tab need not claim
        last.forEach((data, key) => send({ type: "event", key, data }));
      } else if (message.type === "bye" && !leading) {
        heard = 0;
        claimSoon(300);
      }
    };
    setInterval(() => { if (!leading && Date.now() - heard > SILENCE_MS) claimSoon(1000); }, 1000);
    window.addEventListener("pagehide", () => { if (leading) { send({ type: "bye", id }); follow(); } });
    window.addEventListener("pageshow", (event) => { if (event.persisted) send({ type: "hello", id }); });
    // Back to this tab: ask for the newest state (F6).
    document.addEventListener("visibilitychange", () => { if (visible() && !leading) send({ type: "hello", id }); });
    send({ type: "hello", id });
    claim = setTimeout(lead, 300 + Math.random() * 300);   // nobody answered: lead
  }
  return { on };
})();

(() => {
  "use strict";

  // Portflow status in the top bar (spec 003, F13 and F14) --------------------------------

  const statusEl = () => document.getElementById("portflow-status");
  const reloadWatchEl = () => document.getElementById("portflow-reload-watch");
  let fingerprint = null;
  let wasBusy = null;
  let wasFetching = null;

  // Spec 041, F7: after Verversen, update the parts of the page that come from the fetched
  // evaluations (marked with data-live) without reloading, after every student of this page.
  // The server makes the HTML; this only swaps the parts that changed.
  const REFRESH_KEY = "refreshStarted";
  const liveSnapshot = new Map();
  document.querySelectorAll("[data-live]").forEach((el) => liveSnapshot.set(el.dataset.live, el.outerHTML));
  let liveRound = null;
  let liveDone = new Set();
  let liveBusy = false;
  let liveAgain = null;   // null, or whether the queued update is the final one

  function pageStudents() {
    return new Set(Array.from(document.querySelectorAll("[data-student-id]"), (el) => Number(el.dataset.studentId)));
  }

  async function liveUpdate(final) {
    if (liveBusy) { liveAgain = Boolean(liveAgain) || final; return; }
    liveBusy = true;
    let ok = true;
    try {
      const response = await fetch(location.href, { headers: { "X-Requested-With": "fetch" }, cache: "no-store" });
      if (!response.ok) throw new Error(String(response.status));
      const doc = new DOMParser().parseFromString(await response.text(), "text/html");
      // A student who was added in this round and is on this screen: only a reload shows the new row.
      const cells = new Set(Array.from(document.querySelectorAll("[data-live^='cell-']"), (el) => el.dataset.live));
      if (final && Array.from(doc.querySelectorAll("[data-live^='cell-']")).some((el) => !cells.has(el.dataset.live))) {
        location.reload();
        return;
      }
      doc.querySelectorAll("[data-live]").forEach((fresh) => {
        const key = fresh.dataset.live;
        const html = fresh.outerHTML;
        if (liveSnapshot.get(key) === html) return;
        const old = document.querySelector(`[data-live="${CSS.escape(key)}"]`);
        if (!old) return;
        const active = document.activeElement;
        if (active && old.contains(active) && active.matches("input, textarea, select")) return;   // keep what is typed
        const opened = Array.from(old.querySelectorAll("details"), (d) => d.open);
        const node = document.importNode(fresh, true);
        node.querySelectorAll("details").forEach((d, i) => { if (i < opened.length) d.open = opened[i]; });
        old.replaceWith(node);
        liveSnapshot.set(key, html);
      });
    } catch {
      ok = false;
    } finally {
      liveBusy = false;
    }
    if (!ok && final) { location.reload(); return; }   // could not update in place: show the new data anyway
    if (liveAgain !== null) {
      const again = liveAgain;
      liveAgain = null;
      liveUpdate(again);
    }
  }

  // The Portflow status panel and the user menu (spec 060) close on Escape or a click outside.
  function closePanelOnEscapeOrOutsideClick() {
    const panels = () => [statusEl(), document.getElementById("user-menu")].filter((p) => p?.open);
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") panels().forEach((panel) => { panel.open = false; });
    });
    document.addEventListener("click", (event) => {
      panels().forEach((panel) => { if (!panel.contains(event.target)) panel.open = false; });
    });
  }

  // Spec 047, F7: "Verversen" is updated in place (attributes and text), so the spinning icon
  // (CSS, driven by aria-busy) keeps turning instead of restarting at every update.
  function updateRefresh(html) {
    const button = document.querySelector("#refresh button.refresh-button");
    const template = document.createElement("template");
    template.innerHTML = html.trim();
    const fresh = template.content.querySelector("button.refresh-button");
    if (!button || !fresh) return replace("refresh", html);
    for (const name of ["aria-busy", "title", "disabled"]) {
      if (fresh.hasAttribute(name)) button.setAttribute(name, fresh.getAttribute(name));
      else button.removeAttribute(name);
    }
    button.querySelector(".status-text").innerHTML = fresh.querySelector(".status-text").innerHTML;
  }

  function replace(id, html, keepOpen) {
    const old = document.getElementById(id);
    if (!old) return;
    const wasOpen = old.open;
    const template = document.createElement("template");
    template.innerHTML = html.trim();
    const fresh = id === "portflow-status" ? template.content.firstElementChild : null;
    if (fresh) {
      if (keepOpen && wasOpen) fresh.open = true;
      old.replaceWith(fresh);
    } else {
      old.innerHTML = html;
    }
  }

  // Spec 063: the forms in these parts return to the page they were sent from; the server makes the
  // same HTML for every tab, so the "next" fields get the path of this tab here.
  function fillNext(ids) {
    ids.forEach((id) => {
      document.getElementById(id)?.querySelectorAll("input[name=next]").forEach((input) => { input.value = location.pathname; });
    });
  }

  // Spec 063: the server sends the status of the connection and the fetch round when it changes.
  function apply(status) {
    // "Uit Portflow kiezen" (spec 004, F5): once a login/refresh attempt that was
    // running finishes (success or failure), reload so the page shows the result
    // (the share list, or an updated message) without an extra click.
    const busyNow = status.state === "logging_in" || status.state === "refreshing";
    if (reloadWatchEl() && wasBusy === true && !busyNow) {
      location.reload();
      return;
    }
    wasBusy = busyNow;

    // Spec 041, F7: which students of this round are done. On the first status after loading a
    // page, only a Verversen of the last ten minutes counts (the page may be its result).
    const firstCheck = liveRound === null;
    const recent = Date.now() - Number(sessionStorage.getItem(REFRESH_KEY) || 0) < 600000;
    if (firstCheck || status.fetch_round !== liveRound) {
      liveDone = new Set(firstCheck && !recent ? status.fetch_students : []);
      liveRound = status.fetch_round;
    }
    const roundEnded = !status.fetch_running && (wasFetching === true || (firstCheck && recent && status.fetch_round));
    wasFetching = status.fetch_running;

    // Spec 005, F9: a page without students (nothing fetched yet) reloads once the round is done.
    if (roundEnded && document.querySelector("[data-reload-after-fetch]")) {
      sessionStorage.removeItem(REFRESH_KEY);
      location.reload();
      return;
    }
    const onPage = pageStudents();
    const fresh = status.fetch_students.filter((id) => !liveDone.has(id));
    fresh.forEach((id) => liveDone.add(id));
    if (fresh.some((id) => onPage.has(id))) liveUpdate(false);
    if (roundEnded) {
      sessionStorage.removeItem(REFRESH_KEY);
      liveUpdate(true);   // also the parts about more students: Te beoordelen, the counter in the menu
    }

    const typing = statusEl()?.contains(document.activeElement) && document.activeElement.matches("input, textarea");
    if (fingerprint !== null && status.fingerprint !== fingerprint && !typing) {
      replace("portflow-status", status.status_html, true);
      replace("portflow-banner", status.banner_html);
      replace("user-menu-name", status.user_html);
      replace("topbar-avatar", status.avatar_html);
      updateRefresh(status.refresh_html);
      fillNext(["portflow-status", "portflow-banner", "refresh"]);
    }
    if (!typing) fingerprint = status.fingerprint;
  }

  if (statusEl()) {
    closePanelOnEscapeOrOutsideClick();
    live.on("portflow", apply);
  }

  // Spec 061, F2: collapse or expand the sidebar without reloading the page; the server remembers it (F6).
  const sidebarToggle = document.querySelector("[data-sidebar-toggle]");
  if (sidebarToggle) {
    const shell = document.getElementById("shell");
    const sidebar = sidebarToggle.closest(".sidebar");
    sidebarToggle.addEventListener("submit", (event) => {
      event.preventDefault();
      const collapse = !shell.classList.contains("is-collapsed");
      shell.classList.toggle("is-collapsed", collapse);
      // F4: do not open over the content again until the mouse has left the sidebar.
      if (collapse) shell.classList.add("is-resting");
      const button = sidebarToggle.querySelector("button");
      button.setAttribute("aria-expanded", collapse ? "false" : "true");
      button.title = collapse ? "Uitklappen" : "Inklappen";
      button.blur();
      const data = new FormData(sidebarToggle);
      data.set("ingeklapt", collapse ? "1" : "0");
      fetch(sidebarToggle.action, { method: "POST", body: data, headers: { "X-Fetch": "1" } }).catch(() => {});
      sidebarToggle.querySelector("input[name=ingeklapt]").value = collapse ? "0" : "1";   // the next click does the opposite
    });
    sidebar.addEventListener("mouseleave", () => shell.classList.remove("is-resting"));
  }

  // Spec 078: drag the divider between the two parts of the evaluation page; the server remembers it (F3).
  const splitDivider = document.querySelector("[data-eval-divider]");
  if (splitDivider) {
    const work = splitDivider.closest("[data-eval-split]");
    const DIVIDER = 24, MIN_LEFT = 400, MIN_RIGHT = 320;   // F2, the same numbers as in app.css
    let dragging = null;
    const shareAt = (clientX) => {   // the share (%) of the left part when the divider's middle is at clientX
      const box = work.getBoundingClientRect();
      const rest = box.width - DIVIDER;
      const left = Math.min(Math.max(clientX - box.left - DIVIDER / 2, MIN_LEFT), box.width - DIVIDER - MIN_RIGHT);
      const share = Math.round(Math.max(left, 0) / rest * 1000) / 10;
      return Math.min(Math.max(share, 10), 95);   // the range the server accepts (db.EVALUATION_SPLIT_RANGE)
    };
    const setShare = (share) => {
      work.style.setProperty("--eval-left", String(share));
      splitDivider.setAttribute("aria-valuenow", String(Math.round(share)));
    };
    splitDivider.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      event.preventDefault();
      splitDivider.setPointerCapture(event.pointerId);
      dragging = { start: work.style.getPropertyValue("--eval-left") };
      work.classList.add("is-resizing");
    });
    splitDivider.addEventListener("pointermove", (event) => {
      if (dragging) setShare(shareAt(event.clientX));
    });
    const stop = () => {
      if (!dragging) return;
      const changed = work.style.getPropertyValue("--eval-left") !== dragging.start;
      dragging = null;
      work.classList.remove("is-resizing");
      if (!changed) return;
      const data = new FormData();   // F3: saved after letting go, not while dragging
      data.set("links", work.style.getPropertyValue("--eval-left").trim());
      fetch(splitDivider.dataset.action, { method: "POST", body: data, headers: { "X-Fetch": "1" } }).catch(() => {});
    };
    splitDivider.addEventListener("pointerup", stop);
    splitDivider.addEventListener("pointercancel", stop);
    splitDivider.addEventListener("lostpointercapture", stop);
  }

  // Spec 041 (before: spec 019, F14): "Verversen" fetches only the students on the screen: the list
  // on Overzicht and Beheer › Studenten (after filters and search), the table on Evaluaties, the
  // student of a student page or an evaluation page. A page without students sends none and no
  // "scherm": then everyone is fetched (F4).
  // Spec 047, F4: Shift+click fetches these students fully instead of only the changed ones.
  let refreshFull = false;
  document.addEventListener("click", (event) => {
    if (event.target.closest("form.refresh button")) refreshFull = event.shiftKey;
  }, true);
  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!form.matches("form.refresh")) return;
    sessionStorage.setItem(REFRESH_KEY, String(Date.now()));
    form.querySelectorAll("input[name=student], input[name=scherm], input[name=full]").forEach((el) => el.remove());
    if (refreshFull) {
      const full = document.createElement("input");
      full.type = "hidden"; full.name = "full"; full.value = "1";
      form.appendChild(full);
      refreshFull = false;
    }
    const add = (value) => {
      const input = document.createElement("input");
      input.type = "hidden"; input.name = "student"; input.value = value;
      form.appendChild(input);
    };
    document.querySelectorAll("#student-table tr[data-student-id], .compact-table tr[data-student-id]").forEach((row) => {
      if (!row.hidden && !row.closest(".table-group")?.hidden) add(row.dataset.studentId);
    });
    // Spec 055, F1: the evaluation page names its student (Verversen fetches it first).
    document.querySelectorAll("[data-refresh-student]").forEach((el) => add(el.dataset.refreshStudent));
    // Spec 065, F6: Evaluaties without the progress table still knows the students of "wie".
    document.querySelectorAll("[data-refresh-students]").forEach((el) => {
      el.dataset.refreshStudents.split(",").filter(Boolean).forEach(add);
    });
    if (document.querySelector("#student-table, .compact-table, [data-refresh-scope], [data-refresh-students]")) {
      const screen = document.createElement("input");
      screen.type = "hidden"; screen.name = "scherm"; screen.value = "1";
      form.appendChild(screen);
    }
    // Spec 041, F7: start the round in the background, so the page (search, scroll, open parts)
    // stays as it is; the status check then follows the round and updates the page.
    event.preventDefault();
    form.querySelector("button")?.setAttribute("disabled", "");
    // The POST wakes /events, which sends the new status (spec 063).
    fetch(form.action, { method: "POST", body: new FormData(form), headers: { "X-Requested-With": "fetch" } })
      .catch(() => form.submit());
  }, true);
})();

(() => {
  "use strict";

  // "Uit Portflow kiezen": the loading indicator that fetches the share list as an HTML
  // fragment (spec 004, F6 technical), plus search, select all/none and the submit
  // button once the list is there (F9, F11).

  function enhancePickList() {
    const list = document.getElementById("portflow-candidates");
    const submit = document.getElementById("portflow-submit");
    if (!list || !submit) return;

    const rows = () => Array.from(list.querySelectorAll(".pick-row"));
    const checkbox = (row) => row.querySelector("input[type=checkbox]");

    function visibleRows(query) {
      return rows().filter((row) => {
        const visible = !query || row.dataset.pickName.includes(query);
        row.hidden = !visible;
        return visible;
      });
    }

    // "student|studenten" by default; the Coaches and Gildemeesters pages pass their own words.
    const [single, plural] = (list.dataset.pickNoun || "student|studenten").split("|");
    const capital = (word) => word.charAt(0).toUpperCase() + word.slice(1);

    function updateSubmit() {
      const count = rows().filter((row) => checkbox(row).checked).length;
      submit.textContent = count === 0 ? `${capital(plural)} toevoegen` : `${count} ${count === 1 ? single : plural} toevoegen`;
      submit.disabled = count === 0;
    }

    const search = document.getElementById("portflow-search");
    search?.addEventListener("input", () => visibleRows(search.value.trim().toLowerCase()));

    list.addEventListener("change", (event) => {
      if (event.target.matches("input[type=checkbox]")) updateSubmit();
    });

    document.querySelectorAll("[data-pick-select]").forEach((button) => {
      button.addEventListener("click", () => {
        const checked = button.dataset.pickSelect === "all";
        visibleRows(search?.value.trim().toLowerCase() || "").forEach((row) => {
          const input = checkbox(row);
          if (!input.disabled) input.checked = checked;
        });
        updateSubmit();
      });
    });

    updateSubmit();
  }

  const loading = document.getElementById("portflow-list-loading");
  if (loading) {
    fetch(loading.dataset.fragmentUrl, { headers: { Accept: "text/html" } })
      .then((response) => {
        if (!response.ok) throw new Error("fragment fetch failed");
        return response.text();
      })
      .then((html) => {
        const template = document.createElement("template");
        template.innerHTML = html.trim();
        loading.replaceWith(template.content);
        enhancePickList();
      })
      .catch(() => {
        loading.innerHTML =
          `<p class="muted">Niet gelukt. <a href="${location.pathname}/lijst">Opnieuw proberen</a>.</p>`;
      });
  } else {
    enhancePickList();
  }
})();

(() => {
  "use strict";

  // Spec 045, F11: the button says in which browser "Nu openen" opens the dashboard.
  document.querySelectorAll("select[data-open-label]").forEach((select) => {
    const button = select.form.querySelector("[data-open-button]");
    select.addEventListener("change", () => {
      button.textContent = "Nu openen in " + select.selectedOptions[0].dataset.open;
    });
  });

  // Spec 051, F5: a tick in a week chart legend saves at once. Delegated, because the live update
  // (spec 041) replaces the chart and its legend.
  document.addEventListener("change", (event) => {
    const form = event.target.closest(".week-legend");
    if (form) form.submit();
  });

  // Timeline of evaluations (spec 029, F2): show the chosen students at once; the button is for no-JS.
  const who = document.getElementById("timeline-who");
  if (!who) return;
  who.querySelectorAll("[data-js-hide]").forEach((el) => { el.hidden = true; });
  who.addEventListener("change", () => who.submit());
})();

(() => {
  "use strict";

  // Student overview (spec 001): submit filters on change (F13-F16), search while typing
  // with ⌘K (F17), sort by clicking a column header (F18) and keep the counter right (F19).

  const card = document.getElementById("student-table");
  if (!card) return;

  card.querySelectorAll(".js-hide").forEach((el) => { el.hidden = true; });

  const filters = document.getElementById("table-filters");
  filters?.addEventListener("change", (event) => {
    if (event.target.matches("select, input[type=checkbox]")) filters.submit();
  });
  filters?.addEventListener("submit", () => {
    // Do not put the (client-side) search or empty filters in the address.
    filters.querySelectorAll("select, input").forEach((el) => {
      if (el.id === "table-search" || (!el.value && el.tagName === "SELECT") || (el.type === "checkbox" && !el.checked)) {
        el.disabled = true;
      }
    });
  });

  // Spec 028: fold the filters away or show them without reloading; the state is kept (F5).
  const foldForm = document.getElementById("filters-fold");
  const foldButton = document.querySelector(".filters-toggle");
  foldButton?.addEventListener("click", (event) => {
    event.preventDefault();
    const main = document.querySelector("main.content");
    const compact = !main.classList.contains("filters-compact");
    main.classList.toggle("filters-compact", compact);
    foldButton.setAttribute("aria-expanded", String(!compact));
    foldButton.value = compact ? "uitgebreid" : "compact";
    const data = new FormData(foldForm);
    data.set("stand", compact ? "compact" : "uitgebreid");
    fetch(foldForm.action, { method: "POST", body: data, headers: { "X-Requested-With": "fetch" } });
  });

  const listColumnForm = document.getElementById("list-column-form");   // spec 010, F5
  listColumnForm?.addEventListener("change", () => listColumnForm.submit());

  const colourForm = document.getElementById("colour-form");   // F23
  colourForm?.addEventListener("change", () => colourForm.submit());

  const columnForm = document.getElementById("column-form");
  columnForm?.addEventListener("change", () => columnForm.submit());

  // Custom columns (F8): save when the field loses focus after a change, or with Enter.
  card.querySelectorAll(".custom-cell [name=waarde]").forEach((input) => {   // spec 024: also the choice list
    input.addEventListener("change", () => input.form.submit());
  });

  const table = document.getElementById("students");
  const count = document.getElementById("table-count");
  const search = document.getElementById("table-search");

  // Spec 019: small saves without reloading the overview.
  async function post(form) {
    const response = await fetch(form.action, {
      method: "POST", body: new FormData(form), headers: { "X-Requested-With": "fetch" },
    });
    if (!response.ok) throw new Error(await response.text() || "Opslaan is niet gelukt.");
    if (response.status === 205) location.reload();   // spec 025: the invulling was filled as well
    return response;
  }

  // F4, F5: hide a student, or show again. With "Alle studenten die ik niet heb verborgen"
  // the row disappears; with every other choice of who it is dimmed.
  // Spec 068, F6: on Evaluaties the choice "wie" at the top of the page applies.
  const who = document.querySelector("#table-filters select[name=wie], #timeline-who select[name=wie]");
  card.querySelectorAll(".hide-form").forEach((form) => {
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const row = form.closest(".student-row");
      const hide = form.dataset.hideAction === "hide";
      post(form).then(() => {
        if (hide && who?.value === "zichtbaar") {
          const group = row.closest(".table-group");
          row.remove();
          const header = group?.querySelector(".group-count");
          const left = group ? group.querySelectorAll(".student-row").length : 0;
          if (header) header.textContent = `${left} student${left === 1 ? "" : "en"}`;
          if (group && left === 0) group.remove();
          if (!table.querySelector(".student-row")) { location.reload(); return; }
          updateCount();
        } else {
          row.classList.toggle("is-hidden-student", hide);
        }
      }).catch((error) => alert(error.message));
    });
  });

  // Spec 022: the lists in the student list save right away. The sort value follows the choice;
  // a guild change reloads in place, because the guild master column changes along.
  card.querySelectorAll(".inline-pick select").forEach((select) => {
    select.addEventListener("change", () => {
      const form = select.form;
      post(form).then(() => {
        if (form.hasAttribute("data-reload")) { location.reload(); return; }
        // The first-name and full-name columns save the same field: keep both lists in step.
        form.closest("tr").querySelectorAll(".inline-pick").forEach((other) => {
          if (other.action !== form.action) return;
          const list = other.querySelector("select");
          list.value = select.value;
          const cell = other.closest("td");
          const text = list.value ? list.selectedOptions[0].textContent.trim().toLowerCase() : "~";
          if (cell.dataset.col === "semester") cell.dataset.sortValue = list.value || "99";
          else if (!cell.dataset.col.startsWith("guildmaster")) cell.dataset.sortValue = text;
        });
      }).catch((error) => { alert(error.message); location.reload(); });
    });
  });

  // Spec 021: make me coach or guild master; reload in place, because more cells can change.
  card.querySelectorAll(".make-me-form").forEach((form) => {
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      post(form).then(() => location.reload()).catch((error) => alert(error.message));
    });
  });

  function updateCount() {
    if (!table || !count) return;
    const visible = table.querySelectorAll(".student-row:not([hidden])").length;
    count.textContent = `${visible} van ${count.dataset.total} studenten`;
  }

  search?.addEventListener("input", () => {
    const query = search.value.trim().toLowerCase();
    table?.querySelectorAll(".table-group").forEach((group) => {
      let any = false;
      group.querySelectorAll(".student-row").forEach((row) => {
        row.hidden = Boolean(query) && !row.dataset.search.includes(query);
        any = any || !row.hidden;
      });
      group.hidden = !any;
    });
    updateCount();
  });

  document.addEventListener("keydown", (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k" && search) {
      event.preventDefault();
      search.focus();
      search.select();
    }
  });

  function sortValue(row, key, index) {
    if (row.dataset[`sort${key.charAt(0).toUpperCase()}${key.slice(1)}`] !== undefined) {
      return row.dataset[`sort${key.charAt(0).toUpperCase()}${key.slice(1)}`];
    }
    const cell = row.children[index];
    const value = cell?.dataset.sortValue ?? "";
    return value !== "" && !Number.isNaN(Number(value)) ? Number(value) : value;
  }

  table?.querySelectorAll("thead th[data-sort]").forEach((th, index) => {
    th.querySelector("button")?.addEventListener("click", () => {
      const ascending = th.getAttribute("aria-sort") !== "ascending";
      table.querySelectorAll("thead th").forEach((other) => other.removeAttribute("aria-sort"));
      th.setAttribute("aria-sort", ascending ? "ascending" : "descending");
      const key = th.dataset.sort.replace(/[-_]([a-z])/g, (_, c) => c.toUpperCase());
      const byData = ["name", "guild", "squad", "semester", "role", "coach", "coachFull", "guildMaster", "guildMasterFull", "track", "tribe"].includes(key);
      table.querySelectorAll(".table-group").forEach((group) => {
        const rows = Array.from(group.querySelectorAll(".student-row"));
        rows.sort((a, b) => {
          const va = sortValue(a, byData ? key : "", index);
          const vb = sortValue(b, byData ? key : "", index);
          const order = typeof va === "number" && typeof vb === "number" ? va - vb : String(va).localeCompare(String(vb), "nl");
          return (ascending ? order : -order) || a.dataset.sortName.localeCompare(b.dataset.sortName, "nl");
        });
        rows.forEach((row) => group.appendChild(row));
      });
    });
  });
})();

(() => {
  "use strict";

  // Student bewerken (spec 011, F2): show the guild that follows from the chosen primary role.
  const role = document.getElementById("primary-role");
  const guild = document.getElementById("guild-of-role");
  if (!role || !guild) return;
  role.addEventListener("change", () => {
    const option = role.options[role.selectedIndex];
    guild.textContent = option.value ? option.dataset.guild : "–";
  });
})();

(() => {
  "use strict";

  // Excel import preview (spec 013, F6): search, select all/none and the count on the button.
  const list = document.getElementById("import-rows");
  const submit = document.getElementById("import-submit");
  if (!list || !submit) return;
  const boxes = () => Array.from(list.querySelectorAll("input[data-import-new]"));
  const search = document.getElementById("import-search");

  function update() {
    const count = boxes().filter((box) => box.checked).length;
    submit.textContent = `Importeren (${count} toevoegen, ${submit.dataset.existing} bijwerken)`;
  }
  search?.addEventListener("input", () => {
    const query = search.value.trim().toLowerCase();
    list.querySelectorAll(".import-row").forEach((row) => { row.hidden = Boolean(query) && !row.dataset.search.includes(query); });
  });
  document.querySelectorAll("[data-import-select]").forEach((button) => {
    button.addEventListener("click", () => {
      boxes().forEach((box) => { if (!box.closest(".import-row").hidden) box.checked = button.dataset.importSelect === "all"; });
      update();
    });
  });
  list.addEventListener("change", update);
})();

(() => {
  "use strict";

  // Alles verwijderen (spec 014, F3): the button works only after typing the word.
  const word = document.getElementById("reset-word");
  const submit = document.getElementById("reset-submit");
  if (!word || !submit || submit.disabled) return;
  const check = () => { submit.disabled = word.value.trim().toUpperCase() !== word.dataset.word; };
  word.addEventListener("input", check);
  check();
})();

(() => {
  "use strict";

  // Student bewerken, guilds (spec 016, F4): add and remove guild rows.
  document.documentElement.classList.add("js");
  const rows = document.getElementById("guild-rows");
  if (!rows) return;
  const add = document.getElementById("guild-add");
  const all = () => Array.from(rows.querySelectorAll(".guild-row"));
  const empty = all().find((row) => row.classList.contains("is-empty"));
  const template = empty?.cloneNode(true);
  if (empty && all().length > 1) empty.remove();   // with JavaScript the extra empty row is not needed

  rows.addEventListener("click", (event) => {
    const button = event.target.closest("[data-guild-remove]");
    if (!button) return;
    const row = button.closest(".guild-row");
    if (all().length > 1) row.remove();
    else row.querySelectorAll("select").forEach((select) => { select.value = ""; });
  });
  add?.addEventListener("click", () => {
    const row = template.cloneNode(true);
    row.querySelectorAll("select").forEach((select) => { select.value = ""; });
    add.before(row);
    row.querySelector("select")?.focus();
  });
})();

(() => {
  "use strict";

  // Project form (spec 012, F11): fill the display name while typing, until the user edits it.
  const display = document.getElementById("project-display");
  if (!display) return;
  const form = display.form;
  const value = (name) => form.querySelector(`[name=${name}]`).value.trim();
  const fill = () => {
    if (display.dataset.edited) return;
    const number = value("nummer");
    const base = value("opdrachtgever") ? `${value("opdrachtgever")} - ${value("naam")}` : value("naam");
    display.value = base ? (number ? `${base} (${number.padStart(2, "0")})` : base) : "";
  };
  display.addEventListener("input", () => { display.dataset.edited = display.value ? "1" : ""; });
  ["nummer", "naam", "opdrachtgever"].forEach((name) => form.querySelector(`[name=${name}]`).addEventListener("input", fill));
})();

(() => {
  "use strict";

  // Spec 020, U2: the bar for a new version appears (or goes, after "Later" in another tab) on a page
  // that is already open. The "next" field gets the path of this tab, as for the Portflow bar.
  const slot = document.getElementById("update-banner");
  if (!slot) return;
  live.on("release", (release) => {
    if (slot.dataset.version === release.version) return;   // as the page already shows it
    slot.dataset.version = release.version;
    slot.innerHTML = release.banner_html;
    slot.querySelectorAll("input[name=next]").forEach((input) => { input.value = location.pathname + location.search; });
  });
})();

(() => {
  "use strict";

  // Spec 020, U3: while updating, follow the version of the app until the new one answers.
  // Spec 063: through /events; while the app restarts the connection is gone and comes back by itself.
  const box = document.getElementById("updating");
  const step = document.getElementById("updating-step");
  if (!box || !step) return;
  const oldVersion = box.dataset.version;
  const attempt = box.dataset.attempt;
  const stuck = document.getElementById("updating-stuck");
  const STUCK_AFTER_MS = 3 * 60 * 1000;
  let lastAnswer = Date.now();
  let ended = false;
  live.on("update", (answer) => {
    if (ended) return;
    lastAnswer = Date.now();
    if (stuck) stuck.hidden = true;
    const done = answer.result && answer.result.attempt === attempt && answer.result.ok;   // a beta keeps the number
    if (answer.version !== oldVersion || done) {
      ended = true;
      window.location.href = "/instellingen#versie";
      return;
    }
    const failed = answer.result && answer.result.attempt === attempt && !answer.result.ok;
    if (answer.update.error || failed) {
      ended = true;
      step.textContent = failed ? answer.result.message : answer.update.error;
      box.querySelector("h2").textContent = "Bijwerken is niet gelukt";
      const manual = box.querySelector("[data-manual-install-after-failure]");   // spec 020, U9
      if (manual) manual.hidden = false;
      return;
    }
    if (answer.update.step) step.textContent = answer.update.step;
  });
  let down = false;
  live.on("connection", (state) => {
    if (ended) return;
    if (state.up) {
      down = false;
      if (stuck) stuck.hidden = true;
    } else {
      if (!down) lastAnswer = Date.now();
      down = true;
      step.textContent = "Opnieuw starten";   // the app is restarting: the connection comes back by itself
    }
  });
  // Spec 020, U3: the app has not answered for three minutes: show what to do (a clock in the page).
  window.setInterval(() => {
    if (!ended && down && stuck && Date.now() - lastAnswer > STUCK_AFTER_MS) stuck.hidden = false;
  }, 5000);

  // Spec 020, U9: copy the install line. Works without the dashboard answering (the page is already loaded).
  box.querySelectorAll("[data-copy-line]").forEach((button) => {
    button.addEventListener("click", () => {
      const line = button.parentElement.querySelector("[data-copy-source]").textContent;
      const done = button.parentElement.querySelector("[data-copy-done]");
      const shown = () => { done.hidden = false; window.setTimeout(() => { done.hidden = true; }, 3000); };
      const fallback = () => {
        const area = document.createElement("textarea");
        area.value = line;
        document.body.append(area);
        area.select();
        try { if (document.execCommand("copy")) shown(); } finally { area.remove(); }
      };
      if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(line).then(shown, fallback);
      else fallback();
    });
  });
})();

(() => {
  "use strict";

  // Spec 034, F1: fetch the evidence of this student when the page opens, then replace the block.
  const block = document.getElementById("evidence-block");
  if (!block) return;
  const status = document.getElementById("evidence-status");
  if (status) status.textContent = "Bewijsstukken ophalen…";
  fetch(block.dataset.fetch, { method: "POST", headers: { "X-Requested-With": "fetch" } })
    .then((response) => (response.ok ? response.text() : Promise.reject(response.status)))
    .then((html) => {
      if (block.hasAttribute("data-silent")) return;   // spec 055, F10: only fetched (for the AI advice), not shown
      block.outerHTML = html;
      // Spec 039: the evaluation page lists the evidence per skill too; show them once fetched.
      if (document.querySelector("[data-evidence-pending]")) window.location.reload();
    })
    .catch(() => { if (status) status.textContent = "Ophalen is niet gelukt; probeer het later opnieuw."; });
})();

(() => {
  "use strict";

  // Spec 035, F4: a click on a feedback request or reply opens the side panel with the conversation;
  // spec 037: also an evaluation block, a level cell or an evidence dot (data-panel-title).
  const panel = document.getElementById("feedback-panel");
  if (!panel) return;
  const open = (target, link, failed) => {
    const body = target.querySelector(".side-panel-body");
    target.querySelector("h2").textContent = link.dataset.panelTitle || "Feedback";
    body.textContent = "Laden…";
    target.hidden = false;
    fetch(link.href, { headers: { "X-Requested-With": "fetch" } })
      .then((response) => (response.ok ? response.text() : Promise.reject(response.status)))
      .then((html) => { body.innerHTML = html; })
      .catch(() => { body.textContent = failed; });
  };
  document.addEventListener("click", (event) => {
    const mark = event.target.closest("[data-feedback]");
    if (mark) {
      event.preventDefault();
      open(panel, mark, "Dit kon niet worden geladen.");
      return;
    }
    if (event.target.closest("[data-close-panel]")) panel.hidden = true;
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    const viewer = document.getElementById("file-viewer");
    if (viewer && !viewer.hidden) return;   // spec 038: Esc first closes "Groot bekijken"
    panel.hidden = true;
  });
})();

(() => {
  "use strict";

  // Spec 038, F1a: "Groot bekijken" shows a file over almost the whole screen; close with the
  // close button, Esc or a click next to it. F6: a file that cannot be shown gets a message.
  const viewer = document.getElementById("file-viewer");
  if (!viewer) return;
  const body = document.getElementById("file-viewer-body");
  const close = () => { viewer.hidden = true; body.replaceChildren(); };
  const media = (display, src, name) => {
    if (display === "image") return Object.assign(document.createElement("img"), { src, alt: name });
    if (display === "video") return Object.assign(document.createElement("video"), { src, controls: true, autoplay: true });
    return Object.assign(document.createElement("iframe"), { src, title: name });
  };
  document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-file-large]");
    if (button) {
      document.querySelectorAll("#feedback-panel video").forEach((video) => video.pause());
      document.getElementById("file-viewer-title").textContent = button.dataset.fileName || "Bestand";
      body.replaceChildren(media(button.dataset.fileDisplay, button.dataset.fileLarge, button.dataset.fileName || ""));
      viewer.hidden = false;
      return;
    }
    if (event.target.closest("[data-close-viewer]") || event.target === viewer) close();
  });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape" && !viewer.hidden) close(); });
  // An image or video that cannot be fetched: a short message in its place (an iframe shows the
  // message page of the server itself).
  document.addEventListener("error", (event) => {
    const element = event.target;
    if (!(element instanceof HTMLElement) || !element.matches("[data-file-media]")) return;
    const message = Object.assign(document.createElement("p"), {
      className: "muted", textContent: "Dit bestand kan niet in het dashboard worden getoond." });
    element.replaceWith(message);
  }, true);
})();

(() => {
  "use strict";

  // Spec 001, F6: place the details of a level cell relative to the window, below the cell when
  // there is room and above it otherwise. Inside a table that scrolls sideways an absolutely
  // positioned tooltip is clipped and gives the table a scroll bar (seen on the bottom rows).
  const GAP = 4;
  const place = (cell) => {
    const tip = cell.querySelector(".level-details");
    if (!tip) return;
    tip.classList.add("is-floating");
    const box = cell.querySelector(".level")?.getBoundingClientRect() || cell.getBoundingClientRect();
    const width = tip.offsetWidth;
    const height = tip.offsetHeight;
    const below = box.bottom + GAP + height <= window.innerHeight;
    const top = below ? box.bottom + GAP : Math.max(GAP, box.top - GAP - height);
    const left = Math.min(Math.max(GAP, box.left + box.width / 2 - width / 2), window.innerWidth - width - GAP);
    tip.style.top = `${top}px`;
    tip.style.left = `${left}px`;
  };
  const reset = (cell) => {
    const tip = cell?.querySelector(".level-details.is-floating");
    if (!tip) return;
    tip.classList.remove("is-floating");
    tip.style.top = "";
    tip.style.left = "";
  };
  document.addEventListener("mouseover", (event) => {
    const cell = event.target.closest(".col-skill");
    if (cell && !cell.contains(event.relatedTarget)) requestAnimationFrame(() => place(cell));
  });
  document.addEventListener("mouseout", (event) => {
    const cell = event.target.closest(".col-skill");
    if (cell && !cell.contains(event.relatedTarget)) reset(cell);
  });
  document.addEventListener("focusin", (event) => {
    const cell = event.target.closest(".col-skill");
    if (cell) requestAnimationFrame(() => place(cell));
  });
  document.addEventListener("focusout", (event) => reset(event.target.closest(".col-skill")));
  // While the page or the table scrolls, keep a visible tooltip next to its cell.
  document.addEventListener("scroll", () => {
    document.querySelectorAll(".level-details.is-floating").forEach((tip) => place(tip.closest(".col-skill")));
  }, true);
})();

(() => {
  "use strict";

  // Spec 040, F4: the AI advice is made in the background; the card shows the progress and
  // replaces itself until it is done. The buttons work without a page reload.
  // Spec 063: /events sends the card of every advice job when it changes.
  const replaceCard = (html) => {
    const card = document.getElementById("ai-advies");
    if (!card) return;
    card.outerHTML = html;
  };
  let lastCard = null;
  live.on("advice", (advice) => {
    const card = document.getElementById("ai-advies");
    if (!card || card.dataset.advice !== advice.url || advice.html === lastCard) return;
    // Nothing runs, here or there: keep the card as it is (and what is being typed in it).
    if (!card.hasAttribute("data-advice-busy") && !advice.busy) return;
    lastCard = advice.html;
    replaceCard(advice.html);
  });
  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!form.matches("[data-advice-form]")) return;
    event.preventDefault();
    form.querySelector("button").disabled = true;
    fetch(form.action, { method: "POST", body: new FormData(form), headers: { "X-Requested-With": "fetch" } })
      .then((r) => (r.ok ? r.text() : Promise.reject(r.status)))
      .then(replaceCard)
      .catch(() => form.submit());
  });

  // Spec 040 (F12 step 3, F28, F29) and spec 042: the scripts of the AI parts. In Instellingen that part
  // arrives after the page (spec 050), so they also run on a piece that was loaded later.
  const initAi = (root) => {
  // Spec 040, F12, step 3: downloading the model, with a progress bar.
  const pull = root.querySelector("[data-pull-status]");
  if (pull) {
    const bar = pull.querySelector("progress");
    const text = pull.querySelector("[data-pull-text]");
    const box = pull.querySelector(".wizard-progress");
    const show = (s) => {
      box.hidden = false;
      bar.value = s.total ? Math.round((s.done / s.total) * 100) : 0;
      const gb = (n) => (n / 1e9).toFixed(1).replace(".", ",");
      const name = s.model && pull.dataset.pullHash ? `${s.model}: ` : "";
      text.textContent = s.error || name + (s.total ? `${s.status} · ${gb(s.done)} van ${gb(s.total)} GB` : s.status);
    };
    const buttons = () => pull.querySelectorAll("[data-pull-form] button");
    // Spec 063: /events sends the state of the download. This part follows it once a download
    // runs that it shows: started here, or already running when the page was made.
    let following = !box.hidden;
    const follow = (s) => {
      if (!pull.isConnected || (!following && !s.running)) return;
      if (s.running) {
        following = true;
        show(s);
      } else if (!s.error) {
        following = false;
        window.location.hash = pull.dataset.pullHash || "stap-3";
        window.location.reload();
      } else {
        following = false;
        show(s);
        buttons().forEach((b) => { b.disabled = false; });
      }
    };
    // F28: in Instellingen there is a form per tested model and one for a name of your own.
    pull.querySelectorAll("[data-pull-form]").forEach((form) => form.addEventListener("submit", (event) => {
      event.preventDefault();
      buttons().forEach((b) => { b.disabled = true; });
      fetch(form.action, { method: "POST", body: new FormData(form), headers: { "X-Requested-With": "fetch" } })
        .then((r) => r.json())
        .then((s) => {
          if (s.error && !s.running) { show(s); buttons().forEach((b) => { b.disabled = false; }); return; }
          following = true;
          follow(s);
        })
        .catch(() => { following = true; });
    }));
    live.on("pull", follow);
  }

  // Spec 042, F4: copy the whole AI log as plain text.
  root.querySelectorAll("[data-copy-log]").forEach((button) => {
    button.addEventListener("click", () => {
      const source = document.getElementById(button.dataset.copyLog);
      const done = button.parentElement.querySelector("[data-copy-done]");
      const shown = () => { if (done) { done.hidden = false; setTimeout(() => { done.hidden = true; }, 3000); } };
      const fallback = () => {
        source.hidden = false;
        source.select();
        try { document.execCommand("copy"); shown(); } finally { source.hidden = true; }
      };
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(source.value).then(shown, fallback);
      } else {
        fallback();
      }
    });
  });

  // Spec 040, F29: show the chosen number of cores next to the slider.
  root.querySelectorAll("[data-cores-output]").forEach((slider) => {
    const output = document.getElementById(slider.dataset.coresOutput);
    slider.addEventListener("input", () => { output.textContent = `${slider.value} van ${slider.max}`; });
  });
  };
  initAi(document);

  // Spec 053, F9: a link to a section of Instellingen (or a part inside one) opens it and every
  // section around it, jumps there and lets the card light up briefly.
  const openSetting = (target) => {
    for (let d = target.closest("details"); d; d = d.parentElement && d.parentElement.closest("details")) d.open = true;
    target.scrollIntoView();
    const card = target.closest(".setting");
    if (card) { card.classList.remove("is-flash"); void card.offsetWidth; card.classList.add("is-flash"); }
  };
  const settingsPage = document.querySelector("[data-settings]");
  if (settingsPage) {
    const fromHash = () => {
      const target = window.location.hash && document.getElementById(decodeURIComponent(window.location.hash.slice(1)));
      if (target && settingsPage.contains(target)) openSetting(target);
    };
    fromHash();
    window.addEventListener("hashchange", fromHash);
    // F6: fold every section open or shut.
    settingsPage.querySelectorAll("[data-settings-all]").forEach((button) => button.addEventListener("click", () => {
      settingsPage.querySelectorAll("details.setting").forEach((d) => { d.open = button.dataset.settingsAll === "open"; });
    }));
  }

  // Spec 050: a part of a page that waits for something slow (Instellingen: the state of Ollama) is loaded
  // after the page and replaces its placeholder; a link to an anchor in it (#ai-laptop) still lands there.
  // Spec 070: also the tab AI-overzicht of the evaluation page, with its own message (data-load-error).
  document.querySelectorAll("[data-load-fragment]").forEach((placeholder) => {
    const failed = placeholder.dataset.loadError || "De status kon niet worden opgehaald.";
    // Spec 053, F4: the summary in the head of the closed section comes with the fragment.
    const setting = placeholder.closest(".setting");
    const headSummary = setting && setting.querySelector("[data-ai-summary]");
    fetch(placeholder.dataset.loadFragment, { headers: { Accept: "text/html" } })
      .then((response) => (response.ok ? response.text() : Promise.reject(new Error("fragment"))))
      .then((html) => {
        const template = document.createElement("template");
        template.innerHTML = html.trim();
        const fresh = template.content.firstElementChild;
        placeholder.replaceWith(template.content);
        if (fresh) initAi(fresh);
        const summary = fresh && fresh.querySelector("[data-setting-summary]");
        if (summary && headSummary) headSummary.innerHTML = summary.innerHTML;
        const target = window.location.hash && document.getElementById(window.location.hash.slice(1));
        if (target && fresh && fresh.contains(target)) openSetting(target);
      })
      .catch(() => {   // spec 050, F3; spec 070, F4
        const message = document.createElement("p");
        message.className = "muted";
        message.textContent = failed;
        placeholder.replaceChildren(message);
        if (headSummary) headSummary.textContent = failed;
      });
  });

  // Spec 040, F12, step 4: the trial question.
  const trial = document.querySelector("[data-trial]");
  if (trial) {
    const result = document.querySelector("[data-trial-result]");
    trial.addEventListener("click", () => {
      trial.disabled = true;
      result.hidden = false;
      result.className = "wizard-check";
      const started = Date.now();
      result.textContent = "Bezig… (de eerste keer laadt Ollama het model; dat kan een minuut duren)";
      const tick = setInterval(() => {
        result.textContent = `Bezig… ${Math.round((Date.now() - started) / 1000)} s (de eerste keer laadt Ollama het model; dat kan een minuut duren)`;
      }, 1000);
      fetch(trial.dataset.trial, { method: "POST", headers: { "X-Requested-With": "fetch" } })
        .then((r) => r.json())
        .then((r) => {
          clearInterval(tick);
          if (r.ok) {
            window.location.hash = "stap-4";
            window.location.reload();
          } else {
            result.className = "wizard-check is-todo";
            result.textContent = r.message;
            trial.disabled = false;
          }
        })
        .catch(() => { clearInterval(tick); result.textContent = "De proefvraag is niet gelukt."; trial.disabled = false; });
    });
  }
})();

(() => {
  "use strict";

  // Spec 020, B1-B5: the dropdown "Versie" in Instellingen; a beta shows the commits of a branch.
  const channel = document.getElementById("version-channel");
  const panel = document.getElementById("channel-beta");
  if (!channel || !panel) return;
  const release = document.getElementById("channel-release");
  const branchSelect = document.getElementById("beta-branch");
  const status = document.getElementById("beta-status");
  const list = document.getElementById("beta-commits");
  const install = document.getElementById("beta-install");
  const warning = document.getElementById("beta-warning");
  const branchField = document.getElementById("beta-branch-field");
  const ERROR = "Ophalen is niet gelukt. Controleer je internetverbinding en probeer het over een poosje opnieuw.";
  let loadedBranches = false;
  let request = 0;

  const resetChoice = () => { install.disabled = true; warning.hidden = true; install.hidden = false; };

  const showCommits = async () => {
    const mine = ++request;   // an older answer must not replace a newer choice
    list.replaceChildren();
    resetChoice();
    branchField.value = branchSelect.value;
    status.textContent = "Commits ophalen…";
    try {
      const response = await fetch(`${panel.dataset.commitsUrl}?branch=${encodeURIComponent(branchSelect.value)}`);
      const data = await response.json();
      if (mine !== request) return;
      if (!response.ok) { status.textContent = data.error || ERROR; return; }
      status.textContent = data.commits.length ? "" : "Deze branch heeft geen commits.";
      data.commits.forEach((commit) => {
        const item = document.createElement("li");
        const label = document.createElement("label");
        const radio = document.createElement("input");
        radio.type = "radio"; radio.name = "commit"; radio.value = commit.commit;
        radio.addEventListener("change", () => { resetChoice(); install.disabled = false; });
        const code = document.createElement("code");
        code.textContent = commit.short;
        const message = document.createElement("span");
        message.textContent = commit.message;
        const when = document.createElement("span");
        when.className = "muted";
        when.textContent = commit.installed ? `${commit.date} · geïnstalleerd` : commit.date;
        label.append(radio, code, message, when);
        item.append(label);
        list.append(item);
      });
    } catch (error) {
      if (mine === request) status.textContent = ERROR;
    }
  };

  const loadBranches = async () => {
    status.textContent = "Branches ophalen…";
    try {
      const response = await fetch(panel.dataset.branchesUrl);
      const data = await response.json();
      if (!response.ok) { status.textContent = data.error || ERROR; return; }
      data.branches.forEach((name) => branchSelect.append(new Option(name, name)));
      branchSelect.value = data.branches.includes(data.default) ? data.default : data.branches[0];
      loadedBranches = true;
      showCommits();
    } catch (error) {
      status.textContent = ERROR;
    }
  };

  channel.addEventListener("change", () => {
    const beta = channel.value === "beta";
    panel.hidden = !beta;
    release.hidden = beta;
    if (beta && !loadedBranches) loadBranches();
  });
  branchSelect.addEventListener("change", showCommits);
  install.addEventListener("click", () => { warning.hidden = false; install.hidden = true; });
  document.getElementById("beta-cancel").addEventListener("click", () => { warning.hidden = true; install.hidden = false; });
})();

// Spec 046, F9: the example labels in Instellingen › Kleuren voor ingediend follow the colour
// pickers at once; saving applies the colours everywhere.
(() => {
  const form = document.querySelector("[data-colour-preview]");
  if (!form) return;
  form.addEventListener("input", (event) => {
    const name = event.target.dataset && event.target.dataset.var;
    if (name) form.style.setProperty(name, event.target.value);
  });
})();

// Spec 058, F12, F14: a pencil (or "Nieuwe notitie") opens the side panel to write a note; saved,
// the panel closes and the card on the student page shows the new note. Esc and × close it as
// every side panel does.
(() => {
  const panel = document.getElementById("feedback-panel");
  if (!panel) return;
  const body = panel.querySelector(".side-panel-body");
  const focus = () => body.querySelector("textarea")?.focus();
  const show = (html) => { body.innerHTML = html; focus(); };
  document.addEventListener("click", (event) => {
    const link = event.target.closest("[data-note-panel]");
    if (!link) return;
    event.preventDefault();
    panel.querySelector("h2").textContent = "Nieuwe notitie";
    body.textContent = "Laden…";
    panel.hidden = false;
    fetch(link.dataset.notePanel, { headers: { "X-Requested-With": "fetch" } })
      .then((response) => (response.ok ? response.text() : Promise.reject(response.status)))
      .then(show)
      .catch(() => { location.href = link.href; });
  });
  document.addEventListener("submit", (event) => {
    const form = event.target.closest("[data-note-panel-form]");
    if (!form) return;
    event.preventDefault();
    fetch(form.action, { method: "POST", body: new FormData(form), headers: { "X-Requested-With": "fetch" } })
      .then((response) => {
        if (response.status === 400) return response.text().then(show);
        if (!response.ok) return Promise.reject(response.status);
        panel.hidden = true;
        body.replaceChildren();
        const card = document.querySelector("[data-notes-card]");
        if (!card) return undefined;
        return fetch(card.dataset.notesCard, { headers: { "X-Requested-With": "fetch" } })
          .then((r) => (r.ok ? r.text() : Promise.reject(r.status)))
          .then((html) => { card.outerHTML = html; });
      })
      .catch(() => {
        const message = Object.assign(document.createElement("p"), {
          className: "panel-message", role: "alert", textContent: "Opslaan is niet gelukt; probeer het opnieuw." });
        form.prepend(message);
      });
  });
})();

// Spec 058, F15: in the export panel, count the notes in the chosen period again when a date
// changes; without notes in the period the tick is not shown. The warning follows the tick.
(() => {
  const update = (form) => {
    const label = form.querySelector("[data-note-days]");
    if (!label) return;
    const from = form.elements.van?.value || "";
    const to = form.elements.tot?.value || "";
    const count = label.dataset.noteDays.split(",").filter((day) => day && day >= from && day <= to).length;
    label.querySelector("[data-note-count]").textContent = count;
    label.hidden = count === 0;
    const warning = form.querySelector("[data-notes-warning]");
    if (warning) warning.hidden = count === 0 || !form.elements.notities.checked;
  };
  const handle = (event) => {
    const form = event.target.closest("[data-export-form]");
    if (form && (event.target.type === "date" || event.target.name === "notities")) update(form);
  };
  document.addEventListener("input", handle);
  document.addEventListener("change", handle);
})();

// Spec 058, F4: choosing at Over shows the notes about it at once, below the new note; what is
// typed stays, because only the list is swapped.
(() => {
  const select = document.getElementById("note-subject");
  const list = document.getElementById("note-list");
  if (!select || !list) return;
  select.addEventListener("change", () => {
    const url = new URL(select.dataset.noteList, location.href);
    if (select.value) url.searchParams.set("over", select.value);
    fetch(url + (url.search ? "&" : "?") + "deel=lijst", { headers: { "X-Requested-With": "fetch" } })
      .then((response) => response.ok ? response.text() : Promise.reject(response.status))
      .then((html) => {
        list.innerHTML = html;
        history.replaceState(null, "", url);
      })
      .catch(() => { location.href = url; });
  });
})();

(() => {
  "use strict";

  // Spec 054, F1-F4: Exporteren in the side panel. The panel shows the progress while it is open;
  // the button next to Bewerken shows it too ("Exporteren · 14 van 40"). A finished export started
  // from this page is downloaded once; closing the panel removes the temporary zip.
  const button = document.querySelector("[data-export-button]");
  const panel = document.getElementById("feedback-panel");
  const body = document.getElementById("feedback-panel-body");
  if (!button || !panel || !body) return;
  const label = button.querySelector("span");
  const started = new Set();
  const student = Number(new URL(button.dataset.status, location.href).searchParams.get("student"));
  const exportPanel = () => (panel.hidden ? null : body.querySelector("[data-export-panel]"));
  // Spec 063: /events sends the state of the export (one at a time) with the panel of its student.
  live.on("export", (status) => {
    const mine = status.student_id === student;
    const running = mine && status.running;
    button.classList.toggle("is-busy", running);
    label.textContent = running
      ? (status.step === 2 && status.total ? `Exporteren · ${status.done} van ${status.total}` : "Exporteren…")
      : "Exporteren";
    const shown = exportPanel();
    if (shown && mine && status.panel_html
        && (running || shown.dataset.state !== status.state || shown.dataset.run !== status.run)) {
      body.innerHTML = status.panel_html;
    }
    if (mine && status.state === "done" && started.has(status.run)) {
      started.delete(status.run);
      window.location.href = button.dataset.download;
    }
  });
  document.addEventListener("submit", async (event) => {
    const form = event.target.closest("[data-export-form]");
    if (!form) return;
    event.preventDefault();
    form.querySelector("[type=submit]").disabled = true;
    try {
      body.innerHTML = await fetch(form.action, { method: "POST", body: new FormData(form),
                                                  headers: { "X-Requested-With": "fetch" } }).then((r) => r.text());
    } catch (error) {
      body.textContent = "Exporteren kon niet starten; probeer het opnieuw.";
      return;
    }
    const shown = body.querySelector("[data-export-panel]");
    if (shown && shown.dataset.run && shown.dataset.state !== "idle") started.add(shown.dataset.run);
  });
  document.addEventListener("click", (event) => {
    const stop = event.target.closest("[data-export-stop]");
    if (stop) {
      stop.disabled = true;
      fetch(stop.dataset.url, { method: "POST" });   // the new state comes through /events
    }
  });
  const discard = () => {
    if (body.querySelector("[data-export-done]")) fetch(button.dataset.discard, { method: "POST" });
  };
  document.addEventListener("click", (event) => { if (event.target.closest("[data-close-panel]")) discard(); }, true);
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") discard(); }, true);
  document.addEventListener("input", (event) => {
    const number = event.target.closest("[data-export-number]");
    const name = body.querySelector("[data-export-name]");
    if (!number || !name) return;
    const value = number.value.trim();
    name.textContent = name.dataset.exportName.replace(" - studentnummer - ", ` - ${value || "studentnummer"} - `);
  });
})();

(() => {
  "use strict";

  // Spec 055, F2-F4a: the tabs on the left of the evaluation page. An evidence tab fetches its
  // content (the same as the side panel) the first time it opens; a mention in the explanation
  // opens the tab of that evidence instead of the side panel.
  const root = document.querySelector("[data-eval-tabs]");
  if (!root) return;
  const tabs = Array.from(root.querySelectorAll("[data-tab]"));
  const show = (name) => {
    const tab = tabs.find((t) => t.dataset.tab === name);
    if (!tab) return false;
    tabs.forEach((t) => {
      const active = t === tab;
      t.classList.toggle("is-active", active);
      t.setAttribute("aria-selected", active ? "true" : "false");
    });
    root.querySelectorAll("[data-tab-panel]").forEach((panel) => {
      const active = panel.dataset.tabPanel === name;
      if (!active) panel.querySelectorAll("video").forEach((video) => video.pause());
      panel.hidden = !active;
    });
    const panel = root.querySelector(`[data-tab-panel="${CSS.escape(name)}"]`);
    if (tab.dataset.src && panel && !panel.dataset.loaded) {
      panel.dataset.loaded = "1";
      fetch(tab.dataset.src, { headers: { "X-Requested-With": "fetch" } })
        .then((response) => (response.ok ? response.text() : Promise.reject(response.status)))
        .then((html) => { panel.innerHTML = html; })
        .catch(() => { delete panel.dataset.loaded; panel.innerHTML = '<p class="muted">Dit kon niet worden geladen.</p>'; });
    }
    return true;
  };
  root.addEventListener("click", (event) => {
    const tab = event.target.closest("[data-tab]");
    if (tab) show(tab.dataset.tab);
  });
  // Capture phase: before the side panel handler (spec 035) sees the click.
  document.addEventListener("click", (event) => {
    const link = event.target.closest('[data-tab-panel="uitleg"] a.evidence-mention');
    if (!link) return;
    const tab = tabs.find((t) => t.dataset.src === link.getAttribute("href"));
    if (!tab) return;
    event.preventDefault();
    event.stopPropagation();
    show(tab.dataset.tab);
    root.scrollIntoView({ block: "start", behavior: "smooth" });
  }, true);
  // Back from an action of the AI advice (address ends in #ai-advies): that tab is open.
  if (window.location.hash === "#ai-advies") show("ai-advies");
})();

(() => {
  "use strict";

  // Spec 055, F8, F9: the own assessment. The draft is kept while typing, and Kopiëren puts a
  // comment on the clipboard. (F5: the LEF text of the chosen level is shown by CSS.)
  const form = document.querySelector("[data-review-draft]");
  if (!form) return;
  const status = form.querySelector("[data-draft-status]");
  let timer = null;
  let sending = Promise.resolve();
  const save = () => {
    timer = null;
    const body = new URLSearchParams(new FormData(form));
    status.textContent = "Bewaren…";
    sending = sending.then(() => fetch(form.action, { method: "POST", body, headers: { "X-Requested-With": "fetch" } })
      .then((response) => { status.textContent = response.ok ? "Concept bewaard" : "Bewaren is niet gelukt"; })
      .catch(() => { status.textContent = "Bewaren is niet gelukt"; }));
  };
  const later = () => {
    status.textContent = "";
    clearTimeout(timer);
    timer = setTimeout(save, 600);
  };
  form.addEventListener("input", later);
  form.addEventListener("change", later);
  form.addEventListener("submit", (event) => { event.preventDefault(); clearTimeout(timer); save(); });
  // Leaving the page right after typing: send what is still waiting.
  window.addEventListener("pagehide", () => {
    if (timer === null) return;
    clearTimeout(timer);
    navigator.sendBeacon(form.action, new URLSearchParams(new FormData(form)));
  });
  form.addEventListener("click", (event) => {
    const button = event.target.closest("[data-copy-field]");
    if (!button) return;
    const field = document.getElementById(button.dataset.copyField);
    const done = button.parentElement.querySelector("[data-copy-done]");
    const shown = () => { done.hidden = false; setTimeout(() => { done.hidden = true; }, 1500); };
    const fallback = () => { field.select(); try { document.execCommand("copy"); shown(); } catch (e) { /* nothing */ } };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(field.value).then(shown, fallback);
    else fallback();
  });

  // Spec 073, 074: send the draft to Portflow. Each action (concept, bewerken, indienen) first shows a
  // summary with the question whether you are sure (spec 074, F2-F5); fields that already have something
  // in Portflow are only overwritten when ticked (F4). Built with textContent: texts come from Portflow.
  const box = form.querySelector("[data-send-portflow]");
  if (!box) return;
  const result = box.querySelector("[data-send-result]");
  const sentAt = box.querySelector("[data-sent-at]");
  const submittedAt = box.querySelector("[data-submitted-at]");
  const actionButtons = [...box.querySelectorAll("[data-action]")];
  let submitted = !submittedAt.hidden;   // F6: after submitting, the three actions stay off
  const openButton = box.querySelector("[data-open-button]");
  const el = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };
  // F1: the i icon shows its explanation on hover and focus (CSS) and toggles on a click or tap.
  box.querySelectorAll("[data-info-tip]").forEach((tip) => {
    const toggle = tip.querySelector("button");
    toggle.addEventListener("click", () => {
      const open = !tip.classList.contains("is-open");
      box.querySelectorAll("[data-info-tip].is-open").forEach((t) => { t.classList.remove("is-open"); t.querySelector("button").setAttribute("aria-expanded", "false"); });
      tip.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", String(open));
    });
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") box.querySelectorAll("[data-info-tip].is-open").forEach((t) => t.classList.remove("is-open"));
  });
  // F7, F11: with the login browser kept open, Open in Portflow shows the review there;
  // otherwise (and when that fails) Portflow in Canvas, in a new tab.
  const canvasLink = (href) => {
    const a = el("a", "Open in Portflow (via Canvas)", "button button-secondary");
    a.href = href; a.target = "_blank"; a.rel = "noopener"; a.dataset.newTab = "";
    return a;
  };
  const show = (paragraphs, error, link) => {
    result.replaceChildren(...paragraphs.filter(Boolean).map((text) => el("p", text)));
    if (link && !box.dataset.openReview) { const p = el("p"); p.append(canvasLink(link)); result.append(p); }
    result.classList.toggle("is-error", Boolean(error));
    result.hidden = false;
  };
  const opened = (answer, prefix) => {   // the answer of the login browser (F8, F11)
    if (answer.status === "geopend" || answer.status === "bezig") {
      show([...prefix, answer.message], false);
    } else {
      show([...prefix, answer.status === "fout" ? `De evaluatie kon niet worden geopend: ${answer.message}` : ""], answer.status === "fout");
      const p = el("p"); p.append(canvasLink(box.dataset.canvas)); result.append(p);
    }
  };
  const busy = (on, text) => {
    actionButtons.forEach((b) => {
      if (on) b.disabled = true;
      else { b.disabled = submitted; b.textContent = b.dataset.label || b.textContent; }
    });
    if (openButton) openButton.disabled = on;
    if (on) result.hidden = true;
    if (on && text) show([text], false);
  };
  actionButtons.forEach((b) => { b.dataset.label = b.textContent; });
  if (openButton) {
    openButton.addEventListener("click", () => {
      busy(true, "Bezig met openen in Portflow…");
      fetch(box.dataset.openReview, { method: "POST", headers: { "X-Requested-With": "fetch" } })
        .then((response) => (response.ok ? response.json() : { status: "fout", message: "het dashboard gaf een fout." }))
        .catch(() => ({ status: "fout", message: "het dashboard reageert niet." }))
        .then((answer) => { busy(false); opened(answer, []); });
    });
  }
  // F9 (spec 073): links to Portflow always open in a new tab, also where target="_blank" alone is not followed.
  box.addEventListener("click", (event) => {
    const link = event.target.closest("a[data-new-tab]");
    if (!link) return;
    event.preventDefault();
    if (link.getAttribute("aria-disabled") !== "true") window.open(link.href, "_blank", "noopener");
  });

  const SENT = "Staat als concept in Portflow.";
  const CONFIRM = {
    concept: { send: "Versturen als concept", style: "button-primary", busy: "Bezig met versturen…" },
    bewerken: { send: "Versturen en bewerken", style: "button-primary", busy: "Bezig met versturen en openen…" },
    indienen: { send: "Definitief indienen", style: "button-danger", busy: "Bezig met versturen en indienen…" },
  };
  const markSent = (answer) => {
    if (!answer.sent_at) return;
    sentAt.querySelector("[data-sent-text]").textContent = answer.sent_at;
    sentAt.hidden = false;
  };
  const handle = (answer, action) => {
    busy(false);
    const remarks = answer.remarks || [];
    const kept = answer.kept && answer.kept.length ? `Niet overschreven: ${answer.kept.join(", ")}.` : "";
    if (answer.status === "ingediend") {   // F6
      show([`Ingediend in Portflow, als ${answer.role}.`, kept, ...remarks, "Het dashboard haalt de gegevens van de student opnieuw op."], false);
      submittedAt.querySelector("[data-submitted-text]").textContent = answer.submitted_at;
      submittedAt.hidden = false; sentAt.hidden = true;
      submitted = true;
      actionButtons.forEach((b) => { b.disabled = true; });
    } else if (answer.status === "niet_ingediend") {
      markSent(answer);
      show([answer.message, answer.sent_at ? "Het concept staat wel in Portflow; maak het af met Bewerken in Portflow." : "",
        kept, ...remarks], true, answer.link);
    } else if (answer.status === "verstuurd") {
      markSent(answer);
      const lines = [SENT, kept, ...remarks];
      if (action === "bewerken" && answer.open && answer.open.status === "fout") {   // F11
        opened(answer.open, ["Staat als concept in Portflow, maar de evaluatie kon niet worden geopend.", kept, ...remarks]);
      } else if (action === "bewerken" && answer.open) {
        opened(answer.open, lines);
      } else {
        show(lines, false, action === "bewerken" ? answer.link : null);   // F5: with the setting off, via Canvas
      }
    } else if (answer.status === "niets") {
      show(["Niets verstuurd: je koos niets om te overschrijven.", ...remarks], true);
    } else {
      show([answer.message || "Versturen is niet gelukt. Je concept staat er nog.", ...remarks], true);
    }
  };
  const post = (action, overwrite) => {
    clearTimeout(timer); timer = null;   // what is on the screen goes along and is kept
    const body = new URLSearchParams(new FormData(form));
    body.append("bevestigd", "1"); body.append("actie", action);
    overwrite.forEach((key) => body.append("overschrijven", key));
    busy(true, CONFIRM[action].busy);
    return sending.then(() => fetch(box.dataset.sendPortflow, { method: "POST", body, headers: { "X-Requested-With": "fetch" } }))
      .then((response) => (response.ok ? response.json() : { status: "fout", message: "Versturen is niet gelukt. Je concept staat er nog." }))
      .catch(() => ({ status: "fout", message: "Versturen is niet gelukt: het dashboard reageert niet. Je concept staat er nog." }))
      .then((answer) => handle(answer, action));
  };

  // F2-F5: the summary, the same for each action.
  const dialog = box.querySelector("[data-send-summary]");
  const summaryTitle = dialog.querySelector("[data-summary-title]");
  const summaryBody = dialog.querySelector("[data-summary-body]");
  const summaryConfirm = dialog.querySelector("[data-summary-confirm]");
  const summarySend = dialog.querySelector("[data-summary-send]");
  let chosenAction = null;
  // Trusted markup of our own: a speech bubble with lines (a comment) and an empty, dashed one (none).
  const BUBBLE = '<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><path d="M3.5 4.8c0-.7.6-1.3 1.3-1.3h10.4c.7 0 1.3.6 1.3 1.3v7.4c0 .7-.6 1.3-1.3 1.3H8.4L5 16.4v-2.9h-.2c-.7 0-1.3-.6-1.3-1.3z" fill="currentColor" fill-opacity=".16" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/><path d="M6.8 7.2h6.4M6.8 9.9h4.2" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>';
  const EMPTY = '<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><path d="M3.5 4.8c0-.7.6-1.3 1.3-1.3h10.4c.7 0 1.3.6 1.3 1.3v7.4c0 .7-.6 1.3-1.3 1.3H8.4L5 16.4v-2.9h-.2c-.7 0-1.3-.6-1.3-1.3z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" stroke-dasharray="2.4 2"/></svg>';
  const textIcon = (has, warn) => {
    const label = has ? "Toelichting ingevuld" : "Geen toelichting";
    const icon = el("span", undefined, `text-icon ${has ? "has-text" : "no-text"}${warn ? " is-warning" : ""}`);
    icon.innerHTML = has ? BUBBLE : EMPTY;
    icon.setAttribute("role", "img"); icon.setAttribute("aria-label", label); icon.title = label;
    if (warn) icon.append(el("span", "⚠", "send-warn-mark"));
    return icon;
  };
  const overwriteBox = (key) => {
    const label = el("label", undefined, "send-overwrite");
    const tick = el("input"); tick.type = "checkbox"; tick.value = key; tick.dataset.overwrite = "";
    label.append(tick, el("span", "Overschrijven"));
    return label;
  };
  const portflowCell = (level, hasText, inPortflow) => {
    const cell = el("td");
    if (!inPortflow) { cell.append(el("span", "niet in dit verzoek", "muted")); return cell; }
    if (level === null && !hasText) { cell.append(el("span", "leeg", "muted")); return cell; }
    if (level !== null) cell.append(el("span", String(level), "send-level"));
    cell.append(textIcon(hasText, false));
    return cell;
  };
  const renderSummary = (answer, button) => {
    const action = button.dataset.action;
    const notes = el("div", undefined, `send-notes${answer.complete ? " is-ok" : " is-warning"}`);
    answer.notes.forEach((note) => notes.append(el("p", `${answer.complete ? "✓" : "⚠"} ${note}`)));
    const table = el("table", undefined, "send-summary-table");
    const head = el("tr");
    ["Vaardigheid", "Student vraagt", "Jouw niveau", "Toelichting", "In Portflow nu"].forEach((t) => head.append(el("th", t)));
    const thead = el("thead"); thead.append(head);
    const tbody = el("tbody");
    const general = el("tr", undefined, "send-general");
    const g = answer.general;
    const gName = el("td"); gName.colSpan = 3; gName.append(el("strong", "Algemene toelichting"));
    const gText = el("td"); gText.append(textIcon(g.has_text, false));
    const gPortflow = el("td");
    gPortflow.append(g.portflow_text ? textIcon(true, false) : el("span", "leeg", "muted"));
    if (g.conflict) gPortflow.append(overwriteBox("algemeen"));
    general.append(gName, gText, gPortflow);
    tbody.append(general);
    answer.rows.forEach((row) => {
      const tr = el("tr");
      const name = el("td");
      name.append(el("span", row.code, `skill-code skill-${row.category}`), document.createTextNode(` ${row.name}`));
      const claimed = el("td", row.claimed === null ? "–" : String(row.claimed));
      const level = el("td");
      if (row.level === null) level.append(el("span", "⚠ Geen niveau gekozen", "send-warning"));
      else level.append(el("span", String(row.level), "send-level"));
      const text = el("td"); text.append(textIcon(row.has_text, !row.has_text));
      const portflow = portflowCell(row.portflow_level, row.portflow_text, row.in_portflow);
      if (row.conflict) portflow.append(overwriteBox(row.code));
      tr.append(name, claimed, level, text, portflow);
      tbody.append(tr);
    });
    table.append(thead, tbody);
    const parts = [notes, table];
    (answer.remarks || []).forEach((remark) => parts.push(el("p", remark, "muted")));
    if ([...table.querySelectorAll("input[data-overwrite]")].length) {
      parts.push(el("p", "In Portflow staat al iets bij de velden met “Overschrijven”. Vink aan wat je wilt vervangen; de rest blijft zoals het is.", "muted"));
    }
    if (!answer.can_send) parts.push(el("p", "Er is nog niets ingevuld om te versturen.", "send-warning"));
    summaryBody.replaceChildren(...parts);
    // F5: the question, with what is going to happen; F6: final, and with which role.
    summaryTitle.textContent = button.dataset.label;
    const confirm = [el("p", `Weet je het zeker? ${button.dataset.about}`)];
    if (action === "indienen") {
      confirm.push(el("p", "Na indienen kun je de beoordeling niet meer aanpassen, en ziet de student hem.", "send-warning"));
      if (answer.role) confirm.push(el("p", `Je dient in als ${answer.role.label}.`));
    } else {
      confirm.push(el("p", "Heb de beoordeling niet tegelijk open in een ander Portflow-venster.", "muted"));
    }
    summaryConfirm.replaceChildren(...confirm);
    summarySend.textContent = CONFIRM[action].send;
    summarySend.className = `button ${CONFIRM[action].style}`;
    summarySend.disabled = !answer.can_send;
    chosenAction = action;
  };
  actionButtons.forEach((button) => button.addEventListener("click", () => {
    clearTimeout(timer); timer = null;
    busy(true); button.textContent = "Bezig met ophalen uit Portflow…";
    const body = new URLSearchParams(new FormData(form));
    sending.then(() => fetch(box.dataset.summary, { method: "POST", body, headers: { "X-Requested-With": "fetch" } }))
      .then((response) => (response.ok ? response.json() : { status: "fout", message: "Ophalen uit Portflow is niet gelukt." }))
      .catch(() => ({ status: "fout", message: "Ophalen is niet gelukt: het dashboard reageert niet." }))
      .then((answer) => {
        busy(false);
        if (answer.status !== "samenvatting") { show([answer.message || "Ophalen uit Portflow is niet gelukt."], true); return; }
        renderSummary(answer, button);
        if (dialog.showModal) dialog.showModal(); else dialog.setAttribute("open", "");
      });
  }));
  const closeDialog = () => { if (dialog.open) dialog.close(); };
  dialog.querySelectorAll("[data-summary-back]").forEach((b) => b.addEventListener("click", closeDialog));
  summarySend.addEventListener("click", () => {
    const chosen = [...summaryBody.querySelectorAll("input[data-overwrite]:checked")].map((input) => input.value);
    closeDialog();
    if (chosenAction) post(chosenAction, chosen);
  });
})();

(() => {
  "use strict";

  // Spec 056, F6: hovering over (or focusing) the name of a student in the table on Overzicht shows only
  // that student's dots in the beeswarm in colour. The chart can be replaced by a live update, so look it up each time.
  const nameOf = (target) => target.closest?.("#student-table tr[data-student-id] .col-student");
  const show = (id) => {
    const chart = document.querySelector("svg.swarm");
    if (!chart) return;
    chart.classList.toggle("is-focus", id !== null);
    chart.querySelectorAll(".swarm-dot").forEach((dot) => dot.classList.toggle("is-on", dot.dataset.student === id));
  };
  const enter = (event) => {
    const cell = nameOf(event.target);
    if (cell) show(cell.closest("tr").dataset.studentId);
  };
  const leave = (event) => {
    const cell = nameOf(event.target);
    if (cell && !cell.contains(event.relatedTarget)) show(null);
  };
  document.addEventListener("mouseover", enter);
  document.addEventListener("mouseout", leave);
  document.addEventListener("focusin", enter);
  document.addEventListener("focusout", leave);
})();

(() => {
  "use strict";

  // Spec 066, F4: Overzicht without the table keeps its filters; they work as above the table
  // (submit on change, no empty filters in the address, fold them away).
  const card = document.querySelector(".overview-filters");
  if (!card) return;
  // Spec 068, F5: with the detailed table on the page, its script already handles these filters.
  if (document.getElementById("student-table")) { card.querySelectorAll(".js-hide").forEach((el) => { el.hidden = true; }); return; }
  card.querySelectorAll(".js-hide").forEach((el) => { el.hidden = true; });
  const filters = document.getElementById("table-filters");
  filters?.addEventListener("change", (event) => {
    if (event.target.matches("select, input[type=checkbox]")) filters.submit();
  });
  filters?.addEventListener("submit", () => {
    filters.querySelectorAll("select, input").forEach((el) => {
      if ((!el.value && el.tagName === "SELECT") || (el.type === "checkbox" && !el.checked)) el.disabled = true;
    });
  });
  const foldForm = document.getElementById("filters-fold");
  const foldButton = document.querySelector(".filters-toggle");
  foldButton?.addEventListener("click", (event) => {
    event.preventDefault();
    const main = document.querySelector("main.content");
    const compact = !main.classList.contains("filters-compact");
    main.classList.toggle("filters-compact", compact);
    foldButton.setAttribute("aria-expanded", String(!compact));
    foldButton.value = compact ? "uitgebreid" : "compact";
    const data = new FormData(foldForm);
    data.set("stand", compact ? "compact" : "uitgebreid");
    fetch(foldForm.action, { method: "POST", body: data, headers: { "X-Requested-With": "fetch" } });
  });
})();

// Aanwezigheid (spec 071) ---------------------------------------------------------------------------

(() => {
  "use strict";
  document.documentElement.classList.add("js");   // the parts of these pages that need JavaScript (.att-js)
  const asFetch = { "X-Requested-With": "fetch" };

  // Choosing the students of a meeting (F9c): the form with tick boxes of the server in a popup, with
  // the chosen students on the right. `start` are the ids ticked at the beginning (a new meeting);
  // `done(ids, names)` gets the choice; without it the form is sent (an existing meeting).
  async function pickStudents(url, start, done, cancelled) {
    const response = await fetch(url, { headers: asFetch });
    if (!response.ok) throw new Error(String(response.status));
    const dialog = document.createElement("dialog");
    dialog.className = "att-dialog";
    dialog.setAttribute("aria-label", "Studenten kiezen");
    dialog.innerHTML = await response.text();
    document.body.append(dialog);
    const form = dialog.querySelector("form");
    const find = (name) => form.querySelector(`[data-pick-${name}]`);
    const rows = Array.from(form.querySelectorAll("[data-pick-student]")).map((row) => {
      const box = row.querySelector("input");
      if (start) box.checked = start.includes(box.value);
      return { row, box, name: row.querySelector("span").textContent, was: box.dataset.was, before: box.checked };
    });
    const byName = [...rows].sort((a, b) => a.name.localeCompare(b.name, "nl"));
    const anyBefore = rows.some((r) => r.before);
    const make = (tag, props, ...children) => {
      const el = Object.assign(document.createElement(tag), props);
      el.append(...children);
      return el;
    };
    const set = (r, on) => { r.box.checked = on; refresh(); };

    function refresh() {
      form.querySelectorAll("[data-pick-block]").forEach((block) => {
        const all = Array.from(block.querySelectorAll("[data-pick-student]:not([hidden]) input"));
        const on = all.filter((box) => box.checked).length;
        const head = block.querySelector("[data-pick-all]");
        head.checked = all.length > 0 && on === all.length;
        head.indeterminate = on > 0 && on < all.length;
        block.querySelector("[data-pick-count]").textContent = on ? `${on} van ${all.length}` : all.length;
        block.hidden = all.length === 0;
      });
      const chosen = byName.filter((r) => r.box.checked);
      const gone = byName.filter((r) => r.before && !r.box.checked);
      find("total").textContent = chosen.length;
      find("clear").hidden = chosen.length === 0;
      const list = find("chosen");
      list.replaceChildren();
      if (gone.length) {   // on top, so that a mistake is put back at once
        list.append(make("div", { className: "att-pick-off" }, make("b", { textContent: `Losgekoppeld ${gone.length}` }),
          ...gone.map((r) => make("div", { className: "att-pick-row" }, make("span", { textContent: r.name }),
            make("span", { className: "muted", textContent: r.was ? `was ${r.was}` : "" }),
            make("button", { type: "button", className: "link-button", textContent: "Terugzetten", onclick: () => set(r, true) })))));
      }
      chosen.forEach((r) => list.append(make("div", { className: "att-pick-row" }, make("span", { textContent: r.name }),
        ...(anyBefore && !r.before ? [make("span", { className: "tag", textContent: "nieuw" })] : []),
        make("button", { type: "button", className: "att-pick-x", textContent: "×", title: "Loskoppelen", ariaLabel: `${r.name} loskoppelen`, onclick: () => set(r, false) }))));
      if (!chosen.length) list.append(make("p", { className: "muted att-pick-none", textContent: "Vink links studenten aan, of zoek een naam en druk op Enter." }));
      const lost = gone.filter((r) => r.was).length;
      find("note").textContent = lost ? `Van ${lost === 1 ? "1 student" : `${lost} studenten`} vervalt de ingevulde status.` : "";
      const ok = find("ok");
      ok.textContent = `${done ? "Klaar" : "Opslaan"} (${chosen.length})`;
      ok.disabled = chosen.length === 0;
    }
    function filter() {
      const text = find("search").value.trim().toLowerCase();
      const group = find("group").value;
      rows.forEach(({ row }) => {
        row.hidden = !(row.dataset.search.includes(text) && (!group || row.dataset.groups.split(" ").includes(group)));
      });
      find("nobody").hidden = rows.some(({ row }) => !row.hidden);
      refresh();
    }
    const close = () => { dialog.close(); dialog.remove(); };
    const cancel = () => { close(); if (cancelled) cancelled(); };
    find("search").addEventListener("input", filter);
    find("group").addEventListener("change", filter);
    find("clear").addEventListener("click", () => { rows.forEach((r) => { r.box.checked = false; }); refresh(); });
    find("search").addEventListener("keydown", (event) => {
      if (event.key !== "Enter") return;
      event.preventDefault();
      const first = event.target.value.trim() && rows.find((r) => !r.row.hidden && !r.box.checked);
      if (first) { first.box.checked = true; event.target.value = ""; filter(); }
    });
    form.addEventListener("change", (event) => {
      if (event.target.matches("[data-pick-all]")) {
        event.target.closest("[data-pick-block]").querySelectorAll("[data-pick-student]:not([hidden]) input")
          .forEach((box) => { box.checked = event.target.checked; });
      }
      if (event.target.type === "checkbox") refresh();
    });
    form.addEventListener("click", (event) => {
      if (event.target.closest("[data-pick-cancel]")) { event.preventDefault(); cancel(); }
    });
    dialog.addEventListener("click", (event) => { if (event.target === dialog) cancel(); });   // next to the popup
    dialog.addEventListener("cancel", (event) => { event.preventDefault(); cancel(); });
    dialog.addEventListener("keydown", (event) => event.stopPropagation());   // Escape closes only the popup
    form.addEventListener("submit", (event) => {
      if (!done) return;
      event.preventDefault();
      const chosen = byName.filter((r) => r.box.checked);
      close();
      done(chosen.map((r) => r.box.value), new Map(byName.map((r) => [r.box.value, r.name])));
    });
    filter();
    dialog.showModal();
    find("search").focus();
  }

  // The form for a new meeting (F9-F9d), in the side panel or on its own page.
  function newMeeting(form) {
    const group = form.elements.groep;
    const name = form.elements.naam;
    const hand = group.querySelector("[data-hand]");
    const option = () => group.selectedOptions[0];
    const baseIds = () => option().dataset.ids.split(",").filter(Boolean);
    let own = name.value !== option().dataset.name;   // a name the user typed stays (F9a)
    let names = new Map();
    let ids = form.elements.studenten.value ? form.elements.studenten.value.split(",") : baseIds();
    let previous = group.value;
    hand.hidden = false;
    hand.disabled = false;
    const show = () => {
      const base = baseIds();
      const added = ids.filter((id) => !base.includes(id)).length;
      const removed = base.filter((id) => !ids.includes(id)).length;
      const manual = option() === hand;
      const changed = !manual && (added || removed);
      const note = changed ? ` (${[added && `${added} toegevoegd`, removed && `${removed} losgekoppeld`].filter(Boolean).join(", ")})` : "";
      form.querySelector("[data-picked]").hidden = false;
      form.querySelector("[data-picked] span").textContent = `${ids.length} student${ids.length === 1 ? "" : "en"}${note}`;
      form.elements.studenten.value = manual || changed ? ids.join(",") : "";
      const chips = form.querySelector("[data-names]");
      chips.hidden = !((manual || changed) && ids.length && ids.length <= 14 && names.size);
      chips.replaceChildren(...(chips.hidden ? [] : ids.map((id) => {
        const chip = document.createElement("span");
        const drop = Object.assign(document.createElement("button"), { type: "button", textContent: "×", ariaLabel: `${names.get(id)} loskoppelen` });
        drop.addEventListener("click", () => { ids = ids.filter((other) => other !== id); show(); });
        chip.append(names.get(id), drop);
        return chip;
      })));
      form.querySelector("[type=submit]").disabled = ids.length === 0;
      form.querySelectorAll("[data-begin]").forEach((button) => button.setAttribute("aria-pressed",
        String(button.dataset.begin === form.elements.begin.value && button.dataset.end === form.elements.eind.value)));
    };
    const pick = (start, undo) => pickStudents(form.dataset.picker, start, (chosen, all) => { ids = chosen; names = all; previous = group.value; show(); }, undo)
      .catch(() => { if (undo) undo(); });
    const rename = () => { if (!own) name.value = option().dataset.name; };
    group.addEventListener("change", () => {
      if (option() === hand) {
        rename();
        pick([], () => { group.value = previous; rename(); show(); });
        return;
      }
      previous = group.value;
      ids = baseIds();
      rename();
      show();
    });
    name.addEventListener("input", () => { own = name.value.trim() !== ""; });
    form.querySelector("[data-att-pick]").addEventListener("click", () => pick(ids));
    form.querySelector("[data-parts]").hidden = false;
    form.querySelector("[data-parts]").addEventListener("click", (event) => {
      const part = event.target.closest("[data-begin]");
      if (!part) return;
      form.elements.begin.value = part.dataset.begin;
      form.elements.eind.value = part.dataset.end;
      show();
    });
    form.addEventListener("change", (event) => { if (["begin", "eind"].includes(event.target.name)) show(); });
    show();
  }
  document.querySelectorAll("[data-att-form]").forEach(newMeeting);

  const panel = document.getElementById("feedback-panel");
  const openPanel = (html) => {
    const body = panel.querySelector(".side-panel-body");
    body.innerHTML = html;
    const form = body.querySelector("[data-att-form]");
    newMeeting(form);
    form.querySelector("[data-att-cancel]").addEventListener("click", (event) => { event.preventDefault(); panel.hidden = true; });
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      form.querySelector("[type=submit]").disabled = true;   // one click, one meeting
      fetch(form.action, { method: "POST", body: new FormData(form), headers: asFetch })
        .then(async (response) => {
          if (response.status === 201) location.href = (await response.json()).href;
          else if (response.status === 400) openPanel(await response.text());
          else throw new Error(String(response.status));
        })
        .catch(() => {
          form.prepend(Object.assign(document.createElement("p"), { className: "panel-message", role: "alert", textContent: "Maken is niet gelukt; probeer het opnieuw." }));
          form.querySelector("[type=submit]").disabled = false;
        });
    });
  };
  document.querySelector("[data-att-new]")?.addEventListener("click", (event) => {
    event.preventDefault();
    const link = event.currentTarget;
    panel.querySelector("h2").textContent = "Bijeenkomst toevoegen";
    panel.querySelector(".side-panel-body").textContent = "Laden…";
    panel.hidden = false;
    fetch(link.href, { headers: asFetch })
      .then((response) => (response.ok ? response.text() : Promise.reject(response.status)))
      .then((html) => { openPanel(html); panel.querySelector("select").focus(); })
      .catch(() => { location.href = link.href; });
  });

  // The page Aanwezigheid: choices apply at once, the newest meetings are in view (F4b), a meeting of
  // today goes when its end has passed (F7), highlighting (F8) and the tooltip (F6).
  const choices = document.getElementById("att-choices");
  if (choices) {
    Array.from(choices.elements).forEach((field) => field.addEventListener("change", () => choices.submit()));
    const scroll = document.getElementById("att-scroll");
    if (scroll) scroll.scrollLeft = scroll.scrollWidth;
    const clean = () => {
      const now = new Date();
      const two = (n) => String(n).padStart(2, "0");
      const moment = `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())} ${two(now.getHours())}:${two(now.getMinutes())}`;
      const section = document.querySelector(".att-today");
      section?.querySelectorAll("[data-until]").forEach((row) => { if (`${row.dataset.day} ${row.dataset.until}` <= moment) row.remove(); });
      if (section && !section.querySelector("[data-until]")) section.remove();
    };
    setInterval(clean, 20000);
    document.addEventListener("visibilitychange", clean);

    const card = document.getElementById("att-card");
    card.querySelectorAll("[data-highlight]").forEach((chip) => chip.addEventListener("click", () => {
      const on = chip.getAttribute("aria-pressed") !== "true";
      card.querySelectorAll("[data-highlight]").forEach((other) => other.setAttribute("aria-pressed", String(on && other === chip)));
      card.classList.toggle("is-highlighting", on);
      card.querySelectorAll(".att-cell").forEach((cell) => cell.classList.toggle("is-hit", on && cell.classList.contains(`st-${chip.dataset.highlight}`)));
    }));

    const tip = Object.assign(document.createElement("div"), { className: "att-tip", hidden: true });
    document.body.append(tip);
    card.addEventListener("mouseover", (event) => {
      const target = event.target.closest(".att-cell[title], .att-h[title], .att-cell[data-tip], .att-h[data-tip]");
      tip.hidden = !target;
      if (!target) return;
      if (target.title) {   // instead of the browser's own tooltip, which comes late
        target.dataset.tip = target.title;
        target.setAttribute("aria-label", target.title.replaceAll("\n", ", "));
        target.removeAttribute("title");
      }
      const [first, ...rest] = target.dataset.tip.split("\n");
      tip.replaceChildren(Object.assign(document.createElement("b"), { textContent: first }), `\n${rest.join("\n")}`);
      const box = target.getBoundingClientRect();
      tip.style.left = `${Math.max(8, Math.min(innerWidth - tip.offsetWidth - 10, box.left))}px`;
      tip.style.top = `${box.bottom + 8 + tip.offsetHeight > innerHeight ? box.top - tip.offsetHeight - 8 : box.bottom + 8}px`;
    });
    card.addEventListener("mouseleave", () => { tip.hidden = true; });
    scroll?.addEventListener("scroll", () => { tip.hidden = true; });
  }

  // The page of one meeting (F10-F15): every change is saved at once; the server answers with what is
  // stored (the minutes of Te laat come from there).
  const list = document.getElementById("att-list");
  if (!list) return;
  const rows = Array.from(list.querySelectorAll("[data-att-row]"));
  const saved = document.querySelector("[data-att-saved]");
  const report = (text, failed = false) => {
    saved.classList.toggle("is-failed", failed);
    saved.lastElementChild.textContent = text;
  };
  let waiting = 0;
  const queue = new Map();   // per student: changes go one after the other

  const draw = (row) => {
    const status = row.dataset.status;
    row.querySelectorAll("[data-set]").forEach((button) => {
      const on = button.dataset.set === status;
      button.className = on ? `is-chosen st-${status}` : "";
      button.setAttribute("aria-pressed", String(on));
    });
    row.querySelector("[data-minutes]").hidden = status !== "late";
    row.querySelector("[data-early]").hidden = status !== "present";
    row.querySelector(".att-note input").placeholder = { study: "Welke activiteit?", online: "Waarom online?" }[status] || "Toelichting";
  };
  const fill = (row, data) => {
    row.dataset.status = data.status;
    const minutes = row.querySelector("[data-minutes] input");
    if (document.activeElement !== minutes) minutes.value = data.minutes ?? "";
    const early = row.querySelector(".att-early");
    early.classList.toggle("is-on", data.left_early);
    early.setAttribute("aria-pressed", String(data.left_early));
    draw(row);
    count();
  };
  const count = () => {
    const show = list.dataset.show;
    const counts = {};
    let visible = 0;
    rows.forEach((row) => {
      const status = row.dataset.status || "empty";
      counts[status] = (counts[status] || 0) + 1;
      row.hidden = Boolean(show) && status !== show;
      if (!row.hidden) visible += 1;
    });
    list.querySelectorAll("[data-show-status]").forEach((chip) => {
      const key = chip.dataset.showStatus;
      chip.querySelector("b").textContent = key ? counts[key] || 0 : rows.length;
      chip.classList.toggle("is-on", key === show);
    });
    list.querySelectorAll(".att-people tbody").forEach((body) => { body.hidden = !body.querySelector("[data-att-row]:not([hidden])"); });
    list.querySelector("[data-att-rest]").hidden = !counts.empty;
    list.querySelector("[data-rest-count]").textContent = counts.empty || 0;
    const nobody = list.querySelector("[data-att-nobody]");
    nobody.hidden = visible > 0;
    nobody.textContent = show === "empty" ? "Iedereen is ingevuld." : "Geen studenten met deze status.";
  };
  const save = (row, values) => {
    waiting += 1;
    report("Opslaan…");
    const job = (queue.get(row) || Promise.resolve()).then(() => fetch(row.dataset.action, { method: "POST", body: new URLSearchParams(values), headers: asFetch }))
      .then(async (response) => {
        if (!response.ok && response.status !== 400) throw new Error(String(response.status));
        fill(row, await response.json());   // 400: a number of minutes that cannot be; show what is stored
        waiting -= 1;
        if (!response.ok) report("Vul een aantal minuten in van 1 tot en met 600.", true);
        else if (!waiting) report("Opgeslagen");
      })
      .catch(() => { waiting -= 1; report("Opslaan is niet gelukt. Laad de pagina opnieuw.", true); });
    queue.set(row, job);
  };
  let current = null;
  const choose = (row, scroll = true) => {
    current?.classList.remove("is-current");
    current = row;
    current?.classList.add("is-current");
    if (scroll) current?.scrollIntoView({ block: "nearest" });
  };
  const setStatus = (row, status) => {
    row.dataset.status = status;
    draw(row);   // at once; the numbers follow with the answer
    save(row, { status });
  };
  const next = (row, step) => {
    const shown = rows.filter((r) => !r.hidden || r === row);
    return shown[Math.min(shown.length - 1, Math.max(0, shown.indexOf(row) + step))];
  };

  list.addEventListener("submit", (event) => {
    const row = event.target.closest("[data-att-row]");
    if (!row) return;
    event.preventDefault();
    const button = event.submitter;
    if (button?.dataset.set) {
      choose(row, false);
      setStatus(row, row.dataset.status === button.dataset.set ? "" : button.dataset.set);
    } else if (button?.name === "eerder_weg") {
      save(row, { eerder_weg: button.classList.contains("is-on") ? "0" : "1" });
    } else {
      document.activeElement?.blur();   // Enter in a field: its change event saves
    }
  });
  list.addEventListener("change", (event) => {
    const row = event.target.closest("[data-att-row]");
    if (row && ["minuten", "toelichting"].includes(event.target.name)) save(row, { [event.target.name]: event.target.value });
    if (event.target.matches("[data-att-group]")) event.target.form.submit();
  });
  list.addEventListener("focusin", (event) => {
    const row = event.target.closest("[data-att-row]");
    if (row && event.target.matches("input")) choose(row, false);
  });
  list.addEventListener("click", (event) => {
    const step = event.target.closest("[data-step]");
    if (step) {
      const input = step.parentElement.querySelector("input");
      input.value = Math.min(600, Math.max(1, (Number.parseInt(input.value, 10) || 0) + Number(step.dataset.step)));
      save(step.closest("[data-att-row]"), { minuten: input.value });
    }
    const chip = event.target.closest("[data-show-status]");
    if (chip) {
      event.preventDefault();
      list.dataset.show = chip.dataset.showStatus;
      count();
    }
  });
  document.addEventListener("keydown", (event) => {   // F14
    if (event.metaKey || event.ctrlKey || event.altKey || event.target.closest("input, select, textarea, dialog, .side-panel")) return;
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const first = rows.find((row) => !row.hidden);
      choose(current && !current.hidden ? next(current, event.key === "ArrowDown" ? 1 : -1) : first);
      return;
    }
    if (!current) return;
    if (event.key === "Backspace") {
      event.preventDefault();
      if (current.dataset.status) setStatus(current, "");
      return;
    }
    const button = event.key.length === 1 && current.querySelector(`[data-key="${CSS.escape(event.key.toUpperCase())}"]`);
    if (!button) return;
    event.preventDefault();
    const row = current;
    choose(next(row, 1));
    if (row.dataset.status !== button.dataset.set) setStatus(row, button.dataset.set);
  });

  const details = document.querySelector("[data-att-meeting]");
  const saveDetails = () => {
    report("Opslaan…");
    fetch(details.action, { method: "POST", body: new FormData(details), headers: asFetch })
      .then(async (response) => {
        const data = await response.json();
        if (!response.ok) { report(data.error, true); return; }
        document.querySelector(".crumb-title").textContent = data.title;
        details.elements.naam.value = data.name;
        report("Opgeslagen");
      })
      .catch(() => report("Opslaan is niet gelukt. Laad de pagina opnieuw.", true));
  };
  details.addEventListener("change", saveDetails);
  details.addEventListener("submit", (event) => { event.preventDefault(); document.activeElement?.blur(); });
  document.querySelector("[data-att-students]").addEventListener("click", (event) => {
    event.preventDefault();
    const link = event.currentTarget;
    pickStudents(link.href, null, null).catch(() => { location.href = link.href; });
  });
  // From a box on Aanwezigheid (F6): that student is the current one.
  const target = document.getElementById(location.hash.slice(1));
  if (target?.matches("[data-att-row]")) { choose(target, false); target.scrollIntoView({ block: "center" }); }
})();

(() => {
  "use strict";

  // Spec 080, F7, F8: answer a feedback request, or complete it without an answer. Each only after a
  // confirmation that shows what the student gets. Built with textContent: texts are the user's own.
  const box = document.querySelector("[data-feedback-send]");
  if (!box) return;
  const form = box.closest("form");
  const dialog = box.querySelector("[data-feedback-dialog]");
  const title = dialog.querySelector("[data-dialog-title]");
  const body = dialog.querySelector("[data-dialog-body]");
  const confirm = dialog.querySelector("[data-dialog-confirm]");
  const result = box.querySelector("[data-send-result]");
  const buttons = [...box.querySelectorAll("[data-feedback-action]")];
  let action = null;
  const el = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };
  const parts = () => [...form.querySelectorAll("[data-answer-part]")]
    .map((field) => ({ label: field.dataset.answerPart, text: field.value.trim() }));
  const show = (text, error, link) => {
    result.replaceChildren(el("p", text));
    if (link) {
      const a = el("a", "Open in Portflow (via Canvas)", "button button-secondary");
      a.href = link; a.target = "_blank"; a.rel = "noopener";
      const p = el("p"); p.append(a); result.append(p);
    }
    result.classList.toggle("is-error", Boolean(error));
    result.hidden = false;
  };
  const open = (kind) => {
    action = kind;
    body.replaceChildren();
    if (kind === "versturen") {
      const filled = parts().filter((p) => p.text);
      if (!filled.length) { show("Je antwoord is nog leeg.", true); return; }
      title.textContent = "Antwoord versturen naar Portflow";
      body.append(el("p", `Dit krijgt ${box.dataset.student} te zien. Je antwoordt als ${box.dataset.role}.`));
      filled.forEach((p) => {
        body.append(el("h3", p.label, "feedback-dialog-part"));
        body.append(el("p", p.text, "feedback-text"));
      });
      body.append(el("p", "Je antwoord is meteen zichtbaar voor de student; er is geen concept in Portflow.", "feedback-dialog-warning"));
      confirm.textContent = "Versturen";
    } else {
      title.textContent = "Afronden zonder antwoord";
      body.append(el("p", "Het verzoek staat dan ook in Portflow als afgerond. De student krijgt geen antwoord."));
      body.append(el("p", "Wat je hier al schreef, blijft bewaard.", "muted"));
      confirm.textContent = "Afronden";
    }
    dialog.showModal();
  };
  buttons.forEach((b) => b.addEventListener("click", () => open(b.dataset.feedbackAction)));
  dialog.querySelectorAll("[data-dialog-back]").forEach((b) => b.addEventListener("click", () => dialog.close()));
  confirm.addEventListener("click", () => {
    const url = action === "versturen" ? box.dataset.feedbackSend : box.dataset.feedbackComplete;
    dialog.close();
    buttons.forEach((b) => { b.disabled = true; });
    show("Bezig…", false);
    fetch(url, { method: "POST", body: new URLSearchParams(new FormData(form)), headers: { "X-Requested-With": "fetch" } })
      .then((response) => (response.ok ? response.json() : { status: "fout", message: "Het dashboard gaf een fout." }))
      .catch(() => ({ status: "fout", message: "Het dashboard reageert niet." }))
      .then((answer) => {
        if (answer.status === "fout") {
          buttons.forEach((b) => { b.disabled = false; });
          show(answer.message, true, answer.link);
          return;
        }
        show(answer.message, false);
        setTimeout(() => location.reload(), 900);   // the page then shows the request as completed
      });
  });
})();

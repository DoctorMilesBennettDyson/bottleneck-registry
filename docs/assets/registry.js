// Renders the bottleneck table from window.REGISTRY_ENTRIES (built by build_registry.py).
// Zero dependencies. ~150 lines of vanilla JS.

(function () {
  "use strict";
  const entries = window.REGISTRY_ENTRIES || [];

  const $ = (id) => document.getElementById(id);
  const tbody = $("registry-body");
  const detail = $("entry-detail");
  const stats = $("stats");

  const fType = $("filter-type");
  const fStatus = $("filter-status");
  const fPrio = $("filter-priority");
  const fText = $("filter-text");

  // --- populate filter selects from data ----------------------------------
  function uniqueSorted(key) {
    return [...new Set(entries.map((e) => e[key]).filter(Boolean))].sort();
  }
  uniqueSorted("type").forEach((v) => fType.add(new Option(v, v)));
  uniqueSorted("status").forEach((v) => fStatus.add(new Option(v, v)));

  // --- stats panel --------------------------------------------------------
  function renderStats() {
    const total = entries.length;
    const byStatus = entries.reduce((acc, e) => {
      acc[e.status] = (acc[e.status] || 0) + 1;
      return acc;
    }, {});
    const byType = entries.reduce((acc, e) => {
      acc[e.type] = (acc[e.type] || 0) + 1;
      return acc;
    }, {});
    const high = entries.filter((e) => e.priority >= 4).length;

    stats.innerHTML = `
      <div class="stat-card"><span class="num">${total}</span><span class="lbl">bottlenecks</span></div>
      <div class="stat-card"><span class="num">${high}</span><span class="lbl">priority ≥ 4</span></div>
      <div class="stat-card"><span class="num">${byStatus.partial || 0}</span><span class="lbl">partial</span></div>
      <div class="stat-card"><span class="num">${byStatus.resolved || 0}</span><span class="lbl">resolved</span></div>
      <div class="stat-card"><span class="num">${byStatus.open || 0}</span><span class="lbl">fully open</span></div>
      <div class="stat-card"><span class="num">${Object.keys(byType).length}</span><span class="lbl">types</span></div>
    `;
  }

  // --- table render -------------------------------------------------------
  function applyFilters() {
    const typeV = fType.value;
    const statusV = fStatus.value;
    const prioV = parseInt(fPrio.value, 10) || 0;
    const textV = fText.value.trim().toLowerCase();
    return entries.filter((e) => {
      if (typeV && e.type !== typeV) return false;
      if (statusV && e.status !== statusV) return false;
      if (prioV && (e.priority || 0) < prioV) return false;
      if (textV) {
        const blob = [e.id, e.name, e.type, e.status,
          (e.blockers || []).join(" "),
          (e.known_solutions || []).map((s) => s.title || s).join(" "),
          e.body_html || ""].join(" ").toLowerCase();
        if (!blob.includes(textV)) return false;
      }
      return true;
    });
  }

  function renderTable() {
    const rows = applyFilters();
    tbody.innerHTML = rows.map((e) => `
      <tr data-id="${e.id}">
        <td class="b-id">${e.id}</td>
        <td>${escape(e.name)}</td>
        <td><span class="tag">${escape(e.type || "—")}</span></td>
        <td><span class="tag status-${e.status}">${escape(e.status || "—")}</span></td>
        <td><span class="prio-pill prio-${e.priority || 0}">${e.priority || "—"}</span></td>
        <td>${e.difficulty || "—"}</td>
        <td>${escape(e.estimated_unlock_value || "")}</td>
      </tr>
    `).join("") || `<tr><td colspan="7" class="muted">No entries match these filters.</td></tr>`;

    [...tbody.querySelectorAll("tr[data-id]")].forEach((tr) => {
      tr.addEventListener("click", () => showDetail(tr.dataset.id));
    });
  }

  // --- detail panel -------------------------------------------------------
  function showDetail(id) {
    const e = entries.find((x) => x.id === id);
    if (!e) return;
    const sols = (e.known_solutions || []).map((s) => `
      <li><strong>${escape(s.title || s)}</strong>${s.citation ? ` — <em>${escape(s.citation)}</em>` : ""}${s.maturity ? ` <span class="tag">${escape(s.maturity)}</span>` : ""}</li>
    `).join("");
    const blockers = (e.blockers || []).map((b) => `<li>${escape(b)}</li>`).join("");
    const deps = (e.depends_on || []).map((d) => `<a href="#" data-jump="${escape(d)}">${escape(d)}</a>`).join(", ") || "<em>(none)</em>";
    const contribs = (e.contributors || []).map((c) =>
      typeof c === "object" ? `${escape(c.name || "?")}${c.contribution ? ` (${escape(c.contribution)})` : ""}` : escape(c)
    ).join(", ") || "<em>(none recorded)</em>";

    detail.classList.remove("hidden");
    detail.innerHTML = `
      <span class="close">[ close ]</span>
      <h3>${escape(e.id)} — ${escape(e.name)}</h3>
      <div class="meta-row">
        <span><strong>Type:</strong> ${escape(e.type || "—")}</span>
        <span><strong>Status:</strong> ${escape(e.status || "—")}</span>
        <span><strong>Priority:</strong> ${e.priority || "—"}/5</span>
        <span><strong>Difficulty:</strong> ${e.difficulty || "—"}/5</span>
        <span><strong>Reviewed:</strong> ${escape(e.last_reviewed || "—")}</span>
      </div>
      <dl>
        <dt>Unlock value</dt><dd>${escape(e.estimated_unlock_value || "—")}</dd>
        <dt>Depends on</dt><dd>${deps}</dd>
        <dt>Contributors</dt><dd>${contribs}</dd>
      </dl>
      <h4>Known solutions</h4>
      <ul>${sols || "<li><em>None catalogued.</em></li>"}</ul>
      <h4>Adoption blockers</h4>
      <ul>${blockers || "<li><em>None catalogued.</em></li>"}</ul>
      <div class="body">${e.body_html || ""}</div>
    `;
    detail.querySelector(".close").addEventListener("click", () => detail.classList.add("hidden"));
    [...detail.querySelectorAll("a[data-jump]")].forEach((a) => {
      a.addEventListener("click", (ev) => { ev.preventDefault(); showDetail(a.dataset.jump); detail.scrollIntoView({ behavior: "smooth", block: "start" }); });
    });
    detail.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // --- utilities ----------------------------------------------------------
  function escape(s) {
    if (s == null) return "";
    return String(s).replace(/[&<>"']/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
  }

  // --- wire up ------------------------------------------------------------
  [fType, fStatus, fPrio, fText].forEach((el) => el.addEventListener("input", renderTable));
  renderStats();
  renderTable();
})();

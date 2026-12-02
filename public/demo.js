const el = (id) => document.getElementById(id);
const node = (tag, label = "", css = "") => {
  const n = document.createElement(tag);
  n.textContent = label;
  n.className = css;
  return n;
};
const views = ["Table", "Kanban", "Calendar", "Timeline"],
  statuses = ["Not started", "Working on it", "Stuck", "In review", "Done"];
const dateAt = (stamp, offset) => {
  const d = new Date(stamp);
  d.setDate(d.getDate() + offset);
  return d;
};
const fmt = (d) =>
  d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
let board,
  seed,
  view =
    views.find(
      (v) =>
        v.toLowerCase() === new URLSearchParams(location.search).get("view"),
    ) || "Table";
const key = "gridline-demo-1";
function fresh() {
  return { stamp: Date.now(), rows: structuredClone(seed) };
}
function save() {
  sessionStorage.setItem(key, JSON.stringify(board));
}
function button(title, fn, css) {
  const b = node("button", title, css);
  b.onclick = fn;
  return b;
}
function edit(t) {
  if (el("liveRows")) {
    el("task-" + t.id).focus();
    return;
  }
  el("dialogTitle").textContent = t.title;
  const select = node("select");
  select.setAttribute("aria-label", "Task status");
  statuses.forEach((s) => select.add(new Option(s, s, false, s === t.status)));
  el("fields").replaceChildren(
    node("p", t.group + " · " + t.owner),
    select,
    button("Save status", () => {
      t.status = select.value;
      save();
      render();
      el("editor").close();
    }),
  );
  el("editor").showModal();
}
let calendarOffset = 0;
function render() {
  const rows = board.rows.filter((t) =>
    [t.title, t.owner, t.group, t.status]
      .join(" ")
      .toLowerCase()
      .includes(el("search").value.toLowerCase()),
  );
  el("count").textContent =
    rows.length +
    " tasks · " +
    rows.filter((t) => t.status === "Done").length +
    " done";
  el("tabs").replaceChildren(
    ...views.map((v) => {
      const b = button(v, () => {
        view = v;
        history.replaceState(null, "", "?view=" + v.toLowerCase() + "#views");
        render();
      });
      b.setAttribute("aria-pressed", v === view);
      return b;
    }),
  );
  const root = el("records");
  root.replaceChildren();
  if (!rows.length) {
    root.append(node("p", "No matching tasks."));
    return;
  }
  if (view === "Kanban") {
    const lanes = node("div", "", "lanes");
    for (const s of statuses) {
      const lane = node("section", "", "lane");
      lane.append(node("strong", s));
      rows
        .filter((t) => t.status === s)
        .forEach((t) => lane.append(button(t.title, () => edit(t))));
      lanes.append(lane);
    }
    root.append(lanes);
    return;
  }
  if (view === "Calendar") {
    const grid = node("div", "", "week");
    const offsets = rows.map((t) => t.due);
    let first = Math.min(...offsets),
      last = Math.max(...offsets);
    first -= dateAt(board.stamp, first).getDay();
    const weeks = Math.max(1, Math.ceil((last - first + 1) / 35));
    calendarOffset = Math.min(calendarOffset, weeks - 1);
    if (weeks > 1) {
      const controls = node("div", "", "tools");
      const previous = button("Previous weeks", () => { calendarOffset--; render(); });
      const next = button("Next weeks", () => { calendarOffset++; render(); });
      previous.disabled = calendarOffset === 0;
      next.disabled = calendarOffset === weeks - 1;
      controls.append(previous, next);
      root.append(controls);
    }
    first += calendarOffset * 35;
    last = Math.min(last, first + 34);
    for (let i = first; i <= last; i++) {
      const day = node("div", "", "day");
      day.append(node("strong", fmt(dateAt(board.stamp, i))));
      rows
        .filter((t) => t.due === i)
        .forEach((t) => day.append(button(t.title, () => edit(t))));
      grid.append(day);
    }
    root.append(grid);
    return;
  }
  const table = node("table");
  const head = table.createTHead().insertRow();
  (view === "Table"
    ? ["Item", "Owner", "Status", "Priority", "Due date", "Pts"]
    : ["Item", "Start", "Due", "Schedule"]
  ).forEach((h) => head.append(node("th", h)));
  const body = table.createTBody();
  let group = "";
  for (const t of rows) {
    if (group !== t.group) {
      group = t.group;
      const c = body.insertRow().insertCell();
      c.colSpan = head.cells.length;
      c.className = "group";
      c.textContent = group;
    }
    const r = body.insertRow();
    r.insertCell().append(button(t.title, () => edit(t), "item"));
    if (view === "Table") {
      r.insertCell().textContent = t.owner;
      r.insertCell().append(node("span", t.status, "pill"));
      [t.priority, fmt(dateAt(board.stamp, t.due)), t.effort].forEach(
        (v) => (r.insertCell().textContent = v),
      );
    } else {
      r.insertCell().textContent = fmt(dateAt(board.stamp, t.start));
      r.insertCell().textContent = fmt(dateAt(board.stamp, t.due));
      const c = r.insertCell(),
        bar = node("div", "", "bar");
      c.style.minWidth = "160px";
      bar.style.marginLeft =
        ((t.start - Math.min(...rows.map((x) => x.start))) * 90) /
          Math.max(
            1,
            Math.max(...rows.map((x) => x.due)) -
              Math.min(...rows.map((x) => x.start)),
          ) +
        "%";
      bar.style.width = Math.max(2, (t.due - t.start) * 1.5) + "%";
      c.append(bar);
    }
  }
  root.append(table);
}
if (el("theme"))
  el("theme").onclick = () => {
    const modes = ["system", "light", "dark"];
    const m =
      modes[(modes.indexOf(document.documentElement.dataset.theme) + 1) % 3];
    document.documentElement.dataset.theme = m;
    localStorage.setItem("grid-theme", m);
    el("theme").textContent = "Theme · " + m;
  };
if (el("plan"))
  el("plan").onclick = () => {
    el("dialogTitle").textContent = "Plan a board";
    const input = node("input");
    input.placeholder = "Project name";
    input.setAttribute("aria-label", "Project name");
    const preview = node("div");
    el("fields").replaceChildren(
      node("p", "Deterministic planning preview · No AI provider connected."),
      input,
      button("Preview plan", () => {
        preview.replaceChildren(
          ...[
            "Define success criteria",
            "Prepare deliverables",
            "Review launch readiness",
          ].map((s) =>
            node("p", (input.value.trim() || "Project") + " · " + s),
          ),
        );
      }),
      preview,
    );
    el("editor").showModal();
  };
el("search").oninput = () => render();
if (el("reset"))
  el("reset").onclick = () => {
    if (confirm("Reset your sample board edits?")) {
      board = fresh();
      save();
      render();
    }
  };
if (el("cards"))
  views.forEach((v) => {
    const a = node("a", v + " ↗");
    a.href = "?view=" + v.toLowerCase() + "#views";
    el("cards").append(a);
  });
if (el("liveRows")) {
  board = { stamp: Date.now(), rows: JSON.parse(el("liveRows").textContent) };
  render();
} else
  fetch("/seed.json")
    .then((r) => r.json())
    .then((data) => {
      seed = data;
      try {
        board = JSON.parse(sessionStorage.getItem(key));
      } catch {}
      if (!board || Date.now() - board.stamp > 86400000) board = fresh();
      save();
      render();
    })
    .catch(
      () =>
        (el("records").textContent = "Demo could not load. Refresh to retry."),
    );

import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  Layers,
  ChartNoAxesCombined,
  ScanSearch,
  Scale,
  Database,
  Inbox,
  ChevronRight,
  ChevronLeft,
  ArrowDown,
  ArrowRight,
  Search,
  X,
  CalendarDays,
  CheckCircle2,
  ShieldCheck,
  CircleHelp,
  RotateCcw,
  KeyRound,
  ReceiptText,
  Clock3,
  Wallet,
  ShoppingBag,
  BookOpen,
  Monitor,
  Gift,
  Plane,
  Car,
  House,
  Utensils,
  Mountain,
  Shirt,
  SlidersHorizontal,
  ChevronDown,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import "./style.css";
import data from "./data.json";
import { Reports, Table } from "./reports";
import {
  type Case,
  type Queue,
  type Payment,
  source,
  result,
  meter,
  valid,
  money,
  pct,
  pad,
} from "./domain";

const tabs = [
  "Queue",
  "Budget",
  "Adaptation",
  "Blind spots",
  "Burden",
  "Registry",
];
const icons = [Inbox, Layers, ChartNoAxesCombined, ScanSearch, Scale, Database];
const categories: Record<string, typeof Gift> = {
  Groceries: ShoppingBag,
  Transit: Car,
  Dining: Utensils,
  Home: House,
  Digital: Monitor,
  Travel: Plane,
  Outdoor: Mountain,
  Books: BookOpen,
  Electronics: Monitor,
  Apparel: Shirt,
  Gifts: Gift,
  Services: ReceiptText,
};
const signal: Record<string, string> = {
  ratio: "Amount vs. median",
  z: "Unusual amount",
  count24: "Payment velocity",
  count7: "Weekly activity",
  share: "Category frequency",
  thin: "Limited history",
  hour: "Time of day",
  new_category: "Merchant category",
  new_channel: "Channel history",
  gap: "Time since last payment",
  sum24: "Daily spend",
  travel: "Location change",
  testing: "Small payment burst",
  wake: "Dormant account",
  new_device: "Device history",
  age: "Device age",
  categories7: "Category mix",
  cells7: "Location mix",
  ratio7: "Weekly median",
  tiny: "Small payments",
  cumulative: "Three-day spend",
};
const badges = (a: Payment) => (
  <span className={"badge " + a.source}>{source[a.source]}</span>
);
const files = data.queues as Queue[];
const titles = [
  "Review queue",
  "Budget explorer",
  "Adaptation monitor",
  "Blind spots",
  "Review burden",
  "Model registry",
];
function Dialog({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current!;
    d.showModal();
    return () => d.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-labelledby="modal-title"
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
    >
      <div className="modal-head">
        <h2 id="modal-title">{title}</h2>
        <button aria-label="Close dialog" onClick={close} className="plain">
          <X size={20} />
        </button>
      </div>
      <div className="modal-body">{children}</div>
    </dialog>
  );
}
function Timeline({ c, a }: { c: Case; a: Payment }) {
  const bars = [
    ...c.timeline.map((t) => ({ ...t, label: "Day " + t.day, today: false })),
    ...c.alerts
      .slice()
      .sort((x, y) => x.id - y.id)
      .map((t) => ({ ...t, label: t.time, today: true })),
  ];
  const med = a.median ?? 0,
    sd = a.sd ?? 0;
  const max = Math.max(med + sd, ...bars.map((t) => t.amount), 1);
  return (
    <div className="timeline">
      <div className="between">
        <h3>Payment history</h3>
        <span className="small">
          {a.median ? money(med) + " median" : "No baseline"}
        </span>
      </div>
      <div
        className="bars"
        role="img"
        aria-label="Earlier payments in gray and today's alerts in teal. Values are in the table below."
      >
        {med > 0 && (
          <>
            <div
              className="band"
              style={{
                bottom: (100 * Math.max(0, med - sd)) / max + "%",
                height: (100 * (Math.min(med, sd) + sd)) / max + "%",
              }}
            />
            <div
              className="median"
              style={{ bottom: (100 * med) / max + "%" }}
            />
          </>
        )}
        {bars.map((b, i) => (
          <div
            title={b.label + " · " + money(b.amount)}
            key={i}
            className={b.today ? "bar today" : "bar"}
            style={{ height: Math.max(3, (100 * b.amount) / max) + "%" }}
          />
        ))}
      </div>
      <div className="between small">
        <span>Previous payments</span>
        <span className="teal">Today’s alerts</span>
      </div>
      <details>
        <summary>History data</summary>
        <p>
          Band shows the selected payment’s trailing 90-day median plus or minus
          one standard deviation, where available.
        </p>
        <Table
          head={["Day or UTC", "Category", "Amount"]}
          rows={bars.map((b) => [b.label, b.category, money(b.amount)])}
        />
      </details>
    </div>
  );
}
function Signals({ a }: { a: Payment }) {
  return (
    <div className="signals">
      <h3>Why it was flagged</h3>
      {a.reasons.map((r, i) => (
        <div className="reason" key={r.code}>
          <span>{i + 1}</span>
          <div>
            <b>{signal[r.code] || r.code}</b>
            <p>{r.text}</p>
          </div>
        </div>
      ))}
    </div>
  );
}
function Inspector({ c, open }: { c: Case; open: () => void }) {
  const a = c.alerts[0];
  return (
    <aside className="panel inspector">
      <div className="between">
        <span className="eyebrow">Case preview</span>
        <span className="small">{c.id}</span>
      </div>
      <div className="between account">
        <h2>Account {pad(c.account)}</h2>
        {badges(a)}
      </div>
      <div className="small">
        {c.alerts.length} alert{c.alerts.length === 1 ? "" : "s"} ·{" "}
        {money(c.expected)} expected value
      </div>
      <Timeline c={c} a={a} />
      <Signals a={a} />
      <button className="primary full" onClick={open}>
        {c.outcome ? "View decision" : "Review case"} <ArrowRight size={17} />
      </button>
    </aside>
  );
}
function Review({
  c,
  submit,
  busy,
}: {
  c: Case;
  submit: (outcome: string, reason: string) => void;
  busy: boolean;
}) {
  const [i, setI] = useState(0),
    [decision, setDecision] = useState(""),
    [note, setNote] = useState("");
  const a = c.alerts[i];
  return (
    <>
      <div className="between">
        <b>
          {c.id} · {c.alerts.length} alert{c.alerts.length === 1 ? "" : "s"}
        </b>
        <b>{money(c.expected)} expected</b>
      </div>
      <label className="label">
        Selected transaction
        <select value={i} onChange={(e) => setI(+e.target.value)}>
          {c.alerts.map((t, j) => (
            <option key={t.id} value={j}>
              {t.time} UTC · {t.category} · {money(t.amount)} · #{t.id}
            </option>
          ))}
        </select>
      </label>
      <div className="flex small">
        {badges(a)}
        {a.channel} · Score {pct(a.score, 2)} · Rank {a.rank}
      </div>
      <Timeline c={c} a={a} />
      <Signals a={a} />
      {c.outcome ? (
        <p className="note">
          Recorded as {result[c.outcome]}. {c.override}
        </p>
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (valid(decision, note)) submit(decision, note.trim());
          }}
        >
          <fieldset>
            <legend>
              Decision for {c.alerts.length} alert
              {c.alerts.length === 1 ? "" : "s"}
            </legend>
            {Object.entries(result).map(([k, v]) => (
              <label className="choice" key={k}>
                <input
                  name="decision"
                  type="radio"
                  required
                  checked={decision === k}
                  onChange={() => setDecision(k)}
                />
                {v}
              </label>
            ))}
          </fieldset>
          <label className="label">
            {decision === "confirmed"
              ? "Notes (optional)"
              : "Override reason (required for legitimate or inconclusive)"}
            <textarea
              maxLength={500}
              rows={2}
              required={decision !== "confirmed"}
              value={note}
              onChange={(e) => setNote(e.target.value)}
            />
          </label>
          <button
            className="primary full"
            disabled={busy || !valid(decision, note)}
          >
            Record decision <CheckCircle2 size={16} />
          </button>
        </form>
      )}
      <details>
        <summary>Case audit trail</summary>
        {c.audit.map((e, j) => (
          <p key={j}>
            Day {c.day} · {e.action} {e.model}{" "}
            {e.policy ? " / policy " + e.policy : ""} {e.reason || e.outcome}{" "}
            {e.provenance}
          </p>
        ))}
      </details>
    </>
  );
}
function Workspace({ q, open }: { q: Queue; open: (c: Case) => void }) {
  const [filter, setFilter] = useState(""),
    [search, setSearch] = useState(""),
    [status, setStatus] = useState("Open"),
    [page, setPage] = useState(0),
    [picked, pick] = useState("");
  const rows = q.cases.filter(
    (c) =>
      (status === "All" || (status === "Reviewed") === !!c.outcome) &&
      (!filter || c.alerts.some((a) => a.source === filter)) &&
      (c.id + " " + c.alerts.map((a) => a.category + " " + a.id).join(" "))
        .toLowerCase()
        .includes(search.toLowerCase().trim()),
  );
  const current = Math.max(0, Math.min(page, Math.ceil(rows.length / 8) - 1));
  const shown = rows.slice(current * 8, current * 8 + 8);
  const c = shown.find((k) => k.id === picked) || shown[0];
  const { used, total, sampled, left } = meter(q);
  const remaining = q.cases.filter((c) => !c.outcome);
  return (
    <>
      <section aria-label="Day summary" className="summary panel">
        <div>
          <div>
            <Inbox />
            Open cases
          </div>
          <strong>{remaining.length}</strong>
          <small>{q.cases.length} grouped accounts</small>
        </div>
        <div>
          <div>
            <Wallet />
            Expected value
          </div>
          <strong>
            {money(remaining.reduce((v, c) => v + c.expected, 0))}
          </strong>
          <small>Across open cases</small>
        </div>
        <div>
          <div>
            <ScanSearch />
            Random sample
          </div>
          <strong>
            {sampled}
            <em> / {total}</em>
          </strong>
          <small>{pct(sampled / total, 0)} of allocated reviews</small>
        </div>
        <div>
          <div className="between">
            <span className="flex">
              <Clock3 />
              Daily review budget
            </span>
            <span>{left} left</span>
          </div>
          <strong>
            {used}
            <em> / {q.budget} reviewed</em>
          </strong>
          <progress
            value={used}
            max={q.budget}
            aria-label="Daily reviews completed"
          />
        </div>
      </section>
      <div className="grid">
        <section className="panel list" aria-label="Cases">
          <div className="toolbar">
            <div className="switch">
              {["Open", "Reviewed", "All"].map((k) => (
                <button
                  key={k}
                  aria-pressed={status === k}
                  onClick={() => {
                    setStatus(k);
                    setPage(0);
                  }}
                >
                  {k}
                </button>
              ))}
            </div>
            <div className="search">
              <Search size={16} />
              <input
                aria-label="Search cases"
                placeholder="Search cases"
                type="search"
                value={search}
                onChange={(e) => {
                  setPage(0);
                  setSearch(e.target.value);
                }}
              />
            </div>
            <div className="source">
              <SlidersHorizontal size={15} />
              <select
                aria-label="Filter by source"
                value={filter}
                onChange={(e) => {
                  setPage(0);
                  setFilter(e.target.value);
                }}
              >
                <option value="">All sources</option>
                {Object.entries(source).map(([k, v]) => (
                  <option value={k} key={k}>
                    {v}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="row heading">
            <span>Account &amp; signal</span>
            <span>Source</span>
            <span>
              Expected <ArrowDown size={13} />
            </span>
            <span />
          </div>
          {shown.map((k) => {
            const a = k.alerts.find((a) => a.source === filter) || k.alerts[0],
              Icon = categories[a.category] || ReceiptText;
            return (
              <button
                key={k.id}
                className={"row item " + (c.id === k.id ? "selected" : "")}
                onFocus={() => pick(k.id)}
                onMouseEnter={() => pick(k.id)}
                onClick={() => open(k)}
              >
                <span className="ident">
                  <span className="pic">
                    <Icon size={19} />
                  </span>
                  <span className="clip">
                    <span className="name">
                      <span style={{ color: "var(--ink)", fontSize: 14 }}>
                        #{pad(k.account)}
                      </span>{" "}
                      <span>·</span> {k.alerts.length} alert
                      {k.alerts.length === 1 ? "" : "s"}{" "}
                      {k.outcome && " · " + result[k.outcome]}
                    </span>
                    <span className="desc">{a.reasons[0].text}</span>
                  </span>
                </span>
                {badges(a)}
                <b>{money(k.expected)}</b>
                <ChevronRight size={16} />
              </button>
            );
          })}
          {!shown.length && (
            <p className="empty">
              {status === "Reviewed"
                ? "No matching decisions yet."
                : "No matching cases."}
            </p>
          )}
          <div className="pager between">
            <span>
              {shown.length ? current * 8 + 1 : 0}–{current * 8 + shown.length}{" "}
              of {rows.length} cases
            </span>
            <div className="flex">
              <button
                aria-label="Previous page"
                disabled={!current}
                onClick={() => setPage(current - 1)}
              >
                <ChevronLeft />
              </button>
              <button
                aria-label="Next page"
                disabled={(current + 1) * 8 >= rows.length}
                onClick={() => setPage(current + 1)}
              >
                <ChevronRight />
              </button>
            </div>
          </div>
        </section>
        {c && <Inspector c={c} open={() => open(c)} />}
      </div>
    </>
  );
}
async function api(path: string, key: string, body?: object) {
  const res = await fetch("/api/" + path, {
    method: body ? "POST" : "GET",
    headers: { "X-API-Key": key, "Content-Type": "application/json" },
    body: body && JSON.stringify(body),
  });
  if (!res.ok)
    throw Error(
      res.status === 403
        ? "Writer key required."
        : res.status === 401
          ? "Check your API key."
          : "Request failed. Check the service and reload.",
    );
  return res.json();
}
function App() {
  const [tab, setTab] = useState(0),
    [day, setDay] = useState(174),
    [queues, setQueues] = useState(files),
    [modal, setModal] = useState(""),
    [msg, message] = useState(""),
    [busy, setBusy] = useState(false),
    [key, setKey] = useState(""),
    [draft, setDraft] = useState(""),
    [registry, setRegistry] = useState<any>(null),
    [error, setError] = useState("");
  const opener = useRef<HTMLElement | null>(null),
    heading = useRef<HTMLHeadingElement>(null);
  const q = queues.find((x) => x.day === day)!,
    selected = q.cases.find((k) => k.id === modal);
  function open(id: string) {
    opener.current = document.activeElement as HTMLElement;
    setError("");
    setModal(id);
  }
  function close() {
    setModal("");
    setError("");
    requestAnimationFrame(() => {
      const b = opener.current;
      b?.isConnected ? b.focus() : heading.current?.focus();
    });
  }
  async function connect() {
    setBusy(true);
    try {
      const qs = await Promise.all(
        files.map((q) => api("queue?day=" + q.day, draft)),
      );
      const reg = await api("registry", draft);
      setQueues(qs);
      setRegistry(reg);
      setKey(draft);
      setDraft("");
      close();
      message("Connected to local API.");
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  async function save(outcome: string, reason: string) {
    if (!selected) return;
    setBusy(true);
    try {
      let nq: Queue;
      if (key) {
        await api("cases/" + selected.id + "/disposition", key, {
          outcome,
          reason,
        });
        nq = await api("queue?day=" + day, key);
      } else {
        const provenance = selected.alerts.every(
          (a) => a.source === "exploration",
        )
          ? "exploration"
          : "alert";
        nq = {
          ...q,
          cases: q.cases.map((c) =>
            c !== selected
              ? c
              : {
                  ...c,
                  outcome,
                  override: reason,
                  audit: [
                    ...c.audit,
                    ...(reason ? [{ action: "override", reason }] : []),
                    { action: "disposition", outcome, provenance },
                  ],
                },
          ),
        };
      }
      setQueues(queues.map((v) => (v.day === day ? nq : v)));
      close();
      message(
        "Recorded " +
          result[outcome] +
          " for account " +
          pad(selected.account) +
          ". " +
          selected.alerts.length +
          (selected.alerts.length === 1
            ? " review completed."
            : " reviews completed."),
      );
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <header>
        <div className="wrap top">
          <div className="brand">
            <Activity size={28} strokeWidth={2.6} />
            Tripwire
          </div>
          <nav aria-label="Workspace">
            {tabs.map((v, i) => {
              const I = icons[i];
              return (
                <button
                  key={v}
                  aria-current={i === tab ? "page" : undefined}
                  onClick={() => {
                    setTab(i);
                    message("");
                  }}
                >
                  <I size={16} />
                  {v}
                </button>
              );
            })}
          </nav>
          <div className="utilities">
            <button className="mode" onClick={() => open("info")}>
              <span />
              {key ? "Local API" : "Synthetic demo"}
            </button>
            <button
              aria-label="About Tripwire"
              className="plain"
              onClick={() => open("info")}
            >
              <CircleHelp size={19} />
            </button>
          </div>
        </div>
      </header>
      <main className="wrap">
        <div className="title between">
          <div>
            <h1 ref={heading} tabIndex={-1}>
              {titles[tab]}
            </h1>
            <p>
              {tab === 0
                ? "Account cases ranked by expected fraud dollars."
                : "Synthetic replay · " +
                  (tab === 2 ? "Days 1–180" : "Test days 138–180") +
                  " · " +
                  data.report.generator}
            </p>
          </div>
          {!tab ? (
            <div className="flex">
              <div className="day">
                <CalendarDays size={17} />
                <select
                  aria-label="Replay day"
                  value={day}
                  onChange={(e) => {
                    setDay(+e.target.value);
                    message("");
                  }}
                >
                  {files.map((q) => (
                    <option key={q.day} value={q.day}>
                      Day {q.day}
                    </option>
                  ))}
                </select>
                <ChevronDown size={16} />
              </div>
              {!key && (
                <button
                  className="reset"
                  aria-label="Reset demo"
                  title="Reset demo"
                  onClick={() => open("reset")}
                >
                  <RotateCcw size={16} />
                </button>
              )}
            </div>
          ) : (
            <span className="badge model">Policy 1 · 200/day</span>
          )}
        </div>
        {msg && (
          <div className="notice between" role="status">
            {msg}
            <button
              aria-label="Dismiss"
              className="plain"
              onClick={() => message("")}
            >
              <X size={16} />
            </button>
          </div>
        )}
        {!tab ? (
          <Workspace key={day + "-" + !!key} q={q} open={(c) => open(c.id)} />
        ) : (
          <Reports tab={tab} registry={registry} />
        )}
        <footer>
          <ShieldCheck size={16} /> Synthetic data only. Analysts review alerts.
          No transaction or account action is taken.
        </footer>
      </main>
      {modal && (
        <Dialog
          title={
            selected
              ? "Review account " + pad(selected.account)
              : modal === "reset"
                ? "Reset the demo?"
                : "About Tripwire"
          }
          close={close}
        >
          {selected ? (
            <Review c={selected} submit={save} busy={busy} />
          ) : modal === "reset" ? (
            <>
              <p>Clear decisions for all three offline replay days.</p>
              <button
                className="primary"
                onClick={() => {
                  setQueues(files);
                  message("");
                  close();
                }}
              >
                Reset all days
              </button>
            </>
          ) : (
            <>
              <p>
                Tripwire ranks synthetic payments for human review. It cannot
                block payments, freeze accounts or move money.
              </p>
              <p>
                Each alert uses one review slot. A single decision covers every
                alert in an account case. “Both” means the rule and model
                independently selected the payment. “Sample” is a random review
                below the ranking cutoff.
              </p>
              <p>
                Expected value adds score × payment amount. Scores are
                uncalibrated. Offline decisions last until reload. Reports
                always describe the original backtest.
              </p>
              {["localhost", "127.0.0.1", "[::1]"].includes(
                location.hostname,
              ) && (
                <>
                  <h3>
                    <KeyRound size={16} /> Local API
                  </h3>
                  <p>
                    Use only with your local server. A writer key is required to
                    record decisions.
                  </p>
                  <label className="label">
                    API key
                    <input
                      type="password"
                      value={draft}
                      onChange={(e) => setDraft(e.target.value)}
                    />
                  </label>
                  <button
                    disabled={busy || !draft}
                    onClick={connect}
                    className="primary"
                  >
                    Connect
                  </button>
                  {key && (
                    <button onClick={() => location.reload()}>
                      Disconnect
                    </button>
                  )}
                </>
              )}
            </>
          )}
          {error && <p role="alert">{error}</p>}
        </Dialog>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);

import { useState, type ReactNode } from "react";
import data from "./data.json";
import { money, pct, num } from "./domain";
const r = data.report;
export function Table({ head, rows }: { head: string[]; rows: ReactNode[][] }) {
  return (
    <div
      className="tablewrap"
      tabIndex={0}
      role="region"
      aria-label={head.join(", ")}
    >
      <table>
        <thead>
          <tr>
            {head.map((h) => (
              <th key={h} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {row.map((cell, j) => (
                <td key={j}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
type Stat = [string, string, string];
function Stats({ items }: { items: Stat[] }) {
  return (
    <section className="summary panel reports">
      {items.map(([label, value, note]) => (
        <div key={label}>
          <div>{label}</div>
          <strong>{value}</strong>
          <small>{note}</small>
        </div>
      ))}
    </section>
  );
}
function Chart({
  lines,
  names,
  labels,
  format,
  mark,
  tag,
  point,
}: {
  lines: number[][];
  names: string[];
  labels: number[];
  format: (n: number) => string;
  mark: number;
  tag: string;
  point?: number;
}) {
  const max = Math.max(...lines.flat()) * 1.1 || 1,
    x = (i: number) => 84 + (i * 866) / (labels.length - 1),
    y = (n: number) => 252 - (206 * n) / max;
  const colors = ["#00796c", "#9355bd"];
  return (
    <>
      <div className="legend">
        {names.map((name, i) => (
          <span key={name} style={{ color: colors[i] }}>
            {i ? "◆" : "●"} {name}
          </span>
        ))}
      </div>
      <svg
        className="chart"
        role="img"
        aria-label={names.join(" and ") + ". Full data in the following table."}
        viewBox="0 0 990 300"
      >
        {[0, 1, 2, 3, 4].map((j) => (
          <g key={j}>
            <line
              x1="84"
              x2="950"
              y1={y((max * j) / 4)}
              y2={y((max * j) / 4)}
              stroke="#dbe4e7"
            />
            <text x="71" y={y((max * j) / 4) + 5} textAnchor="end">
              {format((max * j) / 4)}
            </text>
          </g>
        ))}
        <line
          x1={x(mark)}
          x2={x(mark)}
          y1="33"
          y2="252"
          stroke="#784312"
          strokeDasharray="5 4"
        />
        <text x={x(mark)} textAnchor="middle" y="20">
          {tag}
        </text>
        {lines.map((l, k) => (
          <g key={k} fill={colors[k]}>
            <polyline
              fill="none"
              stroke={colors[k]}
              strokeWidth={3.5}
              strokeDasharray={k ? "9 4" : undefined}
              points={l.map((p, i) => x(i) + "," + y(p)).join(" ")}
            />
            {l.map((p, i) => (
              <circle key={i} cx={x(i)} cy={y(p)} r={point === i ? 8 : 4}>
                <title>
                  {labels[i]} · {format(p)}
                </title>
              </circle>
            ))}
          </g>
        ))}
        {labels.map((n, i) =>
          labels.length < 14 || i % 3 === 0 ? (
            <text x={x(i)} y={280} key={i} textAnchor="middle">
              {n}
            </text>
          ) : null,
        )}
      </svg>
    </>
  );
}
function Budget() {
  const [index, set] = useState(3),
    [metric, change] = useState<"caught" | "precision" | "recall">("caught");
  const b = r.budget[index],
    next = r.budget[index + 1];
  return (
    <>
      <Stats
        items={[
          [
            "Fraud value flagged",
            money(b.caught, 0),
            pct(b.caught / b.total) + " of " + money(b.total, 0),
          ],
          [
            "Precision",
            pct(b.precision, 2),
            b.hits + " / " + num(b.reviews) + " reviews",
          ],
          ["Recall", pct(b.recall), b.hits + " / " + b.fraud + " fraud events"],
          [
            "False alerts",
            num(b.falseAlerts),
            money(b.perHour) + " flagged per hour",
          ],
        ]}
      />
      <section className="panel report">
        <div className="between">
          <h2>Review capacity</h2>
          <select
            value={metric}
            aria-label="Chart metric"
            onChange={(e) => change(e.target.value as typeof metric)}
          >
            <option value="caught">Fraud dollars</option>
            <option value="precision">Precision</option>
            <option value="recall">Recall</option>
          </select>
        </div>
        <Chart
          lines={[r.budget.map((v) => v[metric])]}
          names={[
            "v1 · " + (metric === "caught" ? "Fraud dollars flagged" : metric),
          ]}
          labels={r.budget.map((v) => v.budget)}
          format={
            metric === "caught"
              ? (n) => "$" + Math.round(n / 1000) + "k"
              : (n) => pct(n, 1)
          }
          mark={3}
          tag="Policy · 200"
          point={index}
        />
        <label className="flex slider">
          Daily reviews{" "}
          <input
            type="range"
            min={50}
            max={500}
            step={50}
            value={b.budget}
            onChange={(e) => set(+e.target.value / 50 - 1)}
          />
          <b>{b.budget}</b>
        </label>
        <p className="note">
          {next
            ? "Adding 50 daily reviews flags another " +
              money(next.caught - b.caught) +
              " across 43 days. That takes 215 analyst hours at six minutes per review and adds " +
              num(next.falseAlerts - b.falseAlerts) +
              " false alerts."
            : "500 is the largest budget tested."}
        </p>
        <Table
          head={[
            "Daily",
            "Reviews",
            "Hits",
            "True precision",
            "Analyst positive",
            "Recall",
            "Flagged",
            "False alerts",
          ]}
          rows={r.budget.map((v) => [
            v.budget === 200 ? "200 · policy" : v.budget,
            num(v.reviews),
            v.hits,
            pct(v.precision, 2),
            v.confirmed + " (" + pct(v.confirmed / v.reviews, 2) + ")",
            pct(v.recall),
            money(v.caught),
            num(v.falseAlerts),
          ])}
        />
        <p>
          Each row covers {num(b.n)} transactions and {b.fraud} injected fraud
          events. True precision uses injected labels. Analyst positives are
          simulated confirmations divided by reviews. Value is the sum of
          flagged fraud amounts. No loss prevention is assumed.
        </p>
      </section>
    </>
  );
}
function Adaptation() {
  const [metric, set] = useState<"precision" | "recall">("recall");
  const [a, b] = r.models;
  const stat = (label: string, m: typeof a.before): Stat => [
    label,
    pct(m[metric]),
    m.hits +
      " / " +
      num(metric === "recall" ? m.fraud : m.reviews) +
      (metric === "recall" ? " fraud events" : " reviews"),
  ];
  return (
    <>
      <Stats
        items={[
          stat("v1 · days 98–109", a.before),
          stat("v1 · days 110–130", a.after),
          stat("v2 · days 110–130", b.after),
          stat("v2 · days 138–180", b.test),
        ]}
      />
      <section className="panel report">
        <div className="between">
          <h2>Weekly {metric}</h2>
          <div className="switch">
            {(["recall", "precision"] as const).map((k) => (
              <button
                key={k}
                aria-pressed={metric === k}
                onClick={() => set(k)}
              >
                {k}
              </button>
            ))}
          </div>
        </div>
        <Chart
          lines={[
            r.weeks.map((w) => w.v1[metric]),
            r.weeks.map((w) => w.v2[metric]),
          ]}
          names={["v1 · Logistic regression", "v2 · Gradient boosting"]}
          labels={r.weeks.map((w) => w.start)}
          format={(n) => pct(n, 0)}
          mark={109 / 7}
          tag="Day 110"
        />
        <p className="note">
          On day 110, spikes dropped from 5–15× to 2–3.5× normal spend. Days
          1–90 are training diagnostics. The week starting on day 106 crosses
          the shift. The comparisons above use separate windows.
        </p>
        <Table
          head={[
            "Days",
            "Reviews",
            "Fraud",
            "v1 hits",
            "v2 hits",
            "v1 " + metric,
            "v2 " + metric,
            "Pattern counts",
          ]}
          rows={r.weeks.map((w) => [
            w.start + "–" + w.end,
            num(w.v1.reviews),
            w.v1.fraud,
            w.v1.hits,
            w.v2.hits,
            pct(w.v1[metric], 2),
            pct(w.v2[metric], 2),
            <details>
              <summary>Mix</summary>
              {Object.entries(w.mix).map(([k, n]) => (
                <div key={k}>
                  {k.replaceAll("_", " ")} · {n}
                </div>
              ))}
            </details>,
          ])}
        />
      </section>
    </>
  );
}
function Blind() {
  const b = r.blind;
  return (
    <>
      <Stats
        items={[
          ["Random reviews", num(b.sample), "10 per day · 43 hours"],
          [
            "Sample estimate",
            pct(b.estimate, 2),
            b.positive + " / " + b.sample + " confirmed",
          ],
          [
            "95% Wilson interval",
            pct(b.low, 2) + " – " + pct(b.high, 2),
            "Approximate sampling uncertainty",
          ],
          [
            "Hidden fraud rate",
            pct(b.trueRate, 3),
            b.missed + " / " + num(b.unreviewed) + " unreviewed",
          ],
        ]}
      />
      <section className="panel report">
        <h2>What the sample missed</h2>
        <p className="note">
          Zero sampled hits still leaves room for about{" "}
          {Math.round(b.high * b.unreviewed)} missed events at the upper bound.
          The planted truth falls inside the interval. The point estimate
          understates the rate by {Math.abs(b.gap * 100).toFixed(3)} percentage
          points.
        </p>
        <h3>
          Label sources · {num(b.unreviewed + b.sample + b.provenance.alert)}{" "}
          payments
        </h3>
        <Table
          head={[
            "Ranked reviews",
            "Random sample",
            "Simulated disputes",
            "Unlabeled",
          ]}
          rows={[Object.values(b.provenance).map(num)]}
        />
        <p>
          Unlabeled payments stay unknown. The interval treats observations as
          independent and does not correct for analyst error or clustered
          activity.
        </p>
        <h2>Retraining with reviewed alerts</h2>
        <p>
          Refitting v1 on {num(r.trainingRows)} ranked reviews from days 98–130
          increased the sample estimate. Hidden misses actually fell by two. A
          single sampled hit changed the conclusion.
        </p>
        <Table
          head={[
            "Model",
            "Precision",
            "Confirmed sample",
            "Hidden misses",
            "Fraud value",
          ]}
          rows={Object.values(r.retraining).map(
            ({ metrics: m, blind: b }, i) => [
              i ? "Refit" : "Original",
              m.hits + " / " + num(m.reviews) + " · " + pct(m.precision, 2),
              b.positive + " / " + b.sample,
              b.missed + " / " + num(b.unreviewed),
              money(m.caught),
            ],
          )}
        />
        <details>
          <summary>Weekly comparison</summary>
          <Table
            head={[
              "Days",
              "Reviews",
              "Original hits",
              "Refit hits",
              "Sample size",
              "Original positive",
              "Refit positive",
            ]}
            rows={r.comparison.map((w) => [
              w.start + "–" + w.end,
              w.original.metrics.reviews,
              w.original.metrics.hits,
              w.refit.metrics.hits,
              w.original.blind.sample,
              w.original.blind.positive,
              w.refit.blind.positive,
            ])}
          />
        </details>
      </section>
    </>
  );
}
function Burden() {
  return (
    <section className="panel report">
      <h2>False alerts per 1,000 legitimate payments</h2>
      <p>
        Each group uses its own denominator. Segments overlap. Random samples
        count toward review burden.
      </p>
      {r.burden.map((b) => (
        <div className="burden" key={b.name}>
          <b>{b.name}</b>
          <span>
            <i style={{ width: b.rate / 1.35 + "%" }} />
          </span>
          <b>{b.rate.toFixed(1)}</b>
        </div>
      ))}
      <Table
        head={[
          "Segment",
          "False alerts",
          "Legitimate",
          "Per 1,000",
          "Accounts flagged",
          "Random",
          "Abstentions / all",
        ]}
        rows={r.burden.map((b) => [
          b.name,
          num(b.flagged),
          num(b.legit),
          b.rate.toFixed(1),
          num(b.customers) + " / " + num(b.accounts),
          b.sample,
          num(b.thin) + " / " + num(b.n),
        ])}
      />
      <p className="note">
        Under 10 prior payments, Tripwire withholds deviation signals. Other
        signals and random reviews still apply. New and high-variance accounts
        carried more burden than average. Night owls carried less.
      </p>
      <p>
        Analysts should review the account baseline before deciding. These
        synthetic segments provide no assurance about fairness for real
        customers.
      </p>
    </section>
  );
}
function Registry({ registry }: { registry: any }) {
  const history = registry?.history || [
    { action: "policy", version: 1, reason: "Initial capacity" },
    {
      action: "promotion",
      version: r.active,
      reason: "Highest post-shift validation dollars at 200 reviews",
    },
  ];
  return (
    <>
      <div className="twocol">
        {r.models.map((m) => (
          <section className="panel report" key={m.version}>
            <div className="between">
              <b>
                {m.version} · Schema {m.schema}
              </b>
              <span className="badge model">
                {registry?.models.find((n: any) => n.version === m.version)
                  ?.status || (m.version === r.active ? "Serving" : "Shadow")}
              </span>
            </div>
            <h2>{m.algorithm}</h2>
            <p>
              Trained on days 1–90 · {r.generator} · seed {r.seed}
            </p>
            <Table
              head={[m.version + " days", "Hits / fraud", "Flagged / total"]}
              rows={[m.validation, m.after, m.test].map((t) => [
                t.start + "–" + t.end,
                t.hits + " / " + t.fraud,
                money(t.caught, 0) + " / " + money(t.total, 0),
              ])}
            />
            <p>Burden report passed · Post-shift evaluation passed</p>
            <details>
              <summary>Test sources · {num(m.test.reviews)} reviews</summary>
              {Object.entries(m.test.sources).map(([s, n]) => (
                <p key={s}>
                  {s} · {num(n)}
                </p>
              ))}
            </details>
          </section>
        ))}
      </div>
      <section className="panel report">
        <h2>Policies and decisions</h2>
        <p>
          Rules prioritize travel over 800 km in an hour, eight payments under
          $2 in a day, or more than 3× typical spend after 60 quiet days. Reason
          templates use copy-1.
        </p>
        <Table
          head={[
            "Version",
            "Effective day",
            "Daily capacity",
            "Exploration",
            "Rules",
          ]}
          rows={(
            registry?.policies || [
              {
                version: 1,
                effective: 1,
                budget: 200,
                exploration: 0.05,
                rules: { travel: 800, testing: 8, wake: 60 },
              },
            ]
          ).map((p: any) => [
            p.version,
            p.effective,
            p.budget,
            pct(p.exploration),
            Object.keys(p.rules).join(", "),
          ])}
        />
        {history.map((v: any, i: number) => (
          <p key={i}>
            <b>
              {v.action} · {v.version}
            </b>{" "}
            &nbsp; {v.reason}
          </p>
        ))}
        {!history.some((v: any) => v.action === "rollback") && (
          <p>No rollback recorded.</p>
        )}
      </section>
    </>
  );
}
export function Reports({ tab, registry }: { tab: number; registry: any }) {
  return [
    null,
    <Budget />,
    <Adaptation />,
    <Blind />,
    <Burden />,
    <Registry registry={registry} />,
  ][tab];
}

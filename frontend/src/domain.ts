export type Signal = { code: string; text: string; impact: number | null };
export type Payment = {
  id: number;
  amount: number;
  time: string;
  source: string;
  rank: number;
  category: string;
  channel: string;
  score: number;
  median: number | null;
  sd: number | null;
  reasons: Signal[];
};
export type Case = {
  id: string;
  day: number;
  account: number;
  expected: number;
  alerts: Payment[];
  timeline: { day: number; amount: number; category: string }[];
  audit: {
    action: string;
    reason?: string;
    outcome?: string;
    model?: string;
    policy?: number;
    provenance?: string;
  }[];
  outcome: string | null;
  override?: string;
};
export type Queue = {
  cases: Case[];
  day: number;
  budget: number;
  rate: number;
  threshold: number;
  model: string;
  policy: number;
};
export const meter = (q: Queue) => {
  const used = q.cases.reduce(
    (sum, c) => sum + (c.outcome ? c.alerts.length : 0),
    0,
  );
  const all = q.cases.flatMap((c) => c.alerts);
  return {
    used,
    left: q.budget - used,
    total: all.length,
    sampled: all.filter((a) => a.source === "exploration").length,
  };
};
export const valid = (decision: string, note: string) =>
  Boolean(decision && (decision === "confirmed" || note.trim()));
export const money = (n: number, dec = 2) =>
  n.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: dec,
    minimumFractionDigits: dec,
  });
export const num = (n: number) => n.toLocaleString("en-US");
export const pct = (n: number, d = 1) => (100 * n).toFixed(d) + "%";
export const pad = (i: number) => String(i).padStart(4, "0");
export const result: Record<string, string> = {
  confirmed: "Confirmed fraud",
  legitimate: "Legitimate",
  inconclusive: "Inconclusive",
};
export const source: Record<string, string> = {
  model: "Model",
  both: "Both",
  rule: "Rule",
  exploration: "Sample",
};

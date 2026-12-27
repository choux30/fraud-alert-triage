import { it, expect } from "vitest";
import { meter, valid, type Queue } from "./domain";
import data from "./data.json";
it("uses one slot per payment in grouped cases", () => {
  const q = structuredClone(data.queues[0]) as Queue;
  expect(meter(q)).toEqual({ used: 0, left: 200, total: 200, sampled: 10 });
  q.cases[0].outcome = "legitimate";
  expect(meter(q).left).toBe(191);
});
it("requires a decision and an override explanation", () => {
  expect(valid("legitimate", "  ")).toBe(false);
  expect(valid("confirmed", "")).toBe(true);
  expect(valid("inconclusive", "Insufficient evidence")).toBe(true);
  expect(valid("", "Message")).toBe(false);
});
it("reconciles each day to its sources and model cutoff", () => {
  for (const q of data.queues as Queue[]) {
    const alerts = q.cases.flatMap((c) => c.alerts);
    expect(new Set(alerts.map((a) => a.id)).size).toBe(200);
    expect(alerts.find((a) => a.rank === 190)?.score).toBe(q.threshold);
    expect(alerts.every((a) => a.reasons.length >= 1)).toBe(true);
  }
});

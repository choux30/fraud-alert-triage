import { chromium } from "playwright";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.argv[2] || undefined,
  args: ["--no-sandbox"],
});
try {
  const page = await browser.newPage({
    viewport: { width: 1420, height: 1030 },
  });
  const problems = [];
  page.on("pageerror", (e) => problems.push(String(e)));
  page.on("request", (r) => {
    if (r.url().startsWith("http")) problems.push(r.url());
  });
  await page.goto(pathToFileURL(resolve("dist/index.html")).href);
  await page.addScriptTag({ path: "node_modules/axe-core/axe.min.js" });
  async function scan(name) {
    await page.waitForTimeout(130);
    const violations = await page.evaluate(async () =>
      (await axe.run()).violations.map((v) => [
        v.id,
        v.nodes.slice(0, 2).map((n) => [n.target, n.failureSummary]),
      ]),
    );
    console.log(name, JSON.stringify(violations));
    if (violations.length) problems.push(name);
    assert(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      name + " overflow",
    );
  }
  const nav = page.locator("nav button");
  await page.waitForSelector("h1", { timeout: 4000 });
  if (process.argv[2]) await page.screenshot({ path: "../../queue.png" });
  await scan("Queue");
  const first = page.locator(".item").first();
  await first.focus();
  await page.keyboard.press("Enter");
  await page.waitForSelector("dialog");
  await scan("Case");
  await page.keyboard.press("Escape");
  await page.waitForTimeout(100);
  assert(await first.evaluate((e) => document.activeElement === e));
  await page.keyboard.press("Enter");
  await page.locator("input[type=radio]").nth(1).focus();
  await page.keyboard.press("Space");
  const submit = page.getByRole("button", { name: "Record decision" });
  assert(await submit.isDisabled());
  await page.keyboard.press("Tab");
  await page.keyboard.type("Usual account activity");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await page.getByText(/Recorded Legitimate/).waitFor({ timeout: 4000 });
  assert.equal(await page.locator("progress").getAttribute("value"), "9");
  await page.getByText("Reviewed", { exact: true }).click();
  await page.locator(".item").first().click();
  await page.getByText("Case audit trail").click();
  await page.getByText(/override\s+Usual/).waitFor({ timeout: 3000 });
  await page.keyboard.press("Escape");
  for (let i = 1; i < 6; i++) {
    await nav.nth(i).click();
    await scan(await nav.nth(i).innerText());
    if (process.argv[2] && i === 1)
      await page.screenshot({ path: "../../budget.png" });
    if (i === 1) {
      await page.getByRole("slider").press("ArrowRight");
      assert.equal(await page.getByRole("slider").inputValue(), "250");
    }
  }
  await page.setViewportSize({ width: 390, height: 844 });
  for (let i = 0; i < 6; i++) {
    await nav.nth(i).click();
    if (i === 0 && process.argv[2])
      await page.screenshot({ path: "../../mobile.png" });
    await scan("Mobile " + i);
  }
  assert.deepEqual(problems, []);
} finally {
  await browser.close();
}

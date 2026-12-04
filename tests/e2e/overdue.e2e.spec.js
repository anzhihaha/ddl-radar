"use strict";

/**
 * Browser end-to-end suite for DDL Radar.
 *
 * Each case starts from a clean SQLite database and a fresh uvicorn process, so
 * the cases are independent and can be run in any order.  The browser binary is
 * detected instead of being hard-coded to Edge.
 */

const { spawn } = require("child_process");
const fs = require("fs");
const http = require("http");
const net = require("net");
const os = require("os");
const path = require("path");
const { chromium } = require("playwright-core");

const ROOT = path.resolve(__dirname, "../..");
const BROWSER_CANDIDATES = [
  process.env.DDL_RADAR_BROWSER,
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
  "/usr/bin/microsoft-edge",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
].filter(Boolean);

const tests = [];

function test(name, fn) {
  tests.push({ name, fn });
}

function browserExecutable() {
  for (const candidate of BROWSER_CANDIDATES) {
    if (fs.existsSync(candidate)) {
      return candidate;
    }
  }
  throw new Error(
    "No supported browser found. Set DDL_RADAR_BROWSER to an Edge/Chrome executable."
  );
}

function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.listen(0, "127.0.0.1", () => {
      const port = server.address().port;
      server.close(() => resolve(port));
    });
    server.on("error", reject);
  });
}

function request(url, options = {}) {
  return new Promise((resolve, reject) => {
    const req = http.request(url, options, (response) => {
      let body = "";
      response.setEncoding("utf8");
      response.on("data", (chunk) => {
        body += chunk;
      });
      response.on("end", () =>
        resolve({ status: response.statusCode, headers: response.headers, body })
      );
    });
    req.on("error", reject);
    if (options.body) {
      req.write(options.body);
    }
    req.end();
  });
}

function postJson(base, payload) {
  const body = JSON.stringify(payload);
  return request(`${base}/api/deadlines`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Content-Length": Buffer.byteLength(body),
    },
    body,
  });
}

async function waitForServer(base) {
  for (let index = 0; index < 80; index += 1) {
    try {
      const response = await request(`${base}/api/health`);
      if (response.status === 200) {
        return;
      }
    } catch (error) {
      // The server is still starting.
    }
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
  throw new Error("E2E server did not become ready");
}

async function startServer() {
  const port = await freePort();
  const base = `http://127.0.0.1:${port}`;
  const db = path.join(
    os.tmpdir(),
    `ddl-radar-e2e-${process.pid}-${Date.now()}-${Math.random().toString(16).slice(2)}.db`
  );
  const server = spawn(
    "python",
    ["-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", String(port)],
    {
      cwd: ROOT,
      env: { ...process.env, DDL_RADAR_DB: db },
      stdio: "ignore",
    }
  );

  const stopped = new Promise((resolve) => server.once("exit", resolve));

  await waitForServer(base);

  return {
    base,
    async stop() {
      server.kill("SIGTERM");
      await Promise.race([
        stopped,
        new Promise((resolve) => setTimeout(resolve, 5000)),
      ]);
      for (const suffix of ["", "-wal", "-shm"]) {
        try {
          fs.unlinkSync(`${db}${suffix}`);
        } catch (error) {
          // Best effort cleanup: SQLite may still hold the file briefly.
        }
      }
    },
  };
}

async function addDeadline(page, { title, course, due }) {
  await page.fill("#taskTitle", title);
  await page.fill("#taskCourse", course);
  await page.fill("#dueAt", due);
  await page.click("#addButton");
  await page.waitForFunction(
    (expected) =>
      Array.from(document.querySelectorAll(".deadline-card .card-title")).some(
        (element) => element.textContent === expected
      ),
    title
  );
}

test("adds a deadline and plots it on the course radar", async ({ page, base }) => {
  await page.goto(base, { waitUntil: "domcontentloaded" });

  await addDeadline(page, {
    title: "算法实验报告",
    course: "算法设计",
    due: "2030-01-01T12:00",
  });

  if ((await page.locator(".deadline-card").count()) !== 1) {
    throw new Error("expected one deadline card");
  }
  if ((await page.locator(".deadline-card .badge-text").textContent()) !== "待办") {
    throw new Error("future deadline should be marked 待办");
  }
  if ((await page.locator("#radarDots .radar-dot").count()) !== 1) {
    throw new Error("radar should plot one dot");
  }
  if (!(await page.locator("#listCount").textContent()).includes("1 个目标")) {
    throw new Error("list count should report one target");
  }
});

test("renders an HTML title as literal text without executing it", async ({
  page,
  base,
}) => {
  await page.goto(base, { waitUntil: "domcontentloaded" });
  const unsafeTitle =
    '<b>XSS 安全测试</b><img src=x onerror="window.__xss = 1">';

  await addDeadline(page, {
    title: unsafeTitle,
    course: "安全测试",
    due: "2031-01-01T12:00",
  });

  const cardTitle = page.locator(".deadline-card .card-title", {
    hasText: "XSS 安全测试",
  });
  if ((await cardTitle.textContent()) !== unsafeTitle) {
    throw new Error("XSS title was not rendered as literal text");
  }
  if ((await cardTitle.locator("b, img").count()) !== 0) {
    throw new Error("XSS title was parsed as HTML");
  }
  if ((await page.evaluate(() => window.__xss)) !== undefined) {
    throw new Error("XSS title executed script");
  }
});

test("filters by overdue state, course and keyword together", async ({
  page,
  base,
}) => {
  await page.goto(base, { waitUntil: "domcontentloaded" });

  await addDeadline(page, {
    title: "筛选-逾期任务",
    course: "筛选课程",
    due: "2020-01-01T12:00",
  });
  await addDeadline(page, {
    title: "筛选-未来任务",
    course: "筛选课程",
    due: "2030-01-01T12:00",
  });

  await page.click("#overdueFilter");
  await page.waitForFunction(
    () => document.querySelectorAll(".deadline-card").length === 1
  );
  if (
    (await page.locator(".deadline-card .card-title").textContent()) !==
    "筛选-逾期任务"
  ) {
    throw new Error("overdue filter kept the wrong card");
  }
  if ((await page.locator("#overdueFilter").getAttribute("aria-pressed")) !== "true") {
    throw new Error("overdue filter aria-pressed was not true");
  }
  if (!(await page.locator("#listCount").textContent()).includes("1 / 2")) {
    throw new Error("overdue filter count did not show 1 / 2");
  }

  await page.selectOption("#courseFilter", "筛选课程");
  await page.fill("#searchInput", "未来");
  if (!(await page.locator("#searchEmptyState").isVisible())) {
    throw new Error("combined filters should show the empty state");
  }

  await page.click("#searchEmptyClear");
  await page.waitForFunction(
    () => document.querySelectorAll(".deadline-card").length === 2
  );
});

test("sorts by due time and toggles the direction", async ({ page, base }) => {
  await page.goto(base, { waitUntil: "domcontentloaded" });

  await addDeadline(page, {
    title: "排序-较早",
    course: "排序课程",
    due: "2028-01-01T12:00",
  });
  await addDeadline(page, {
    title: "排序-较晚",
    course: "排序课程",
    due: "2029-01-01T12:00",
  });

  if (
    (await page.locator(".deadline-card .card-title").first().textContent()) !==
    "排序-较早"
  ) {
    throw new Error("default order should be earliest first");
  }

  await page.click("#sortButton");
  if (
    (await page.locator(".deadline-card .card-title").first().textContent()) !==
    "排序-较晚"
  ) {
    throw new Error("sort toggle should put the latest first");
  }

  await page.click("#sortButton");
  if (
    (await page.locator(".deadline-card .card-title").first().textContent()) !==
    "排序-较早"
  ) {
    throw new Error("second toggle should restore the earliest order");
  }
});

test("deletes a deadline and restores it with undo", async ({ page, base }) => {
  await page.goto(base, { waitUntil: "domcontentloaded" });

  await addDeadline(page, {
    title: "待撤销的 DDL",
    course: "撤销课程",
    due: "2030-06-01T12:00",
  });

  await page.locator(".delete-button").first().click();
  await page.waitForFunction(() =>
    document.querySelector("#toast")?.classList.contains("is-visible")
  );
  await page.waitForFunction(
    () => document.querySelectorAll(".deadline-card").length === 0
  );

  await page.click("#undoButton");
  await page.waitForFunction(
    () => document.querySelectorAll(".deadline-card").length === 1
  );
  if (
    (await page.locator(".deadline-card .card-title").textContent()) !==
    "待撤销的 DDL"
  ) {
    throw new Error("undo restored the wrong deadline");
  }
});

test("shows aggregated semester statistics on the stats page", async ({
  page,
  base,
}) => {
  const now = Date.now();
  await postJson(base, {
    title: "统计-逾期",
    course: "统计课程",
    due: now - 60_000,
  });
  await postJson(base, {
    title: "统计-待办",
    course: "统计课程",
    due: now + 10 * 24 * 60 * 60 * 1000,
  });

  await page.goto(`${base}/stats`, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(
    () => document.querySelector("#statTotal")?.textContent === "2"
  );

  if ((await page.locator("#statOverdue").textContent()) !== "1") {
    throw new Error("stats page did not report one overdue task");
  }
  if ((await page.locator("#statSoonSafe").textContent()) !== "0 / 1") {
    throw new Error("stats page did not split 3-day and safe buckets");
  }
  if (!(await page.locator("#courseStats").textContent()).includes("统计课程")) {
    throw new Error("stats page did not list the course totals");
  }
});

test("refreshes semester statistics from the button", async ({ page, base }) => {
  const now = Date.now();
  await postJson(base, {
    title: "刷新-逾期",
    course: "刷新课程",
    due: now - 60_000,
  });
  await postJson(base, {
    title: "刷新-待办",
    course: "刷新课程",
    due: now + 10 * 24 * 60 * 60 * 1000,
  });

  await page.goto(`${base}/stats`, { waitUntil: "domcontentloaded" });
  await page.waitForFunction(
    () => document.querySelector("#statTotal")?.textContent === "2"
  );

  const button = page.locator("#statsRefresh");
  if ((await button.getAttribute("aria-label")) !== "重新加载统计数据") {
    throw new Error("refresh button is missing its aria-label");
  }
  if (!(await button.isVisible())) {
    throw new Error("refresh button is not visible");
  }

  await postJson(base, {
    title: "刷新-新增",
    course: "刷新课程",
    due: now + 20 * 24 * 60 * 60 * 1000,
  });

  await button.focus();
  await page.keyboard.press("Enter");
  await page.waitForFunction(
    () => document.querySelector("#statTotal")?.textContent === "3"
  );

  if ((await page.locator("#statOverdue").textContent()) !== "1") {
    throw new Error("refresh changed the overdue count");
  }
  if (!(await page.locator("#courseStats").textContent()).includes("刷新课程")) {
    throw new Error("refresh lost the course totals");
  }
  if (await page.locator("#statsRefreshError").isVisible()) {
    throw new Error("refresh error should be cleared after success");
  }
});

test("exports an iCalendar feed with one event per deadline", async ({ base }) => {
  await postJson(base, {
    title: "导出,任务",
    course: "导出课程",
    due: 1_900_000_000_000,
  });

  const response = await request(`${base}/api/export.ics`);
  if (response.status !== 200) {
    throw new Error(`expected 200 from export, got ${response.status}`);
  }
  if (!response.headers["content-type"].startsWith("text/calendar")) {
    throw new Error("export content type is not text/calendar");
  }
  if (!response.body.includes("BEGIN:VCALENDAR")) {
    throw new Error("calendar header missing");
  }
  if (response.body.split("BEGIN:VEVENT").length - 1 !== 1) {
    throw new Error("expected exactly one calendar event");
  }
  if (!response.body.includes("SUMMARY:导出\\,任务")) {
    throw new Error("calendar summary was not escaped");
  }
});

test("recovers from a form validation error", async ({ page, base }) => {
  await page.goto(base, { waitUntil: "domcontentloaded" });

  await page.click("#addButton");
  await page.waitForFunction(() =>
    document.querySelector("#formError")?.classList.contains("is-visible")
  );

  await addDeadline(page, {
    title: "校验后恢复",
    course: "校验课程",
    due: "2030-03-01T12:00",
  });

  if (await page.locator("#formError").isVisible()) {
    throw new Error("form error should be cleared after a successful add");
  }
});

async function main() {
  const browser = await chromium.launch({
    executablePath: browserExecutable(),
    headless: true,
  });
  let failures = 0;

  for (const { name, fn } of tests) {
    const server = await startServer();
    const context = await browser.newContext({
      viewport: { width: 1440, height: 1000 },
    });
    const page = await context.newPage();

    try {
      await fn({ page, base: server.base });
      console.log(`ok - ${name}`);
    } catch (error) {
      failures += 1;
      console.error(`not ok - ${name}`);
      console.error(error);
    } finally {
      await context.close();
      await server.stop();
    }
  }

  await browser.close();

  if (failures > 0) {
    throw new Error(`${failures} of ${tests.length} browser tests failed`);
  }

  console.log(`E2E browser suite passed (${tests.length} tests)`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});

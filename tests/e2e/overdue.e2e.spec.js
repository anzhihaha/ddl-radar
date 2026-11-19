"use strict";

const { spawn } = require("child_process");
const fs = require("fs");
const http = require("http");
const net = require("net");
const os = require("os");
const path = require("path");
const { chromium } = require("playwright-core");

const ROOT = path.resolve(__dirname, "../..");
const EDGE = "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const DB = path.join(os.tmpdir(), `ddl-radar-e2e-${Date.now()}.db`);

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

function get(url) {
  return new Promise((resolve, reject) => {
    http.get(url, (response) => {
      response.resume();
      response.on("end", () => resolve(response.statusCode));
    }).on("error", reject);
  });
}

async function waitForServer(base) {
  for (let index = 0; index < 80; index += 1) {
    try {
      if ((await get(`${base}/api/health`)) === 200) return;
    } catch (error) {
      // server is still starting
    }
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
  throw new Error("E2E server did not become ready");
}

async function main() {
  const port = await freePort();
  const base = `http://127.0.0.1:${port}`;
  const server = spawn(
    "python",
    ["-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", String(port)],
    {
      cwd: ROOT,
      env: { ...process.env, DDL_RADAR_DB: DB },
      stdio: "ignore",
    }
  );

  let browser;
  try {
    await waitForServer(base);
    browser = await chromium.launch({ executablePath: EDGE, headless: true });
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });

    await page.goto(base, { waitUntil: "networkidle" });
    await page.fill("#taskTitle", "E2E 逾期任务");
    await page.fill("#taskCourse", "E2E课程");
    await page.fill("#dueAt", "2020-01-01T12:00");
    await page.click("#addButton");
    await page.waitForFunction(() => document.querySelectorAll(".deadline-card").length === 1);

    await page.fill("#taskTitle", "E2E 未来任务");
    await page.fill("#taskCourse", "E2E课程");
    await page.fill("#dueAt", "2030-01-01T12:00");
    await page.click("#addButton");
    await page.waitForFunction(() => document.querySelectorAll(".deadline-card").length === 2);

    const unsafeTitle = '<b>XSS 安全测试</b><img src=x onerror="window.__xss = 1">';
    await page.fill("#taskTitle", unsafeTitle);
    await page.fill("#taskCourse", "E2E课程");
    await page.fill("#dueAt", "2031-01-01T12:00");
    await page.click("#addButton");
    await page.waitForFunction(() => document.querySelectorAll(".deadline-card").length === 3);

    const unsafeCardTitle = page.locator(".deadline-card .card-title", {
      hasText: "XSS 安全测试",
    });
    if ((await unsafeCardTitle.textContent()) !== unsafeTitle) {
      throw new Error("XSS title was not rendered as literal text");
    }
    if ((await unsafeCardTitle.locator("b, img").count()) !== 0) {
      throw new Error("XSS title was parsed as HTML");
    }
    if ((await page.evaluate(() => window.__xss)) !== undefined) {
      throw new Error("XSS title executed script");
    }

    await page.click("#overdueFilter");
    await page.waitForFunction(() => document.querySelectorAll(".deadline-card").length === 1);
    const visibleTitle = await page.locator(".deadline-card .card-title").textContent();
    if (visibleTitle !== "E2E 逾期任务") {
      throw new Error(`unexpected filtered card: ${visibleTitle}`);
    }
    if ((await page.locator("#overdueFilter").getAttribute("aria-pressed")) !== "true") {
      throw new Error("overdue filter aria-pressed was not true");
    }
    if (!(await page.locator("#listCount").textContent()).includes("1 / 3")) {
      throw new Error("overdue filter count did not show 1 / 3");
    }

    await page.selectOption("#courseFilter", "E2E课程");
    await page.fill("#searchInput", "未来");
    const emptyVisible = await page.locator("#searchEmptyState").isVisible();
    if (!emptyVisible) {
      throw new Error("combined overdue + course + search should show the empty state");
    }
    await page.click("#searchEmptyClear");
    await page.waitForFunction(() => document.querySelectorAll(".deadline-card").length === 3);

    await page.goto(`${base}/stats`, { waitUntil: "networkidle" });
    await page.waitForFunction(() => document.querySelector("#statTotal")?.textContent === "3");
    if ((await page.locator("#statOverdue").textContent()) !== "1") {
      throw new Error("stats page did not report one overdue task");
    }

    await page.goto(base, { waitUntil: "networkidle" });
    await page.locator(".delete-button").first().click();
    await page.waitForFunction(() =>
      document.querySelector("#toast")?.classList.contains("is-visible")
    );
    await page.click("#undoButton");
    await page.waitForFunction(() => document.querySelectorAll(".deadline-card").length === 3);

    console.log("E2E browser flow passed");
  } finally {
    if (browser) await browser.close();
    server.kill("SIGTERM");
    try {
      fs.unlinkSync(DB);
    } catch (error) {
      // best effort cleanup
    }
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});

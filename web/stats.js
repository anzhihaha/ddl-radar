"use strict";

(() => {
  const api = window.DDLRadarApi || {};
  const ui = window.DDLRadarUi || {};
  const { fetchStats } = api;
  const { setText } = ui;

  const $ = (id) => document.querySelector(`#${id}`);
  let booted = false;
  let refreshBound = false;
  let loadSequence = 0;

  function setError(element, message, inline = false) {
    if (!element) {
      return;
    }

    element.textContent = message;
    element.classList.toggle("is-visible", Boolean(message));

    if (inline) {
      element.hidden = !message;
    }
  }

  function computeBarPercent(value, total) {
    if (!(total > 0)) {
      return 0;
    }

    return Math.min(100, Math.max(0, (value / total) * 100));
  }

  function setBar(id, value, total) {
    const element = $(id);
    if (!element) {
      return;
    }

    element.style.width = `${computeBarPercent(value, total)}%`;
    setText($(`${id}Value`), String(value));
  }

  function renderCourseRows(byCourse) {
    const container = $("courseStats");
    const fragment = document.createDocumentFragment();

    if (!byCourse.length) {
      const empty = document.createElement("p");
      empty.className = "stats-note";
      empty.textContent = "还没有 DDL，先去雷达添加一个目标。";
      fragment.appendChild(empty);
    } else {
      for (const course of byCourse) {
        const row = document.createElement("div");
        row.className = "course-row";

        const name = document.createElement("span");
        name.textContent = course.name;

        const count = document.createElement("strong");
        count.textContent = String(course.count);

        row.append(name, count);
        fragment.appendChild(row);
      }
    }

    container.replaceChildren(fragment);
  }

  async function loadStats(errorElement = $("statsError")) {
    const sequence = ++loadSequence;

    try {
      if (typeof fetchStats !== "function") {
        throw new Error("统计接口未就绪");
      }

      const stats = await fetchStats();
      if (sequence !== loadSequence) {
        return;
      }

      setText($("statTotal"), String(stats.total));
      setText($("statOverdue"), String(stats.overdue));
      setText($("statCritical"), String(stats.critical));
      setText($("statSoonSafe"), `${stats.soon} / ${stats.safe}`);

      renderCourseRows(stats.by_course);

      setBar("barOverdue", stats.overdue, stats.total);
      setBar("barCritical", stats.critical, stats.total);
      setBar("barSoon", stats.soon, stats.total);
      setBar("barSafe", stats.safe, stats.total);

      setError($("statsError"), "");
      setError($("statsRefreshError"), "", true);
    } catch (exception) {
      if (sequence !== loadSequence) {
        return;
      }

      console.error("DDL Radar stats: load failed.", exception);
      const isRefresh = errorElement === $("statsRefreshError");
      const message = exception && exception.message
        ? exception.message
        : "未知错误";
      const retryHint = isRefresh
        ? "可再次点击“刷新”重试。"
        : "请点击“刷新”重试。";

      setError(
        errorElement,
        `无法加载统计：${message}。${retryHint}`,
        isRefresh
      );
    }
  }

  function bindRefresh() {
    const button = $("statsRefresh");
    if (!button || refreshBound) {
      return;
    }

    refreshBound = true;
    button.addEventListener("click", () => {
      if (button.disabled) {
        return;
      }

      const idleLabel = button.textContent;
      button.disabled = true;
      button.setAttribute("aria-busy", "true");
      button.textContent = "刷新中…";
      setError($("statsError"), "");
      loadStats($("statsRefreshError")).finally(() => {
        button.disabled = false;
        button.setAttribute("aria-busy", "false");
        button.textContent = idleLabel;
      });
    });
  }

  function boot() {
    if (booted) {
      return;
    }

    booted = true;
    bindRefresh();
    loadStats();
  }

  window.DDLRadarStats = {
    loadStats,
    bindRefresh,
    computeBarPercent,
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot, { once: true });
  } else {
    boot();
  }
})();

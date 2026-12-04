"use strict";

(() => {
  const { fetchStats } = window.DDLRadarApi;
  const { setText } = window.DDLRadarUi;

  const $ = (id) => document.querySelector(`#${id}`);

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

  function setBar(id, value, total) {
    const element = $(id);
    if (!element) {
      return;
    }

    const percent = total > 0 ? Math.min(100, (value / total) * 100) : 0;
    element.style.width = `${percent}%`;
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
    try {
      const stats = await fetchStats();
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
      console.error("DDL Radar stats: load failed.", exception);
      setError(
        errorElement,
        `无法加载统计：${exception.message}`,
        errorElement === $("statsRefreshError")
      );
    }
  }

  function bindRefresh() {
    const button = $("statsRefresh");
    if (!button) {
      return;
    }

    button.addEventListener("click", () => {
      button.disabled = true;
      loadStats($("statsRefreshError")).finally(() => {
        button.disabled = false;
      });
    });
  }

  function start() {
    bindRefresh();
    loadStats();
  }

  window.DDLRadarStats = {
    loadStats,
    bindRefresh,
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();

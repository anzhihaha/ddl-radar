    "use strict";

    (() => {
      const $ = (id) => document.querySelector(`#${id}`);

      function setText(id, value) {
        const element = $(id);
        if (element) element.textContent = String(value);
      }

      function setBar(id, value, total) {
        const element = $(id);
        if (!element) return;
        const percent = total > 0 ? Math.min(100, (value / total) * 100) : 0;
        element.style.width = `${percent}%`;
        setText(`${id}Value`, value);
      }

      async function loadStats() {
        const error = $("statsError");
        try {
          const response = await fetch("/api/stats", { cache: "no-store" });
          if (!response.ok) throw new Error(`HTTP ${response.status}`);
          const stats = await response.json();
          setText("statTotal", stats.total);
          setText("statOverdue", stats.overdue);
          setText("statCritical", stats.critical);
          setText("statSoonSafe", `${stats.soon} / ${stats.safe}`);

          const courseList = $("courseStats");
          courseList.replaceChildren();
          if (!stats.by_course.length) {
            const empty = document.createElement("p");
            empty.className = "stats-note";
            empty.textContent = "还没有 DDL，先去雷达添加一个目标。";
            courseList.appendChild(empty);
          } else {
            for (const course of stats.by_course) {
              const row = document.createElement("div");
              row.className = "course-row";
              const name = document.createElement("span");
              name.textContent = course.name;
              const count = document.createElement("strong");
              count.textContent = String(course.count);
              row.append(name, count);
              courseList.appendChild(row);
            }
          }

          setBar("barOverdue", stats.overdue, stats.total);
          setBar("barCritical", stats.critical, stats.total);
          setBar("barSoon", stats.soon, stats.total);
          setBar("barSafe", stats.safe, stats.total);
          error.textContent = "";
        } catch (exc) {
          console.error("DDL Radar stats: load failed.", exc);
          error.textContent = "无法加载统计，请确认后端已启动。";
        }
      }

      loadStats();
    })();
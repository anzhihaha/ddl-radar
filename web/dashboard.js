"use strict";

/**
 * Time-sensitive dashboard readouts: the next-deadline card, the summary
 * counters and the today label.  DOM nodes and helpers are injected through
 * setContext, so this module owns no task data and stays easy to test with a
 * small fake DOM.
 */
(() => {
  let ctx = null;
  let lastTodayKey = "";

  function setContext(value) {
    ctx = value;
    lastTodayKey = "";
  }

  function updateNextCard(now) {
    const {
      els,
      state,
      getStatus,
      describeDuration,
      formatDateTimeLabel,
      formatClock,
      formatLongCountdown,
      setText,
    } = ctx;

    if (state.items.length === 0) {
      els.nextCard.dataset.status = "empty";
      setText(els.nextLabel, "下一个 DDL");
      setText(els.nextCountdown, "STANDBY");
      setText(els.nextName, "添加第一个 DDL，雷达开始扫描。");
      setText(els.nextWhen, "");
      setText(els.signalText, "待命");
      return;
    }

    const nextItem = state.items.reduce((earliest, item) =>
      item.due < earliest.due ? item : earliest
    );
    const remaining = nextItem.due - now;
    const status = getStatus(nextItem.due, now);

    els.nextCard.dataset.status = status;
    setText(els.nextName, nextItem.title);
    setText(
      els.nextWhen,
      `${nextItem.course || "未分类"} · 截止于 ${formatDateTimeLabel(nextItem.due, now)}`
    );

    if (status === "overdue") {
      const overdueFor = now - nextItem.due;
      setText(els.nextLabel, "最近的 DDL 已逾期");
      setText(
        els.nextCountdown,
        overdueFor < 60 * 1000
          ? "刚刚逾期"
          : `逾期 ${describeDuration(overdueFor)}`
      );
      setText(els.signalText, "已逾期");
      return;
    }

    setText(els.nextLabel, "距下一个 DDL");

    if (status === "critical") {
      setText(els.nextCountdown, formatClock(remaining));
      setText(els.signalText, "告急");
      return;
    }

    setText(els.nextCountdown, formatLongCountdown(remaining));
    setText(els.signalText, status === "soon" ? "临近" : "扫描中");
  }

  function getRadarTitle(counts) {
    const alertCount = counts.critical + counts.overdue;
    return `${alertCount > 0 ? `(${alertCount}) ` : ""}DDL Radar · 截止日期雷达`;
  }

  function setParentActive(element, active) {
    if (element && element.parentElement) {
      element.parentElement.dataset.active = String(active);
    }
  }

  function updateStats(now) {
    const { els, state, countUrgency, setText, setTitle } = ctx;
    const counts = countUrgency(state.items, now);

    if (els.statOpen) {
      setText(els.statOpen, String(counts.total));
    }
    if (els.statUrgent) {
      setText(els.statUrgent, String(counts.critical));
    }
    if (els.statOverdue) {
      setText(els.statOverdue, String(counts.overdue));
    }
    if (els.overdueFilterCount) {
      setText(els.overdueFilterCount, String(counts.overdue));
    }
    if (els.overdueFilter) {
      els.overdueFilter.disabled = counts.overdue === 0 && !state.overdueOnly;
      els.overdueFilter.setAttribute(
        "aria-pressed",
        String(state.overdueOnly)
      );
    }

    setParentActive(els.statUrgent, counts.critical > 0);
    setParentActive(els.statOverdue, counts.overdue > 0);

    setTitle(getRadarTitle(counts));
  }

  function updateToday(now) {
    const { els, formatTodayLabel, setText } = ctx;
    const date = new Date(now);
    const key = `${date.getFullYear()}-${date.getMonth()}-${date.getDate()}`;

    if (key === lastTodayKey) {
      return;
    }

    lastTodayKey = key;
    setText(els.todayLabel, formatTodayLabel(now));
  }

  window.DDLRadarDashboard = {
    setContext,
    updateNextCard,
    updateStats,
    updateToday,
    getRadarTitle,
  };
})();

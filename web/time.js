"use strict";

/**
 * Pure time and countdown helpers shared by the radar, the card list and the
 * statistics page.  Nothing in this module touches the DOM, so it can be
 * exercised directly from Node in the unit tests.
 */
(() => {
  const DAY_MS = 24 * 60 * 60 * 1000;
  const WEEKDAYS = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"];

  // Status buckets.  Keep the boundaries in one place so the list, the radar
  // and the statistics page cannot drift apart.
  const STATUS_BOUNDARIES = {
    critical: DAY_MS,
    soon: 3 * DAY_MS,
  };

  function pad2(value) {
    return String(value).padStart(2, "0");
  }

  function getStatus(due, now) {
    const remaining = due - now;

    if (remaining <= 0) {
      return "overdue";
    }
    if (remaining <= STATUS_BOUNDARIES.critical) {
      return "critical";
    }
    if (remaining <= STATUS_BOUNDARIES.soon) {
      return "soon";
    }
    return "safe";
  }

  function describeDuration(milliseconds) {
    const totalMinutes = Math.floor(milliseconds / (60 * 1000));

    if (totalMinutes < 1) {
      return "不到 1 分钟";
    }

    const days = Math.floor(totalMinutes / 1440);
    const hours = Math.floor((totalMinutes % 1440) / 60);
    const minutes = totalMinutes % 60;

    if (days > 0) {
      return `${days} 天${hours > 0 ? ` ${hours} 小时` : ""}`;
    }

    if (hours > 0) {
      return `${hours} 小时${minutes > 0 ? ` ${minutes} 分` : ""}`;
    }

    return `${minutes} 分钟`;
  }

  function getRelativeLabel(due, now, status) {
    if (status === "overdue") {
      const overdueFor = now - due;
      return overdueFor < 60 * 1000
        ? "刚刚逾期"
        : `已逾期 ${describeDuration(overdueFor)}`;
    }

    const remaining = due - now;
    if (remaining < 60 * 1000) {
      return "只剩不到 1 分钟";
    }

    const duration = describeDuration(remaining);
    return status === "critical" ? `只剩 ${duration}` : `还有 ${duration}`;
  }

  function getRemainingLabel(due, now) {
    const remaining = due - now;

    if (remaining <= 0) {
      const overdueFor = now - due;
      return overdueFor < 60 * 1000
        ? "刚刚逾期"
        : `已逾期 ${describeDuration(overdueFor)}`;
    }

    if (remaining < 60 * 1000) {
      return "剩不到 1 分钟";
    }

    return `剩 ${describeDuration(remaining)}`;
  }

  function formatClock(milliseconds) {
    const totalSeconds = Math.max(0, Math.floor(milliseconds / 1000));
    const hours = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = totalSeconds % 60;
    return `${pad2(hours)}:${pad2(minutes)}:${pad2(seconds)}`;
  }

  function formatLongCountdown(milliseconds) {
    const totalMinutes = Math.max(0, Math.floor(milliseconds / (60 * 1000)));
    const days = Math.floor(totalMinutes / 1440);
    const hours = Math.floor((totalMinutes % 1440) / 60);
    const minutes = totalMinutes % 60;
    return `${days}天 ${pad2(hours)}:${pad2(minutes)}`;
  }

  function formatDateTimeLabel(timestamp, now) {
    const date = new Date(timestamp);
    const showYear = date.getFullYear() !== new Date(now).getFullYear();
    return `${showYear ? `${date.getFullYear()}年` : ""}${date.getMonth() + 1}月${date.getDate()}日 ${WEEKDAYS[date.getDay()]} · ${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
  }

  function formatTodayLabel(now) {
    const date = new Date(now);
    return `${date.getFullYear()}.${pad2(date.getMonth() + 1)}.${pad2(date.getDate())} / ${WEEKDAYS[date.getDay()]}`;
  }

  function getDefaultDueValue(now = new Date()) {
    const date = new Date(now);
    date.setDate(date.getDate() + 1);
    date.setHours(23, 59, 0, 0);
    return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}T${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
  }

  function toLocalInputValue(timestamp) {
    const date = new Date(timestamp);
    return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}T${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
  }

  window.DDLRadarTime = {
    DAY_MS,
    WEEKDAYS,
    STATUS_BOUNDARIES,
    pad2,
    getStatus,
    describeDuration,
    getRelativeLabel,
    getRemainingLabel,
    formatClock,
    formatLongCountdown,
    formatDateTimeLabel,
    formatTodayLabel,
    getDefaultDueValue,
    toLocalInputValue,
  };
})();

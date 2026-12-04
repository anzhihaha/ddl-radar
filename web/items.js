"use strict";

/**
 * Deadline item helpers: API payload normalisation and the filtering /
 * sorting / urgency pipeline used by the list.  Depends on
 * `window.DDLRadarTime` for the shared urgency boundaries and on
 * `window.DDLRadarFilters` for matching rules; course aggregation lives in
 * `web/courses.js`.  No DOM or task state, so it runs directly in Node tests.
 */
(() => {
  function filters() {
    return window.DDLRadarFilters;
  }

  function timeUtils() {
    return window.DDLRadarTime;
  }

  function normalizeSearch(value) {
    return filters().normalizeSearch(value);
  }

  function normalizeApiItem(raw) {
    if (!raw || typeof raw !== "object") {
      return null;
    }

    const due = Number(raw.due);
    if (!Number.isFinite(due)) {
      return null;
    }

    const createdAt = Number(raw.createdAt);
    return {
      id: String(raw.id),
      title: String(raw.title || ""),
      course: String(raw.course || "未分类"),
      due,
      createdAt: Number.isFinite(createdAt) ? createdAt : Date.now(),
    };
  }

  function getSearchTokens(query) {
    return normalizeSearch(query).split(/\s+/).filter(Boolean);
  }

  function sortItems(items, direction) {
    const sign = direction === "desc" ? -1 : 1;
    return [...items].sort((a, b) => {
      const dueDifference = a.due - b.due;
      if (dueDifference !== 0) {
        return dueDifference * sign;
      }
      return a.createdAt - b.createdAt;
    });
  }

  /**
   * Apply course, overdue and keyword filters in the same order as the UI:
   * course -> overdue -> search.  Search tokens are AND-ed.
   */
  function filterItems(items, options = {}) {
    const {
      query = "",
      courseFilter = "",
      overdueOnly = false,
      now = Date.now(),
    } = options;
    const { matchesCourseFilter, matchesOverdueFilter, matchesSearch } =
      filters();
    const tokens = getSearchTokens(query);

    let result = items;

    if (courseFilter) {
      result = result.filter((item) => matchesCourseFilter(item, courseFilter));
    }

    if (overdueOnly) {
      result = result.filter((item) =>
        matchesOverdueFilter(item, now, overdueOnly)
      );
    }

    if (tokens.length > 0) {
      result = result.filter((item) => matchesSearch(item, tokens));
    }

    return result;
  }

  function countUrgency(items, now) {
    const counts = {
      total: items.length,
      overdue: 0,
      critical: 0,
      soon: 0,
      safe: 0,
    };
    // Reuse the single classification in time.js instead of re-deriving the
    // thresholds and comparison order here.
    const { getStatus } = timeUtils();

    for (const item of items) {
      counts[getStatus(item.due, now)] += 1;
    }

    return counts;
  }

  window.DDLRadarItems = {
    normalizeApiItem,
    getSearchTokens,
    sortItems,
    filterItems,
    countUrgency,
  };
})();

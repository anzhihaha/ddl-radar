"use strict";

/**
 * Deadline item helpers: API payload normalisation, course aggregation and the
 * filtering / sorting pipeline used by the list.  The module only depends on
 * `window.DDLRadarFilters`, which keeps the domain rules out of app.js and
 * makes them directly testable in Node.
 */
(() => {
  function filters() {
    return window.DDLRadarFilters;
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

  function normalizeCourseSummaries(raw) {
    if (!Array.isArray(raw)) {
      return [];
    }

    const byKey = new Map();

    for (const entry of raw) {
      const rawName =
        typeof entry === "string"
          ? entry
          : entry && typeof entry.name === "string"
            ? entry.name
            : "";
      const name = rawName.trim();
      const count =
        entry !== null &&
        typeof entry === "object" &&
        Number.isFinite(Number(entry.count))
          ? Number(entry.count)
          : 1;

      if (!name || count <= 0) {
        continue;
      }

      const key = normalizeSearch(name);
      const existing = byKey.get(key);

      if (existing) {
        existing.count += count;
      } else {
        byKey.set(key, { name, count });
      }
    }

    return [...byKey.values()].sort(
      (a, b) => b.count - a.count || a.name.localeCompare(b.name, "zh-CN")
    );
  }

  function deriveCourseSummaries(items) {
    return normalizeCourseSummaries(
      [...items].map((item) => ({
        name: item.course || "未分类",
        count: 1,
      }))
    );
  }

  function getCanonicalCourseName(items, name) {
    const trimmed = name.trim();
    const key = normalizeSearch(trimmed);
    const existing = items.find(
      (item) => normalizeSearch(item.course || "") === key
    );
    return existing ? existing.course : trimmed;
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
    const day = 24 * 60 * 60 * 1000;

    for (const item of items) {
      const remaining = item.due - now;
      if (remaining <= 0) {
        counts.overdue += 1;
      } else if (remaining <= day) {
        counts.critical += 1;
      } else if (remaining <= 3 * day) {
        counts.soon += 1;
      } else {
        counts.safe += 1;
      }
    }

    return counts;
  }

  window.DDLRadarItems = {
    normalizeApiItem,
    normalizeCourseSummaries,
    deriveCourseSummaries,
    getCanonicalCourseName,
    getSearchTokens,
    sortItems,
    filterItems,
    countUrgency,
  };
})();

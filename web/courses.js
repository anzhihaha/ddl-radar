"use strict";

/**
 * Course aggregation and canonicalisation helpers shared by the course filter
 * and the add form.  Depends on `window.DDLRadarFilters` for case-insensitive
 * keys; contains no DOM or task state, so it runs directly in the Node tests.
 */
(() => {
  function filters() {
    return window.DDLRadarFilters;
  }

  function normalizeSearch(value) {
    return filters().normalizeSearch(value);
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

  window.DDLRadarCourses = {
    normalizeCourseSummaries,
    deriveCourseSummaries,
    getCanonicalCourseName,
  };
})();

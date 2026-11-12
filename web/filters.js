"use strict";

(() => {
  function normalizeSearch(value) {
    return value.toLocaleLowerCase("zh-CN").normalize("NFKC");
  }

  function matchesSearch(item, tokens) {
    const haystack = normalizeSearch(`${item.title} ${item.course || ""}`);
    return tokens.every((token) => haystack.includes(token));
  }

  function matchesCourseFilter(item, courseFilter) {
    if (!courseFilter) {
      return true;
    }
    return normalizeSearch(item.course) === normalizeSearch(courseFilter);
  }

  function matchesOverdueFilter(item, now, overdueOnly) {
    return !overdueOnly || item.due <= now;
  }

  window.DDLRadarFilters = {
    normalizeSearch,
    matchesSearch,
    matchesCourseFilter,
    matchesOverdueFilter,
  };
})();

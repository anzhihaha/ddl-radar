"use strict";

/**
 * Copy for the filtered empty state. The key is the exact combination of the
 * three active filters, so the lookup preserves the precedence of the old
 * if/else chain without repeating it in render().
 */
(() => {
  const DEFAULT_HEADING = "没有找到匹配的 DDL";
  const CLEAR_ALL_FILTERS = "清除全部筛选";
  const CLEAR_SEARCH = "清空搜索";

  const COPY = {
    ocq: {
      heading: DEFAULT_HEADING,
      text: ({ courseFilter, query }) =>
        `课程「${courseFilter}」中没有包含「${query}」且已逾期的 DDL。`,
      clearLabel: CLEAR_ALL_FILTERS,
    },
    oc: {
      heading: "这门课没有已逾期的 DDL",
      text: ({ courseFilter }) =>
        `课程「${courseFilter}」下还没有已逾期的 DDL。`,
      clearLabel: CLEAR_ALL_FILTERS,
    },
    oq: {
      heading: "没有找到已逾期的 DDL",
      text: ({ query }) => `没有包含「${query}」且已逾期的 DDL。`,
      clearLabel: CLEAR_ALL_FILTERS,
    },
    o: {
      heading: "目前没有已逾期的 DDL",
      text: () => "所有 DDL 都还在截止时间之内。",
      clearLabel: CLEAR_ALL_FILTERS,
    },
    cq: {
      heading: DEFAULT_HEADING,
      text: ({ courseFilter, query }) =>
        `课程「${courseFilter}」中没有包含「${query}」的 DDL。`,
      clearLabel: CLEAR_ALL_FILTERS,
    },
    c: {
      heading: "这门课暂时没有 DDL",
      text: ({ courseFilter }) => `课程「${courseFilter}」下还没有 DDL。`,
      clearLabel: CLEAR_ALL_FILTERS,
    },
    q: {
      heading: DEFAULT_HEADING,
      text: ({ query }) =>
        `没有找到包含「${query}」的 DDL 或课程。换个关键词，或清空搜索。`,
      clearLabel: CLEAR_SEARCH,
    },
    "": {
      heading: DEFAULT_HEADING,
      text: () => "",
      clearLabel: CLEAR_SEARCH,
    },
  };

  function getKey({ overdueOnly, courseFilter, query }) {
    return `${overdueOnly ? "o" : ""}${courseFilter ? "c" : ""}${query ? "q" : ""}`;
  }

  function getEmptyStateCopy(filters = {}) {
    const key = getKey(filters);
    const entry = COPY[key];

    if (!entry) {
      throw new Error(`Unknown empty-state filter combination: ${key}`);
    }

    return {
      heading: entry.heading,
      text: entry.text(filters),
      clearLabel: entry.clearLabel,
    };
  }

  window.DDLRadarEmptyState = {
    getEmptyStateCopy,
  };
})();

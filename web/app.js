"use strict";

(() => {
  const {
    fetchDeadlines,
    fetchCourses,
    createRemoteDeadline,
    deleteRemoteDeadline,
  } = window.DDLRadarApi;
  const { normalizeSearch, matchesSearch } = window.DDLRadarFilters;
  const {
    getStatus,
    describeDuration,
    getRelativeLabel,
    formatClock,
    formatLongCountdown,
    formatDateTimeLabel,
    formatTodayLabel,
    getDefaultDueValue,
  } = window.DDLRadarTime;
  const {
    normalizeApiItem,
    normalizeCourseSummaries,
    deriveCourseSummaries,
    getCanonicalCourseName: canonicalCourseName,
    getSearchTokens: tokenizeSearch,
    sortItems,
    filterItems,
    countUrgency,
  } = window.DDLRadarItems;
  const {
    setText,
    prefersReducedMotion,
    isEditableTarget,
    showFormError: showFieldError,
    clearFormError: clearFieldError,
  } = window.DDLRadarUi;
  const { createToastController } = window.DDLRadarToast;

  const state = {
    items: [],
    sort: "asc",
    courseFilter: "",
    overdueOnly: false,
  };

  const els = {
    form: document.querySelector("#addForm"),
    addButton: document.querySelector("#addButton"),
    title: document.querySelector("#taskTitle"),
    course: document.querySelector("#taskCourse"),
    courseOptions: document.querySelector("#courseOptions"),
    dueAt: document.querySelector("#dueAt"),
    formError: document.querySelector("#formError"),
    list: document.querySelector("#deadlineList"),
    emptyState: document.querySelector("#emptyState"),
    emptyAdd: document.querySelector("#emptyAdd"),
    searchEmptyState: document.querySelector("#searchEmptyState"),
    searchEmptyHeading: document.querySelector("#searchEmptyHeading"),
    searchEmptyText: document.querySelector("#searchEmptyText"),
    searchEmptyClear: document.querySelector("#searchEmptyClear"),
    search: document.querySelector("#searchInput"),
    searchClear: document.querySelector("#searchClear"),
    searchHint: document.querySelector("#searchHint"),
    courseFilter: document.querySelector("#courseFilter"),
    overdueFilter: document.querySelector("#overdueFilter"),
    overdueFilterCount: document.querySelector("#overdueFilterCount"),
    listCount: document.querySelector("#listCount"),
    sortButton: document.querySelector("#sortButton"),
    sortLabel: document.querySelector("#sortLabel"),
    nextCard: document.querySelector("#nextCard"),
    nextLabel: document.querySelector("#nextLabel"),
    nextCountdown: document.querySelector("#nextCountdown"),
    nextName: document.querySelector("#nextName"),
    nextWhen: document.querySelector("#nextWhen"),
    signalText: document.querySelector("#signalText"),
    statOpen: document.querySelector("#statOpen"),
    statUrgent: document.querySelector("#statUrgent"),
    statOverdue: document.querySelector("#statOverdue"),
    todayLabel: document.querySelector("#todayLabel"),
    saveState: document.querySelector(".save-state"),
    saveText: document.querySelector("#saveText"),
    toast: document.querySelector("#toast"),
    toastMessage: document.querySelector("#toastMessage"),
    undoButton: document.querySelector("#undoButton"),
    radarStage: document.querySelector("#radarStage"),
    radarChart: document.querySelector("#radarChart"),
    radarRingLabels: document.querySelector("#radarRingLabels"),
    radarCourseLabels: document.querySelector("#radarCourseLabels"),
    radarDots: document.querySelector("#radarDots"),
    radarEmpty: document.querySelector("#radarEmpty"),
    radarReadout: document.querySelector("#radarReadout"),
    radarReadoutDot: document.querySelector("#radarReadoutDot"),
    radarReadoutCourse: document.querySelector("#radarReadoutCourse"),
    radarReadoutTitle: document.querySelector("#radarReadoutTitle"),
    radarReadoutTime: document.querySelector("#radarReadoutTime"),
    radarCourseCount: document.querySelector("#radarCourseCount"),
    radarCountCritical: document.querySelector("#radarCountCritical"),
    radarCountSoon: document.querySelector("#radarCountSoon"),
    radarCountOverdue: document.querySelector("#radarCountOverdue"),
    radarCountTotal: document.querySelector("#radarCountTotal"),
    radarCourseTotal: document.querySelector("#radarCourseTotal"),
  };

  let newlyAddedId = null;
  let pendingDelete = null;
  let lastTodayKey = "";
  let targetCardTimer = null;
  let courseSummaries = [];
  let courseSummariesRequestId = 0;

  const toast = createToastController({
    root: els.toast,
    messageElement: els.toastMessage,
    undoButton: els.undoButton,
    onHide() {
      pendingDelete = null;
    },
  });

  const radarContext = {
    els,
    state,
    normalizeSearch,
    matchesSearch,
    getSearchTokens,
    matchesCourseFilter,
    matchesOverdueFilter,
    getStatus,
    setText,
    describeDuration,
  };
  const cardsContext = {
    getStatus,
    getRelativeLabel,
    setText,
  };
  const eventsContext = {
    els,
    state,
    handleAdd,
    clearFormError,
    handleSort,
    focusComposer,
    locateDeadline,
    render,
    handleSearchKeydown,
    clearSearch,
    clearAllFilters,
    deleteItem,
    undoDelete,
    hideToast,
    isEditableTarget,
  };

  function getCourseGroups(items) {
    return window.DDLRadarRadar.getCourseGroups(items);
  }

  function renderRadar(groups, now) {
    return window.DDLRadarRadar.renderRadar(groups, now);
  }

  function updateRadarSummary(now) {
    return window.DDLRadarRadar.updateRadarSummary(now);
  }

  function refreshRadarReadout(now) {
    return window.DDLRadarRadar.refreshRadarReadout(now);
  }

  function applyRadarDotStatus(dot, item, now) {
    return window.DDLRadarRadar.applyRadarDotStatus(dot, item, now);
  }

  function createCard(item, now, courseMeta) {
    return window.DDLRadarCards.createCard(item, now, courseMeta);
  }

  function applyCardStatus(card, item, now) {
    return window.DDLRadarCards.applyCardStatus(card, item, now);
  }

  function bindEvents() {
    return window.DDLRadarEvents.bindEvents(eventsContext);
  }

  window.DDLRadarRadar.setContext(radarContext);
  window.DDLRadarCards.setContext(cardsContext);

  init();

  async function init() {
    els.dueAt.value = getDefaultDueValue();
    bindEvents();
    els.toast.inert = true;
    els.undoButton.hidden = true;
    setConnectionState("loading");
    render();

    try {
      const records = await fetchDeadlines();
      state.items = records.map(normalizeApiItem).filter(Boolean);
      setConnectionState("online");
    } catch (error) {
      console.error("DDL Radar: backend connection failed.", error);
      setConnectionState("offline");
      showMessageToast("无法连接后端，请先启动 FastAPI 服务。");
    }

    try {
      courseSummaries = normalizeCourseSummaries(await fetchCourses());
    } catch (error) {
      console.warn("DDL Radar: course list request failed; deriving locally.", error);
      courseSummaries = deriveCourseSummaries(state.items);
    }
    populateCourseFilter();

    render();
    tick();
    window.setInterval(tick, 1000);
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden) {
        tick();
      }
    });
  }

  async function refreshCourseSummaries() {
    const requestId = ++courseSummariesRequestId;

    try {
      const nextSummaries = normalizeCourseSummaries(await fetchCourses());
      if (requestId !== courseSummariesRequestId) {
        return;
      }
      courseSummaries = nextSummaries;
    } catch (error) {
      if (requestId !== courseSummariesRequestId) {
        return;
      }
      console.warn("DDL Radar: using locally derived course list.", error);
      courseSummaries = deriveCourseSummaries(state.items);
    }

    populateCourseFilter();
  }

  function populateCourseFilter() {
    const previous = state.courseFilter;
    const fragment = document.createDocumentFragment();
    const allOption = document.createElement("option");

    allOption.value = "";
    allOption.textContent = "全部课程";
    fragment.appendChild(allOption);

    for (const summary of courseSummaries) {
      const option = document.createElement("option");
      option.value = summary.name;
      option.textContent = `${summary.name} · ${summary.count}`;
      fragment.appendChild(option);
    }

    const matched = courseSummaries.find(
      (summary) => normalizeSearch(summary.name) === normalizeSearch(previous)
    );
    state.courseFilter = matched ? matched.name : "";

    els.courseFilter.replaceChildren(fragment);
    els.courseFilter.value = state.courseFilter;
    els.courseFilter.disabled = courseSummaries.length === 0;
  }

  function setConnectionState(status) {
    const isLoading = status === "loading";
    const isOffline = status === "offline";

    els.saveState.classList.toggle("is-loading", isLoading);
    els.saveState.classList.toggle("is-error", isOffline);
    setText(
      els.saveText,
      isLoading ? "正在连接后端…" : isOffline ? "后端连接失败" : "后端已连接"
    );
  }

  async function handleAdd(event) {
    event.preventDefault();
    clearFormError();

    const title = els.title.value.replace(/\s+/g, " ").trim();
    const course = els.course.value.replace(/\s+/g, " ").trim().slice(0, 32);

    if (!title) {
      showFormError("先给这个 DDL 起个名字。", els.title);
      return;
    }

    if (!course) {
      showFormError("写下它属于哪门课程，雷达会为这门课分一个扇区。", els.course);
      return;
    }

    if (!els.dueAt.value) {
      showFormError("再选一个截止时间。", els.dueAt);
      return;
    }

    const due = new Date(els.dueAt.value).getTime();
    if (!Number.isFinite(due)) {
      showFormError("这个截止时间看起来不太对，请重新选一个。", els.dueAt);
      return;
    }

    els.addButton.disabled = true;

    try {
      const created = normalizeApiItem(
        await createRemoteDeadline({
          title: title.slice(0, 100),
          course: canonicalCourseName(state.items, course),
          due,
        })
      );

      if (!created) {
        throw new Error("后端返回了无法识别的数据。");
      }

      state.items.push(created);
      newlyAddedId = created.id;
      // Clear every filter so the new deadline is visible immediately.
      els.search.value = "";
      state.courseFilter = "";
      state.overdueOnly = false;
      setConnectionState("online");
      await refreshCourseSummaries();
      render();

      els.title.value = "";
      els.title.focus({ preventScroll: true });
    } catch (error) {
      console.error("DDL Radar: create failed.", error);
      setConnectionState(error.status ? "online" : "offline");
      showFormError(`保存失败：${error.message}`, els.title);
    } finally {
      els.addButton.disabled = false;
    }
  }

  function handleSort() {
    state.sort = state.sort === "asc" ? "desc" : "asc";
    render();
  }

  async function deleteItem(id, restoreKeyboardFocus) {
    const index = state.items.findIndex((item) => item.id === id);
    if (index === -1) {
      return;
    }

    const removedItem = state.items[index];

    try {
      await deleteRemoteDeadline(id);
    } catch (error) {
      console.error("DDL Radar: delete failed.", error);
      setConnectionState(error.status ? "online" : "offline");
      showMessageToast(`删除失败：${error.message}`);
      return;
    }

    const currentIndex = state.items.findIndex((item) => item.id === id);
    if (currentIndex !== -1) {
      state.items.splice(currentIndex, 1);
    }

    setConnectionState("online");
    await refreshCourseSummaries();
    render();
    showUndoToast(removedItem);

    if (restoreKeyboardFocus) {
      const cards = Array.from(els.list.querySelectorAll(".deadline-card"));
      const nextCard = cards[Math.min(index, cards.length - 1)];
      let target;

      if (nextCard) {
        target = nextCard.querySelector(".delete-button");
      } else if (state.items.length > 0 && getSearchQuery()) {
        target = els.searchEmptyClear;
      } else {
        target = els.emptyAdd;
      }

      target?.focus();
    }
  }

  async function undoDelete() {
    if (!pendingDelete) {
      return;
    }

    const item = pendingDelete;
    els.undoButton.disabled = true;

    try {
      const recreated = normalizeApiItem(
        await createRemoteDeadline({
          title: item.title,
          course: item.course,
          due: item.due,
        })
      );

      if (!recreated) {
        throw new Error("后端返回了无法识别的数据。");
      }

      state.items.push(recreated);
      newlyAddedId = recreated.id;
      pendingDelete = null;
      setConnectionState("online");
      await refreshCourseSummaries();
      render();
      hideToast();
    } catch (error) {
      console.error("DDL Radar: undo failed.", error);
      setConnectionState(error.status ? "online" : "offline");
      showMessageToast(`撤销失败：${error.message}`);
    } finally {
      els.undoButton.disabled = false;
    }
  }

  function render() {
    const now = Date.now();
    const query = getSearchQuery();
    const courseFilter = state.courseFilter;
    const overdueOnly = state.overdueOnly;
    const hasItems = state.items.length > 0;
    const hasActiveFilter = Boolean(query || courseFilter || overdueOnly);
    const visibleItems = getVisibleItems(now);
    const noMatches = hasItems && hasActiveFilter && visibleItems.length === 0;
    const courseGroups = getCourseGroups(state.items);
    const courseMap = new Map(courseGroups.map((group) => [group.key, group]));
    const fragment = document.createDocumentFragment();

    for (const item of visibleItems) {
      const courseMeta =
        courseMap.get(normalizeSearch(item.course)) ||
        courseGroups[0] || {
          name: item.course,
          color: window.DDLRadarRadar.COURSE_PALETTE[0],
        };
      const card = createCard(item, now, courseMeta);
      if (item.id === newlyAddedId) {
        card.classList.add("is-new");
      }
      fragment.appendChild(card);
    }

    els.list.replaceChildren(fragment);
    els.list.hidden = visibleItems.length === 0;
    els.emptyState.hidden = hasItems;
    els.searchEmptyState.hidden = !noMatches;

    if (noMatches) {
      if (overdueOnly && courseFilter && query) {
        setText(els.searchEmptyHeading, "没有找到匹配的 DDL");
        setText(
          els.searchEmptyText,
          `课程「${courseFilter}」中没有包含「${query}」且已逾期的 DDL。`
        );
      } else if (overdueOnly && courseFilter) {
        setText(els.searchEmptyHeading, "这门课没有已逾期的 DDL");
        setText(
          els.searchEmptyText,
          `课程「${courseFilter}」下还没有已逾期的 DDL。`
        );
      } else if (overdueOnly && query) {
        setText(els.searchEmptyHeading, "没有找到已逾期的 DDL");
        setText(els.searchEmptyText, `没有包含「${query}」且已逾期的 DDL。`);
      } else if (overdueOnly) {
        setText(els.searchEmptyHeading, "目前没有已逾期的 DDL");
        setText(els.searchEmptyText, "所有 DDL 都还在截止时间之内。");
      } else if (courseFilter && query) {
        setText(els.searchEmptyHeading, "没有找到匹配的 DDL");
        setText(
          els.searchEmptyText,
          `课程「${courseFilter}」中没有包含「${query}」的 DDL。`
        );
      } else if (courseFilter) {
        setText(els.searchEmptyHeading, "这门课暂时没有 DDL");
        setText(els.searchEmptyText, `课程「${courseFilter}」下还没有 DDL。`);
      } else {
        setText(els.searchEmptyHeading, "没有找到匹配的 DDL");
        setText(
          els.searchEmptyText,
          `没有找到包含「${query}」的 DDL 或课程。换个关键词，或清空搜索。`
        );
      }
      setText(
        els.searchEmptyClear,
        overdueOnly || courseFilter ? "清除全部筛选" : "清空搜索"
      );
    } else {
      setText(els.searchEmptyHeading, "没有找到匹配的 DDL");
      setText(els.searchEmptyText, "");
    }

    els.listCount.textContent =
      hasActiveFilter && hasItems
        ? `${visibleItems.length} / ${state.items.length} 个目标`
        : `${state.items.length} 个目标`;
    els.sortButton.disabled = visibleItems.length < 2;
    els.sortButton.classList.toggle("is-desc", state.sort === "desc");
    const sortVisibleLabel =
      state.sort === "asc" ? "时间 · 最近优先" : "时间 · 最晚优先";
    els.sortLabel.textContent = sortVisibleLabel;
    els.sortButton.setAttribute(
      "aria-label",
      `${sortVisibleLabel}，点击切换为${state.sort === "asc" ? "最晚优先" : "最近优先"}`
    );

    updateCourseDatalist(courseGroups);
    renderRadar(courseGroups, now);
    syncSearchUi();
    newlyAddedId = null;
    updateToday(now);
    updateNextCard(now);
    updateStats(now);
    updateRadarSummary(now);
  }

  function getVisibleItems(now = Date.now()) {
    const sortedItems = sortItems(state.items, state.sort);
    return filterItems(sortedItems, {
      query: getSearchQuery(),
      courseFilter: state.courseFilter,
      overdueOnly: state.overdueOnly,
      now,
    });
  }

  function getSearchTokens() {
    return tokenizeSearch(getSearchQuery());
  }

  function matchesCourseFilter(item) {
    return window.DDLRadarFilters.matchesCourseFilter(
      item,
      state.courseFilter
    );
  }

  function matchesOverdueFilter(item, now) {
    return window.DDLRadarFilters.matchesOverdueFilter(
      item,
      now,
      state.overdueOnly
    );
  }

  function getSearchQuery() {
    return els.search.value.trim();
  }

  function syncSearchUi() {
    const hasValue = els.search.value.length > 0;
    els.searchClear.hidden = !hasValue;
    els.searchHint.hidden = hasValue;
  }

  function clearSearch({ focus = true } = {}) {
    els.search.value = "";
    syncSearchUi();
    render();

    if (focus) {
      els.search.focus();
    }
  }

  function clearAllFilters({ focus = true } = {}) {
    els.search.value = "";
    state.courseFilter = "";
    state.overdueOnly = false;
    els.courseFilter.value = "";
    els.overdueFilter.setAttribute("aria-pressed", "false");
    syncSearchUi();
    render();

    if (focus) {
      els.search.focus();
    }
  }

  function handleSearchKeydown(event) {
    if (event.key !== "Escape") {
      return;
    }

    event.stopPropagation();

    if (els.search.value) {
      clearSearch();
    } else {
      els.search.blur();
    }
  }

  function updateCourseDatalist(groups) {
    const fragment = document.createDocumentFragment();

    for (const group of groups) {
      if (group.name === "未分类") {
        continue;
      }

      const option = document.createElement("option");
      option.value = group.name;
      fragment.appendChild(option);
    }

    els.courseOptions.replaceChildren(fragment);
  }

  function locateDeadline(id) {
    let card = findDeadlineCard(id);

    if (!card && (getSearchQuery() || state.courseFilter || state.overdueOnly)) {
      clearAllFilters({ focus: false });
      card = findDeadlineCard(id);
    }

    if (!card) {
      return;
    }

    window.clearTimeout(targetCardTimer);
    for (const target of els.list.querySelectorAll(".deadline-card.is-target")) {
      target.classList.remove("is-target");
    }

    card.classList.add("is-target");
    card.focus({ preventScroll: true });
    card.scrollIntoView({
      behavior: prefersReducedMotion() ? "auto" : "smooth",
      block: "center",
    });

    targetCardTimer = window.setTimeout(() => {
      card.classList.remove("is-target");
      targetCardTimer = null;
    }, 1800);
  }

  function findDeadlineCard(id) {
    for (const card of els.list.children) {
      if (card.dataset.id === id) {
        return card;
      }
    }
    return null;
  }

  function tick() {
    const now = Date.now();

    for (const card of els.list.children) {
      const item = state.items.find((entry) => entry.id === card.dataset.id);
      if (item) {
        applyCardStatus(card, item, now);
      }
    }

    for (const dot of els.radarDots.children) {
      const item = state.items.find((entry) => entry.id === dot.dataset.id);
      if (item) {
        applyRadarDotStatus(dot, item, now);
      }
    }

    updateToday(now);
    updateNextCard(now);
    updateStats(now);
    updateRadarSummary(now);
    refreshRadarReadout(now);
  }

  function updateNextCard(now) {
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

  function updateStats(now) {
    const counts = countUrgency(state.items, now);

    setText(els.statOpen, String(counts.total));
    setText(els.statUrgent, String(counts.critical));
    setText(els.statOverdue, String(counts.overdue));
    setText(els.overdueFilterCount, String(counts.overdue));
    els.overdueFilter.disabled = counts.overdue === 0 && !state.overdueOnly;
    els.overdueFilter.setAttribute(
      "aria-pressed",
      String(state.overdueOnly)
    );

    els.statUrgent.parentElement.dataset.active = String(counts.critical > 0);
    els.statOverdue.parentElement.dataset.active = String(counts.overdue > 0);

    const alertCount = counts.critical + counts.overdue;
    const nextTitle = `${alertCount > 0 ? `(${alertCount}) ` : ""}DDL Radar · 截止日期雷达`;
    if (document.title !== nextTitle) {
      document.title = nextTitle;
    }
  }

  function updateToday(now) {
    const date = new Date(now);
    const key = `${date.getFullYear()}-${date.getMonth()}-${date.getDate()}`;

    if (key === lastTodayKey) {
      return;
    }

    lastTodayKey = key;
    setText(els.todayLabel, formatTodayLabel(now));
  }

  function focusComposer() {
    els.title.scrollIntoView({
      behavior: prefersReducedMotion() ? "auto" : "smooth",
      block: "center",
    });
    window.setTimeout(
      () => els.title.focus({ preventScroll: true }),
      prefersReducedMotion() ? 0 : 260
    );
  }

  function showUndoToast(item) {
    pendingDelete = item;
    const shortTitle =
      item.title.length > 18 ? `${item.title.slice(0, 18)}…` : item.title;
    toast.show(`已删除「${shortTitle}」`, { canUndo: true, duration: 6000 });
  }

  function showMessageToast(message) {
    pendingDelete = null;
    toast.show(message, { canUndo: false, duration: 5000 });
  }

  function hideToast() {
    toast.hide();
  }

  function showFormError(message, field) {
    showFieldError(els.formError, message, field);
  }

  function clearFormError() {
    clearFieldError(els.formError, [els.title, els.course, els.dueAt]);
  }
})();

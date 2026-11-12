"use strict";

(() => {
  const API_BASE = "/api/deadlines";
  const COURSES_API = "/api/courses";
  const DAY_MS = 24 * 60 * 60 * 1000;
  const WEEKDAYS = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"];
  const STATUSES = ["overdue", "critical", "soon", "safe"];
  const BADGE_LABELS = {
    overdue: "已逾期",
    critical: "24 小时内",
    soon: "3 天内",
    safe: "待办",
  };
  const RADAR_CENTER = 200;
  const RADAR_RADIUS = 154;
  const RADAR_VIEWBOX = 400;
  const RADAR_COURSE_LABEL_RADIUS_PX = 184;
  const RADAR_RINGS = [
    { key: "24h", label: "24 小时", fraction: 0.32 },
    { key: "3d", label: "3 天", fraction: 0.56 },
    { key: "7d", label: "7 天", fraction: 0.78 },
    { key: "14d", label: "14 天", fraction: 1 },
  ];
  const COURSE_PALETTE = [
    "#b6492a",
    "#39757b",
    "#806396",
    "#7d863f",
    "#b57b27",
    "#98556f",
    "#44735a",
    "#5b6f86",
    "#936436",
    "#5d7f8b",
    "#9a5d4d",
    "#61734a",
  ];
  const CLOCK_ICON = `
    <svg viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <circle cx="8" cy="8" r="6.1" stroke="currentColor" stroke-width="1.2"/>
      <path d="M8 4.7v3.7l2.45 1.45" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>`;
  const TRASH_ICON = `
    <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M4.5 6h11M8 3.5h4M6.25 6l.55 9.1a1.4 1.4 0 0 0 1.4 1.3h3.6a1.4 1.4 0 0 0 1.4-1.3l.55-9.1M8.4 9v4.6M11.6 9v4.6" stroke="currentColor" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>`;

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
  let toastTimer = null;
  let lastTodayKey = "";
  let activeRadarItemId = null;
  let targetCardTimer = null;
  let visibleCourseCount = 0;
  let courseSummaries = [];
  let courseSummariesRequestId = 0;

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
      courseSummaries = deriveCourseSummaries();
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

  async function requestJson(path, options = {}) {
    const headers = {
      Accept: "application/json",
      ...(options.headers || {}),
    };

    if (options.body !== undefined && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }

    let response;

    try {
      response = await fetch(path, { ...options, headers });
    } catch (error) {
      throw new Error("网络请求失败，请确认后端已启动。");
    }

    if (!response.ok) {
      let message = `请求失败（${response.status}）`;

      try {
        const body = await response.json();
        if (typeof body.detail === "string") {
          message = body.detail;
        } else if (Array.isArray(body.detail)) {
          message = "提交内容不合法，请检查标题、课程和截止时间。";
        }
      } catch (error) {
        // Keep the status-based fallback when the response is not JSON.
      }

      const apiError = new Error(message);
      apiError.status = response.status;
      throw apiError;
    }

    if (response.status === 204) {
      return null;
    }

    return response.json();
  }

  function fetchDeadlines() {
    return requestJson(API_BASE, { cache: "no-store" });
  }

  function fetchCourses() {
    return requestJson(COURSES_API, { cache: "no-store" });
  }

  function normalizeCourseSummaries(raw) {
    if (!Array.isArray(raw)) {
      return [];
    }

    const byKey = new Map();

    for (const entry of raw) {
      const name =
        typeof entry === "string"
          ? entry
          : entry && typeof entry.name === "string"
            ? entry.name
            : "";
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

  function deriveCourseSummaries() {
    return normalizeCourseSummaries(
      [...state.items].map((item) => ({
        name: item.course || "未分类",
        count: 1,
      }))
    );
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
      courseSummaries = deriveCourseSummaries();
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

  function createRemoteDeadline(payload) {
    return requestJson(API_BASE, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  function deleteRemoteDeadline(id) {
    return requestJson(`${API_BASE}/${encodeURIComponent(id)}`, {
      method: "DELETE",
    });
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

  function bindEvents() {
    els.form.addEventListener("submit", handleAdd);
    els.title.addEventListener("input", clearFormError);
    els.course.addEventListener("input", clearFormError);
    els.dueAt.addEventListener("input", clearFormError);
    els.sortButton.addEventListener("click", handleSort);
    els.emptyAdd.addEventListener("click", focusComposer);

    els.radarDots.addEventListener("click", (event) => {
      const dot = event.target.closest(".radar-dot");
      if (dot) {
        locateDeadline(dot.dataset.id);
      }
    });

    els.search.addEventListener("input", render);
    els.search.addEventListener("keydown", handleSearchKeydown);
    els.searchClear.addEventListener("click", () => clearSearch());
    els.searchEmptyClear.addEventListener("click", clearAllFilters);
    els.courseFilter.addEventListener("change", () => {
      state.courseFilter = els.courseFilter.value;
      render();
    });
    els.overdueFilter.addEventListener("click", () => {
      state.overdueOnly = !state.overdueOnly;
      render();
    });

    els.list.addEventListener("click", (event) => {
      const deleteButton = event.target.closest(".delete-button");
      if (!deleteButton) {
        return;
      }

      const card = deleteButton.closest(".deadline-card");
      if (!card) {
        return;
      }

      const wasKeyboardClick = event.detail === 0;
      deleteItem(card.dataset.id, wasKeyboardClick);
    });

    els.undoButton.addEventListener("click", undoDelete);

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && els.toast.classList.contains("is-visible")) {
        hideToast();
      }

      if (
        event.key === "/" &&
        !event.ctrlKey &&
        !event.metaKey &&
        !event.altKey &&
        !event.isComposing &&
        !isEditableTarget(event.target)
      ) {
        event.preventDefault();
        els.search.focus();
      }
    });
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
          course: getCanonicalCourseName(course),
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
          color: COURSE_PALETTE[0],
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
    const direction = state.sort === "asc" ? 1 : -1;
    const sortedItems = [...state.items].sort((a, b) => {
      const dueDifference = a.due - b.due;
      if (dueDifference !== 0) {
        return dueDifference * direction;
      }
      return a.createdAt - b.createdAt;
    });

    const filteredByCourse = state.courseFilter
      ? sortedItems.filter((item) => matchesCourseFilter(item))
      : sortedItems;
    const filteredByOverdue = state.overdueOnly
      ? filteredByCourse.filter((item) => matchesOverdueFilter(item, now))
      : filteredByCourse;
    const tokens = getSearchTokens();

    if (tokens.length === 0) {
      return filteredByOverdue;
    }

    return filteredByOverdue.filter((item) => matchesSearch(item, tokens));
  }

  function getSearchTokens() {
    return normalizeSearch(getSearchQuery()).split(/\s+/).filter(Boolean);
  }

  function matchesSearch(item, tokens) {
    const haystack = normalizeSearch(`${item.title} ${item.course || ""}`);
    return tokens.every((token) => haystack.includes(token));
  }

  function matchesCourseFilter(item) {
    if (!state.courseFilter) {
      return true;
    }

    return normalizeSearch(item.course) === normalizeSearch(state.courseFilter);
  }

  function matchesOverdueFilter(item, now) {
    return !state.overdueOnly || item.due <= now;
  }

  function getSearchQuery() {
    return els.search.value.trim();
  }

  function normalizeSearch(value) {
    return value.toLocaleLowerCase("zh-CN").normalize("NFKC");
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

  function createCard(item, now, courseMeta) {
    const date = new Date(item.due);
    const card = document.createElement("li");
    card.className = "deadline-card";
    card.dataset.id = item.id;
    card.dataset.due = String(item.due);
    card.tabIndex = -1;

    const dateChip = document.createElement("div");
    dateChip.className = "date-chip";
    dateChip.setAttribute("aria-hidden", "true");

    const month = document.createElement("span");
    month.className = "date-month";
    month.textContent =
      date.getFullYear() === new Date(now).getFullYear()
        ? `${date.getMonth() + 1}月`
        : String(date.getFullYear());

    const day = document.createElement("span");
    day.className = "date-day";
    day.textContent = pad2(date.getDate());

    const weekday = document.createElement("span");
    weekday.className = "date-weekday";
    weekday.textContent = WEEKDAYS[date.getDay()];

    dateChip.append(month, day, weekday);

    const content = document.createElement("div");
    content.className = "card-content";

    const title = document.createElement("h3");
    title.className = "card-title";
    title.textContent = item.title;
    title.title = item.title;

    const meta = document.createElement("div");
    meta.className = "card-meta";

    const course = document.createElement("span");
    course.className = "meta-course";
    course.title = courseMeta.name;
    course.style.setProperty("--course-color", courseMeta.color);

    const courseDot = document.createElement("i");
    courseDot.className = "course-dot";
    courseDot.setAttribute("aria-hidden", "true");

    const courseName = document.createElement("span");
    courseName.className = "course-name";
    courseName.textContent = courseMeta.name;

    course.append(courseDot, courseName);

    const time = document.createElement("time");
    time.className = "meta-time";
    time.dateTime = date.toISOString();
    time.innerHTML = CLOCK_ICON;
    const timeText = document.createElement("span");
    timeText.textContent = `${formatCardDate(item.due, now)} 截止`;
    time.appendChild(timeText);

    const relative = document.createElement("span");
    relative.className = "meta-relative";

    meta.append(course, time, relative);
    content.append(title, meta);

    const side = document.createElement("div");
    side.className = "card-side";

    const badge = document.createElement("span");
    badge.className = "status-badge";

    const badgeDot = document.createElement("i");
    badgeDot.className = "badge-dot";
    badgeDot.setAttribute("aria-hidden", "true");

    const badgeText = document.createElement("span");
    badgeText.className = "badge-text";

    badge.append(badgeDot, badgeText);

    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.className = "delete-button";
    deleteButton.innerHTML = TRASH_ICON;
    deleteButton.title = "删除这个 DDL";
    deleteButton.setAttribute("aria-label", `删除「${item.title}」`);

    side.append(badge, deleteButton);
    card.append(dateChip, content, side);
    applyCardStatus(card, item, now);

    return card;
  }

  function applyCardStatus(card, item, now) {
    const status = getStatus(item.due, now);

    if (card.dataset.status !== status) {
      card.dataset.status = status;
      for (const name of STATUSES) {
        card.classList.toggle(`is-${name}`, name === status);
      }
    }

    const badgeText = card.querySelector(".badge-text");
    const relative = card.querySelector(".meta-relative");

    setText(badgeText, BADGE_LABELS[status]);
    setText(relative, getRelativeLabel(item.due, now, status));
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

  function getCanonicalCourseName(name) {
    const key = normalizeSearch(name);
    const existing = state.items.find(
      (item) => normalizeSearch(item.course || "") === key
    );
    return existing ? existing.course : name;
  }

  function getCourseGroups(items) {
    const groupsByKey = new Map();

    for (const item of items) {
      const name = (item.course || "未分类").trim() || "未分类";
      const key = normalizeSearch(name);

      if (!groupsByKey.has(key)) {
        groupsByKey.set(key, {
          key,
          name,
          color: COURSE_PALETTE[0],
          items: [],
        });
      }

      groupsByKey.get(key).items.push(item);
    }

    const groups = [...groupsByKey.values()];
    groups.sort((a, b) => {
      if (a.name === "未分类") {
        return 1;
      }
      if (b.name === "未分类") {
        return -1;
      }
      return a.name.localeCompare(b.name, "zh-CN");
    });

    groups.forEach((group, index) => {
      group.color = COURSE_PALETTE[index % COURSE_PALETTE.length];
      group.items.sort(
        (a, b) => a.due - b.due || a.createdAt - b.createdAt
      );
    });

    return groups;
  }

  function renderRadar(groups, now) {
    const queryTokens = getSearchTokens();
    const hasQuery = queryTokens.length > 0;
    const hasCourseFilter = Boolean(state.courseFilter);
    const hasOverdueFilter = state.overdueOnly;
    const selectedCourseKey = normalizeSearch(state.courseFilter);
    const groupCount = groups.length;
    const sectorAngle = groupCount > 0 ? (Math.PI * 2) / groupCount : 0;
    const sectorFills = [];
    const boundaryLines = [];
    const sectorEdges = [];

    if (groupCount === 1) {
      sectorFills.push(
        `<circle cx="${RADAR_CENTER}" cy="${RADAR_CENTER}" r="${RADAR_RADIUS}" fill="${groups[0].color}" fill-opacity="0.05"/>`
      );
      sectorEdges.push(
        `<circle class="radar-sector-edge" cx="${RADAR_CENTER}" cy="${RADAR_CENTER}" r="${RADAR_RADIUS - 1.5}" stroke="${groups[0].color}"/>`
      );
    } else {
      groups.forEach((group, index) => {
        const start = -Math.PI / 2 + index * sectorAngle;
        const end = start + sectorAngle;
        const inset = Math.min(0.012, sectorAngle * 0.06);

        sectorFills.push(
          `<path d="${describeSector(start + inset, end - inset, RADAR_RADIUS)}" fill="${group.color}" fill-opacity="0.05"/>`
        );

        const boundary = radarPoint(RADAR_RADIUS, start);
        boundaryLines.push(
          `<line class="radar-sector-line" x1="${RADAR_CENTER}" y1="${RADAR_CENTER}" x2="${boundary.x.toFixed(2)}" y2="${boundary.y.toFixed(2)}"/>`
        );
        sectorEdges.push(
          `<path class="radar-sector-edge" d="${describeArc(start + inset, end - inset, RADAR_RADIUS - 1.5)}" stroke="${group.color}"/>`
        );
      });
    }

    const gridLines = [];
    for (let index = 0; index < 8; index += 1) {
      const angle = -Math.PI / 2 + (index * Math.PI) / 4;
      const point = radarPoint(RADAR_RADIUS, angle);
      gridLines.push(
        `<line class="radar-grid-line" x1="${RADAR_CENTER}" y1="${RADAR_CENTER}" x2="${point.x.toFixed(2)}" y2="${point.y.toFixed(2)}"/>`
      );
    }

    const rings = RADAR_RINGS.map(
      (ring) =>
        `<circle class="radar-ring is-${ring.key}" cx="${RADAR_CENTER}" cy="${RADAR_CENTER}" r="${(RADAR_RADIUS * ring.fraction).toFixed(2)}"/>`
    ).join("");
    const innerZoneRadius = (RADAR_RADIUS * RADAR_RINGS[0].fraction).toFixed(2);

    els.radarChart.innerHTML = [
      sectorFills.join(""),
      `<circle class="radar-inner-zone" cx="${RADAR_CENTER}" cy="${RADAR_CENTER}" r="${innerZoneRadius}"/>`,
      gridLines.join(""),
      rings,
      boundaryLines.join(""),
      sectorEdges.join(""),
      `<circle class="radar-center-ring" cx="${RADAR_CENTER}" cy="${RADAR_CENTER}" r="5"/>`,
      `<circle class="radar-center-dot" cx="${RADAR_CENTER}" cy="${RADAR_CENTER}" r="2"/>`,
    ].join("");

    const ringLabelFragment = document.createDocumentFragment();
    for (const ring of RADAR_RINGS) {
      const label = document.createElement("span");
      label.className = `radar-ring-label is-${ring.key}`;
      label.style.top = `${(50 - ring.fraction * (RADAR_RADIUS / RADAR_VIEWBOX) * 100).toFixed(2)}%`;
      label.textContent = ring.label;
      ringLabelFragment.appendChild(label);
    }
    els.radarRingLabels.replaceChildren(ringLabelFragment);

    const labelFragment = document.createDocumentFragment();
    groups.forEach((group, index) => {
      const angle = -Math.PI / 2 + (index + 0.5) * sectorAngle;
      const point = radarPoint(RADAR_COURSE_LABEL_RADIUS_PX, angle);
      const label = document.createElement("span");
      const groupHasMatch =
        (!hasQuery ||
          group.items.some((item) => matchesSearch(item, queryTokens))) &&
        (!hasCourseFilter || normalizeSearch(group.name) === selectedCourseKey) &&
        (!hasOverdueFilter ||
          group.items.some((item) => matchesOverdueFilter(item, now)));

      label.className = "radar-course-label";

      if (Math.cos(angle) > 0.25) {
        label.classList.add("is-right");
      } else if (Math.cos(angle) < -0.25) {
        label.classList.add("is-left");
      } else {
        label.classList.add("is-center");
      }

      label.style.left = `${((point.x / RADAR_VIEWBOX) * 100).toFixed(2)}%`;
      label.style.top = `${((point.y / RADAR_VIEWBOX) * 100).toFixed(2)}%`;
      label.style.setProperty("--course-color", group.color);
      label.title = group.name;

      if (!groupHasMatch) {
        label.classList.add("is-muted");
      }

      const swatch = document.createElement("i");
      swatch.className = "radar-course-swatch";
      swatch.setAttribute("aria-hidden", "true");

      const name = document.createElement("span");
      name.className = "radar-course-name";
      name.textContent = group.name;

      label.append(swatch, name);
      labelFragment.appendChild(label);
    });
    els.radarCourseLabels.replaceChildren(labelFragment);

    const dotPlacements = [];
    const angularPadding = Math.min(sectorAngle * 0.16, 0.13);

    groups.forEach((group, groupIndex) => {
      const sectorStart = -Math.PI / 2 + groupIndex * sectorAngle;
      const groupItems = group.items;
      const usableAngle = Math.max(
        sectorAngle - angularPadding * 2,
        sectorAngle * 0.2
      );

      groupItems.forEach((item, itemIndex) => {
        const angle =
          groupItems.length === 1
            ? sectorStart + sectorAngle / 2
            : sectorStart +
              angularPadding +
              ((itemIndex + 0.5) / groupItems.length) * usableAngle;
        const radiusFraction = getRadarRadiusFraction(item, now, itemIndex);
        const radiusPercent =
          radiusFraction * (RADAR_RADIUS / RADAR_VIEWBOX) * 100;

        dotPlacements.push({
          x: 50 + Math.cos(angle) * radiusPercent,
          y: 50 + Math.sin(angle) * radiusPercent,
          item,
          group,
        });
      });
    });

    resolveRadarDotOverlaps(dotPlacements);

    const dotFragment = document.createDocumentFragment();
    for (const placement of dotPlacements) {
      const { item, group } = placement;
      const dot = document.createElement("button");

      dot.type = "button";
      dot.className = "radar-dot";
      dot.dataset.id = item.id;
      dot.style.setProperty("--dot-x", `${placement.x.toFixed(2)}%`);
      dot.style.setProperty("--dot-y", `${placement.y.toFixed(2)}%`);
      dot.style.setProperty("--course-color", group.color);
      dot.title = `${group.name} · ${item.title}`;

      if (
        (hasQuery && !matchesSearch(item, queryTokens)) ||
        (hasCourseFilter && !matchesCourseFilter(item)) ||
        (hasOverdueFilter && !matchesOverdueFilter(item, now))
      ) {
        dot.classList.add("is-muted");
      }

      const core = document.createElement("span");
      core.className = "radar-dot-core";
      core.setAttribute("aria-hidden", "true");
      dot.appendChild(core);

      applyRadarDotStatus(dot, item, now);
      dot.addEventListener("mouseenter", () => showRadarReadout(item, group));
      dot.addEventListener("focus", () => showRadarReadout(item, group));
      dot.addEventListener("mouseleave", resetRadarReadout);
      dot.addEventListener("blur", resetRadarReadout);
      dotFragment.appendChild(dot);
    }

    els.radarDots.replaceChildren(dotFragment);
    els.radarEmpty.hidden = state.items.length > 0;
    visibleCourseCount = groupCount;
    els.radarCourseCount.textContent = `${groupCount} 门课程`;
    activeRadarItemId = null;
    resetRadarReadout();
  }

  function resolveRadarDotOverlaps(placements) {
    if (placements.length < 2) {
      return;
    }

    const stageWidth =
      els.radarStage.getBoundingClientRect().width || RADAR_VIEWBOX;
    const minimumGap = Math.min(14, Math.max(6, (36 / stageWidth) * 100));

    for (let iteration = 0; iteration < 20; iteration += 1) {
      let moved = false;

      for (let firstIndex = 0; firstIndex < placements.length; firstIndex += 1) {
        for (
          let secondIndex = firstIndex + 1;
          secondIndex < placements.length;
          secondIndex += 1
        ) {
          const first = placements[firstIndex];
          const second = placements[secondIndex];
          let dx = second.x - first.x;
          let dy = second.y - first.y;
          let distance = Math.hypot(dx, dy);

          if (distance >= minimumGap) {
            continue;
          }

          if (distance < 0.001) {
            dx = 0.1;
            dy = 0.1;
            distance = Math.hypot(dx, dy);
          }

          const push = (minimumGap - distance) / 2;
          const nx = dx / distance;
          const ny = dy / distance;

          first.x -= nx * push;
          first.y -= ny * push;
          second.x += nx * push;
          second.y += ny * push;
          moved = true;
        }
      }

      if (!moved) {
        break;
      }
    }
  }

  function getRadarRadiusFraction(item, now, itemIndex) {
    const remaining = item.due - now;

    if (remaining <= 0) {
      return Math.min(0.17, 0.07 + (itemIndex % 3) * 0.035);
    }

    const days = remaining / DAY_MS;
    let fraction;

    if (days <= 1) {
      fraction = Math.max(0.07, days * 0.32);
    } else if (days <= 3) {
      fraction = 0.32 + ((days - 1) / 2) * 0.24;
    } else if (days <= 7) {
      fraction = 0.56 + ((days - 3) / 4) * 0.22;
    } else if (days <= 14) {
      fraction = 0.78 + ((days - 7) / 7) * 0.22;
    } else {
      fraction = 0.985;
    }

    return Math.min(0.985, Math.max(0.07, fraction));
  }

  function applyRadarDotStatus(dot, item, now) {
    const status = getStatus(item.due, now);

    if (dot.dataset.status !== status) {
      dot.dataset.status = status;
      for (const name of STATUSES) {
        dot.classList.toggle(`is-${name}`, name === status);
      }
    }

    dot.setAttribute(
      "aria-label",
      `${item.course || "未分类"}，${item.title}，${getRadarTimeLabel(item, now)}`
    );
  }

  function getRadarTimeLabel(item, now) {
    const remaining = item.due - now;

    if (remaining <= 0) {
      const overdueFor = now - item.due;
      return overdueFor < 60 * 1000
        ? "刚刚逾期"
        : `已逾期 ${describeDuration(overdueFor)}`;
    }

    if (remaining < 60 * 1000) {
      return "剩不到 1 分钟";
    }

    return `剩 ${describeDuration(remaining)}`;
  }

  function showRadarReadout(item, group) {
    activeRadarItemId = item.id;
    els.radarReadout.classList.add("has-item");
    els.radarReadoutDot.style.setProperty("--course-color", group.color);
    setText(els.radarReadoutCourse, group.name);
    setText(els.radarReadoutTitle, item.title);
    setText(els.radarReadoutTime, getRadarTimeLabel(item, Date.now()));
  }

  function resetRadarReadout() {
    activeRadarItemId = null;
    els.radarReadout.classList.remove("has-item");
    els.radarReadoutDot.style.removeProperty("--course-color");
    setText(els.radarReadoutCourse, "");
    setText(
      els.radarReadoutTitle,
      state.items.length > 0
        ? "悬停圆点，查看 DDL 详情。"
        : "添加 DDL 后，圆点会落在课程扇区。"
    );
    setText(els.radarReadoutTime, "");
  }

  function refreshRadarReadout(now) {
    if (!activeRadarItemId) {
      return;
    }

    const item = state.items.find((entry) => entry.id === activeRadarItemId);
    if (!item) {
      resetRadarReadout();
      return;
    }

    setText(els.radarReadoutTime, getRadarTimeLabel(item, now));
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

  function updateRadarSummary(now) {
    let critical = 0;
    let soon = 0;
    let overdue = 0;

    for (const item of state.items) {
      const remaining = item.due - now;
      if (remaining <= 0) {
        overdue += 1;
      } else if (remaining <= DAY_MS) {
        critical += 1;
      } else if (remaining <= 3 * DAY_MS) {
        soon += 1;
      }
    }

    setText(els.radarCountCritical, String(critical));
    setText(els.radarCountSoon, String(soon));
    setText(els.radarCountOverdue, String(overdue));
    setText(els.radarCountTotal, `共 ${state.items.length} 项`);
    setText(els.radarCourseTotal, `${visibleCourseCount} 门课程`);
    setText(els.radarCourseCount, `${visibleCourseCount} 门课程`);
  }

  function radarPoint(radius, angle) {
    return {
      x: RADAR_CENTER + Math.cos(angle) * radius,
      y: RADAR_CENTER + Math.sin(angle) * radius,
    };
  }

  function describeSector(startAngle, endAngle, radius) {
    const start = radarPoint(radius, startAngle);
    const end = radarPoint(radius, endAngle);
    const largeArc = endAngle - startAngle > Math.PI ? 1 : 0;
    return `M ${RADAR_CENTER} ${RADAR_CENTER} L ${start.x.toFixed(2)} ${start.y.toFixed(2)} A ${radius} ${radius} 0 ${largeArc} 1 ${end.x.toFixed(2)} ${end.y.toFixed(2)} Z`;
  }

  function describeArc(startAngle, endAngle, radius) {
    const start = radarPoint(radius, startAngle);
    const end = radarPoint(radius, endAngle);
    const largeArc = endAngle - startAngle > Math.PI ? 1 : 0;
    return `M ${start.x.toFixed(2)} ${start.y.toFixed(2)} A ${radius} ${radius} 0 ${largeArc} 1 ${end.x.toFixed(2)} ${end.y.toFixed(2)}`;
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
      `${nextItem.course || "未分类"} · 截止于 ${formatNextWhen(nextItem.due, now)}`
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
    let urgent = 0;
    let overdue = 0;

    for (const item of state.items) {
      const remaining = item.due - now;
      if (remaining <= 0) {
        overdue += 1;
      } else if (remaining <= DAY_MS) {
        urgent += 1;
      }
    }

    setText(els.statOpen, String(state.items.length));
    setText(els.statUrgent, String(urgent));
    setText(els.statOverdue, String(overdue));
    setText(els.overdueFilterCount, String(overdue));
    els.overdueFilter.disabled = overdue === 0 && !state.overdueOnly;
    els.overdueFilter.setAttribute(
      "aria-pressed",
      String(state.overdueOnly)
    );

    els.statUrgent.parentElement.dataset.active = String(urgent > 0);
    els.statOverdue.parentElement.dataset.active = String(overdue > 0);

    const alertCount = urgent + overdue;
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
    setText(
      els.todayLabel,
      `${date.getFullYear()}.${pad2(date.getMonth() + 1)}.${pad2(date.getDate())} / ${WEEKDAYS[date.getDay()]}`
    );
  }

  function getStatus(due, now) {
    const remaining = due - now;
    if (remaining <= 0) {
      return "overdue";
    }
    if (remaining <= DAY_MS) {
      return "critical";
    }
    if (remaining <= 3 * DAY_MS) {
      return "soon";
    }
    return "safe";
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

  function formatCardDate(timestamp, now) {
    const date = new Date(timestamp);
    const showYear = date.getFullYear() !== new Date(now).getFullYear();
    return `${showYear ? `${date.getFullYear()}年` : ""}${date.getMonth() + 1}月${date.getDate()}日 ${WEEKDAYS[date.getDay()]} · ${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
  }

  function formatNextWhen(timestamp, now) {
    const date = new Date(timestamp);
    const showYear = date.getFullYear() !== new Date(now).getFullYear();
    return `${showYear ? `${date.getFullYear()}年` : ""}${date.getMonth() + 1}月${date.getDate()}日 ${WEEKDAYS[date.getDay()]} · ${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
  }

  function getDefaultDueValue() {
    const date = new Date();
    date.setDate(date.getDate() + 1);
    date.setHours(23, 59, 0, 0);
    return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}T${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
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

  function showToast(message, canUndo, duration) {
    els.toastMessage.textContent = message;
    els.undoButton.hidden = !canUndo;
    els.undoButton.disabled = false;
    els.toast.classList.add("is-visible");
    els.toast.inert = false;

    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(hideToast, duration);
  }

  function showUndoToast(item) {
    pendingDelete = item;
    const shortTitle =
      item.title.length > 18 ? `${item.title.slice(0, 18)}…` : item.title;
    showToast(`已删除「${shortTitle}」`, true, 6000);
  }

  function showMessageToast(message) {
    pendingDelete = null;
    showToast(message, false, 5000);
  }

  function hideToast() {
    els.toast.classList.remove("is-visible");
    els.toast.inert = true;
    els.undoButton.hidden = true;
    els.undoButton.disabled = false;
    pendingDelete = null;
    window.clearTimeout(toastTimer);
    toastTimer = null;
  }

  function showFormError(message, field) {
    els.formError.textContent = message;
    els.formError.classList.add("is-visible");
    field.setAttribute("aria-invalid", "true");
    field.focus();
  }

  function clearFormError() {
    if (!els.formError.classList.contains("is-visible")) {
      return;
    }

    els.formError.textContent = "";
    els.formError.classList.remove("is-visible");
    els.title.removeAttribute("aria-invalid");
    els.course.removeAttribute("aria-invalid");
    els.dueAt.removeAttribute("aria-invalid");
  }

  function setText(element, text) {
    if (element && element.textContent !== text) {
      element.textContent = text;
    }
  }

  function pad2(value) {
    return String(value).padStart(2, "0");
  }

  function prefersReducedMotion() {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function isEditableTarget(target) {
    if (!(target instanceof Element)) {
      return false;
    }

    return (
      target.matches("input, textarea, select") ||
      target.isContentEditable
    );
  }
})();

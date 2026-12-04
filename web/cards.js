"use strict";

(() => {
  const timeUtils = window.DDLRadarTime;
  const STATUSES = ["overdue", "critical", "soon", "safe"];
  const BADGE_LABELS = {
    overdue: "已逾期",
    critical: "24 小时内",
    soon: "3 天内",
    safe: "待办",
  };
  const CLOCK_ICON = `
    <svg viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <circle cx="8" cy="8" r="6.1" stroke="currentColor" stroke-width="1.2"/>
      <path d="M8 4.7v3.7l2.45 1.45" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>`;
  const TRASH_ICON = `
    <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M4.5 6h11M8 3.5h4M6.25 6l.55 9.1a1.4 1.4 0 0 0 1.4 1.3h3.6a1.4 1.4 0 0 0 1.4-1.3l.55-9.1M8.4 9v4.6M11.6 9v4.6" stroke="currentColor" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>`;

  let ctx = null;

  function setContext(value) {
    ctx = value;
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
    day.textContent = timeUtils.pad2(date.getDate());

    const weekday = document.createElement("span");
    weekday.className = "date-weekday";
    weekday.textContent = timeUtils.WEEKDAYS[date.getDay()];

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
    timeText.textContent = `${timeUtils.formatDateTimeLabel(item.due, now)} 截止`;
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
    const status = ctx.getStatus(item.due, now);

    if (card.dataset.status !== status) {
      card.dataset.status = status;
      for (const name of STATUSES) {
        card.classList.toggle(`is-${name}`, name === status);
      }
    }

    const badgeText = card.querySelector(".badge-text");
    const relative = card.querySelector(".meta-relative");

    ctx.setText(badgeText, BADGE_LABELS[status]);
    ctx.setText(relative, ctx.getRelativeLabel(item.due, now, status));
  }

  window.DDLRadarCards = {
    setContext,
    createCard,
    applyCardStatus,
  };
})();

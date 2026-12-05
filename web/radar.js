"use strict";

(() => {
  const STATUSES = ["overdue", "critical", "soon", "safe"];
  const RADAR_CENTER = 200;
  const RADAR_RADIUS = 154;
  const RADAR_VIEWBOX = 400;
  const RADAR_COURSE_LABEL_RADIUS_PX = 184;
  const RADAR_RINGS = [
    { key: "24h", label: "24 小时", days: 1, fraction: 0.32 },
    { key: "3d", label: "3 天", days: 3, fraction: 0.56 },
    { key: "7d", label: "7 天", days: 7, fraction: 0.78 },
    { key: "14d", label: "14 天", days: 14, fraction: 1 },
  ];
  const RADAR_RADIUS_FRACTIONS = {
    min: 0.07,
    max: RADAR_RINGS[RADAR_RINGS.length - 1].fraction,
    overdueCap: 0.17,
    overdueStep: 0.035,
  };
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

  let ctx = null;
  let visibleCourseCount = 0;
  let activeRadarItemId = null;

  function setContext(value) {
    ctx = value;
  }

  function getCourseGroups(items) {
    const groupsByKey = new Map();

    for (const item of items) {
      const name = (item.course || "未分类").trim() || "未分类";
      const key = ctx.normalizeSearch(name);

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
    const queryTokens = ctx.getSearchTokens();
    const hasQuery = queryTokens.length > 0;
    const hasCourseFilter = Boolean(ctx.state.courseFilter);
    const hasOverdueFilter = ctx.state.overdueOnly;
    const selectedCourseKey = ctx.normalizeSearch(ctx.state.courseFilter);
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
          `<path d="${arcPath(start + inset, end - inset, RADAR_RADIUS, { closeToCenter: true })}" fill="${group.color}" fill-opacity="0.05"/>`
        );

        const boundary = radarPoint(RADAR_RADIUS, start);
        boundaryLines.push(
          `<line class="radar-sector-line" x1="${RADAR_CENTER}" y1="${RADAR_CENTER}" x2="${boundary.x.toFixed(2)}" y2="${boundary.y.toFixed(2)}"/>`
        );
        sectorEdges.push(
          `<path class="radar-sector-edge" d="${arcPath(start + inset, end - inset, RADAR_RADIUS - 1.5)}" stroke="${group.color}"/>`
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

    ctx.els.radarChart.innerHTML = [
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
    ctx.els.radarRingLabels.replaceChildren(ringLabelFragment);

    const labelFragment = document.createDocumentFragment();
    groups.forEach((group, index) => {
      const angle = -Math.PI / 2 + (index + 0.5) * sectorAngle;
      const point = radarPoint(RADAR_COURSE_LABEL_RADIUS_PX, angle);
      const label = document.createElement("span");
      const groupHasMatch =
        (!hasQuery ||
          group.items.some((item) => ctx.matchesSearch(item, queryTokens))) &&
        (!hasCourseFilter || ctx.normalizeSearch(group.name) === selectedCourseKey) &&
        (!hasOverdueFilter ||
          group.items.some((item) => ctx.matchesOverdueFilter(item, now)));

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
    ctx.els.radarCourseLabels.replaceChildren(labelFragment);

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
        (hasQuery && !ctx.matchesSearch(item, queryTokens)) ||
        (hasCourseFilter && !ctx.matchesCourseFilter(item)) ||
        (hasOverdueFilter && !ctx.matchesOverdueFilter(item, now))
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

    ctx.els.radarDots.replaceChildren(dotFragment);
    ctx.els.radarEmpty.hidden = ctx.state.items.length > 0;
    visibleCourseCount = groupCount;
    ctx.els.radarCourseCount.textContent = `${groupCount} 门课程`;
    activeRadarItemId = null;
    resetRadarReadout();
  }

  function resolveRadarDotOverlaps(placements) {
    if (placements.length < 2) {
      return;
    }

    const stageWidth =
      ctx.els.radarStage.getBoundingClientRect().width || RADAR_VIEWBOX;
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

    if (remaining === 0) {
      return 0;
    }

    if (remaining < 0) {
      return Math.min(
        RADAR_RADIUS_FRACTIONS.overdueCap,
        RADAR_RADIUS_FRACTIONS.min +
          (itemIndex % 3) * RADAR_RADIUS_FRACTIONS.overdueStep
      );
    }

    const days = remaining / ctx.DAY_MS;
    let bandIndex = -1;

    for (let index = 0; index < RADAR_RINGS.length; index += 1) {
      if (days <= RADAR_RINGS[index].days) {
        bandIndex = index;
        break;
      }
    }

    if (bandIndex === -1) {
      return RADAR_RADIUS_FRACTIONS.max;
    }

    const upper = RADAR_RINGS[bandIndex];
    const lower = bandIndex > 0 ? RADAR_RINGS[bandIndex - 1] : null;
    const lowerDays = lower ? lower.days : 0;
    const lowerFraction = lower ? lower.fraction : 0;

    if (days >= upper.days) {
      return Math.min(RADAR_RADIUS_FRACTIONS.max, upper.fraction);
    }

    const fraction =
      lowerFraction +
      ((days - lowerDays) / (upper.days - lowerDays)) *
        (upper.fraction - lowerFraction);

    return Math.min(
      RADAR_RADIUS_FRACTIONS.max,
      Math.max(RADAR_RADIUS_FRACTIONS.min, fraction)
    );
  }

  function applyRadarDotStatus(dot, item, now) {
    const status = ctx.getStatus(item.due, now);

    if (dot.dataset.status !== status) {
      dot.dataset.status = status;
      for (const name of STATUSES) {
        dot.classList.toggle(`is-${name}`, name === status);
      }
    }

    const label = `${item.course || "未分类"}，${item.title}，${getRadarTimeLabel(
      item,
      now,
      ctx.describeDuration
    )}`;

    if (dot.getAttribute("aria-label") !== label) {
      dot.setAttribute("aria-label", label);
    }
  }

  function getRadarTimeLabel(item, now, describeDuration) {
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
    ctx.els.radarReadout.classList.add("has-item");
    ctx.els.radarReadoutDot.style.setProperty("--course-color", group.color);
    ctx.setText(ctx.els.radarReadoutCourse, group.name);
    ctx.setText(ctx.els.radarReadoutTitle, item.title);
    ctx.setText(
      ctx.els.radarReadoutTime,
      getRadarTimeLabel(item, Date.now(), ctx.describeDuration)
    );
  }

  function resetRadarReadout() {
    activeRadarItemId = null;
    ctx.els.radarReadout.classList.remove("has-item");
    ctx.els.radarReadoutDot.style.removeProperty("--course-color");
    ctx.setText(ctx.els.radarReadoutCourse, "");
    ctx.setText(
      ctx.els.radarReadoutTitle,
      ctx.state.items.length > 0
        ? "悬停圆点，查看 DDL 详情。"
        : "添加 DDL 后，圆点会落在课程扇区。"
    );
    ctx.setText(ctx.els.radarReadoutTime, "");
  }

  function refreshRadarReadout(now) {
    if (!activeRadarItemId) {
      return;
    }

    const item = ctx.state.items.find((entry) => entry.id === activeRadarItemId);
    if (!item) {
      resetRadarReadout();
      return;
    }

    ctx.setText(
      ctx.els.radarReadoutTime,
      getRadarTimeLabel(item, now, ctx.describeDuration)
    );
  }

  function updateRadarSummary(now) {
    const counts = { overdue: 0, critical: 0, soon: 0, safe: 0 };

    for (const item of ctx.state.items) {
      counts[ctx.getStatus(item.due, now)] += 1;
    }

    ctx.setText(ctx.els.radarCountCritical, String(counts.critical));
    ctx.setText(ctx.els.radarCountSoon, String(counts.soon));
    ctx.setText(ctx.els.radarCountOverdue, String(counts.overdue));
    ctx.setText(ctx.els.radarCountTotal, `共 ${ctx.state.items.length} 项`);
    ctx.setText(ctx.els.radarCourseTotal, `${visibleCourseCount} 门课程`);
    ctx.setText(ctx.els.radarCourseCount, `${visibleCourseCount} 门课程`);
  }

  function radarPoint(radius, angle) {
    return {
      x: RADAR_CENTER + Math.cos(angle) * radius,
      y: RADAR_CENTER + Math.sin(angle) * radius,
    };
  }

  function arcPath(
    startAngle,
    endAngle,
    radius,
    { closeToCenter = false } = {}
  ) {
    const start = radarPoint(radius, startAngle);
    const end = radarPoint(radius, endAngle);
    const largeArc = endAngle - startAngle > Math.PI ? 1 : 0;
    const move = closeToCenter
      ? `M ${RADAR_CENTER} ${RADAR_CENTER} L ${start.x.toFixed(2)} ${start.y.toFixed(2)}`
      : `M ${start.x.toFixed(2)} ${start.y.toFixed(2)}`;
    const close = closeToCenter ? " Z" : "";

    return `${move} A ${radius} ${radius} 0 ${largeArc} 1 ${end.x.toFixed(2)} ${end.y.toFixed(2)}${close}`;
  }

  window.DDLRadarRadar = {
    setContext,
    COURSE_PALETTE,
    RADAR_RINGS,
    RADAR_RADIUS_FRACTIONS,
    getCourseGroups,
    renderRadar,
    updateRadarSummary,
    refreshRadarReadout,
    applyRadarDotStatus,
    getRadarRadiusFraction,
    getRadarTimeLabel,
    radarPoint,
    arcPath,
    resolveRadarDotOverlaps,
  };
})();

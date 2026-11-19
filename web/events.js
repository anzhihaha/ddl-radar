"use strict";

(() => {
  function bindEvents(ctx) {
    ctx.els.form.addEventListener("submit", ctx.handleAdd);
    ctx.els.title.addEventListener("input", ctx.clearFormError);
    ctx.els.course.addEventListener("input", ctx.clearFormError);
    ctx.els.dueAt.addEventListener("input", ctx.clearFormError);
    ctx.els.sortButton.addEventListener("click", ctx.handleSort);
    ctx.els.emptyAdd.addEventListener("click", ctx.focusComposer);

    ctx.els.radarDots.addEventListener("click", (event) => {
      const dot = event.target.closest(".radar-dot");
      if (dot) {
        ctx.locateDeadline(dot.dataset.id);
      }
    });

    ctx.els.search.addEventListener("input", ctx.render);
    ctx.els.search.addEventListener("keydown", ctx.handleSearchKeydown);
    ctx.els.searchClear.addEventListener("click", () => ctx.clearSearch());
    ctx.els.searchEmptyClear.addEventListener("click", ctx.clearAllFilters);
    ctx.els.courseFilter.addEventListener("change", () => {
      ctx.state.courseFilter = ctx.els.courseFilter.value;
      ctx.render();
    });
    ctx.els.overdueFilter.addEventListener("click", () => {
      ctx.state.overdueOnly = !ctx.state.overdueOnly;
      ctx.render();
    });

    ctx.els.list.addEventListener("click", (event) => {
      const deleteButton = event.target.closest(".delete-button");
      if (!deleteButton) {
        return;
      }

      const card = deleteButton.closest(".deadline-card");
      if (!card) {
        return;
      }

      const wasKeyboardClick = event.detail === 0;
      ctx.deleteItem(card.dataset.id, wasKeyboardClick);
    });

    ctx.els.undoButton.addEventListener("click", ctx.undoDelete);

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && ctx.els.toast.classList.contains("is-visible")) {
        ctx.hideToast();
      }

      if (
        event.key === "/" &&
        !event.ctrlKey &&
        !event.metaKey &&
        !event.altKey &&
        !event.isComposing &&
        !ctx.isEditableTarget(event.target)
      ) {
        event.preventDefault();
        ctx.els.search.focus();
      }
    });
  }

  window.DDLRadarEvents = {
    bindEvents,
  };
})();

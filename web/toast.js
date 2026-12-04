"use strict";

/**
 * Toast controller: shows a message for a bounded time and optionally exposes
 * the undo button.  Timers and visibility state live here so app.js only owns
 * the pending-delete record.
 */
(() => {
  function createToastController({
    root,
    messageElement,
    undoButton,
    onHide = () => {},
  }) {
    let timer = null;

    function clearTimer() {
      window.clearTimeout(timer);
      timer = null;
    }

    function hide() {
      root.classList.remove("is-visible");
      root.inert = true;
      undoButton.hidden = true;
      undoButton.disabled = false;
      clearTimer();
      onHide();
    }

    function show(message, { canUndo = false, duration = 5000 } = {}) {
      messageElement.textContent = message;
      undoButton.hidden = !canUndo;
      undoButton.disabled = false;
      root.classList.add("is-visible");
      root.inert = false;

      clearTimer();
      timer = window.setTimeout(hide, duration);
    }

    function isVisible() {
      return root.classList.contains("is-visible");
    }

    return { show, hide, isVisible };
  }

  window.DDLRadarToast = {
    createToastController,
  };
})();

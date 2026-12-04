"use strict";

/**
 * Small DOM helpers shared by the radar page and the statistics page.
 * Keeping them here removes duplicated `setText` / form-error code from the
 * feature modules.
 */
(() => {
  function setText(element, text) {
    if (element && element.textContent !== text) {
      element.textContent = text;
    }
  }

  function prefersReducedMotion() {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function isEditableTarget(target) {
    if (!(target instanceof Element)) {
      return false;
    }

    return (
      target.matches("input, textarea, select") || target.isContentEditable
    );
  }

  function showFormError(errorElement, message, field) {
    if (!errorElement) {
      return;
    }

    errorElement.textContent = message;
    errorElement.classList.add("is-visible");

    if (field) {
      field.setAttribute("aria-invalid", "true");
      field.focus();
    }
  }

  function clearFormError(errorElement, fields = []) {
    if (!errorElement || !errorElement.classList.contains("is-visible")) {
      return;
    }

    errorElement.textContent = "";
    errorElement.classList.remove("is-visible");

    for (const field of fields) {
      field.removeAttribute("aria-invalid");
    }
  }

  window.DDLRadarUi = {
    setText,
    prefersReducedMotion,
    isEditableTarget,
    showFormError,
    clearFormError,
  };
})();

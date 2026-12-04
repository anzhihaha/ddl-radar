from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = "node"


def run_ui(source: str) -> str:
    """Evaluate assertions against web/ui.js with a tiny DOM stub."""
    script = f"""
        const fs = require('fs');
        const vm = require('vm');
        const window = {{ matchMedia: (query) => ({{ matches: query.includes('reduce') }}) }};
        class Element {{
          constructor(isInput) {{ this.isInput = Boolean(isInput); this.isContentEditable = false; }}
          matches() {{ return this.isInput; }}
        }}
        const context = {{ window, console, Element }};
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/ui.js', 'utf8'), context);
        const ui = window.DDLRadarUi;
        if (!ui) throw new Error('window.DDLRadarUi missing');
        {source}
    """
    result = subprocess.run(
        [NODE, "-e", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    assert result.returncode == 0, result.stderr or result.stdout
    return result.stdout


def test_ui_module_exports_helpers() -> None:
    run_ui(
        """
        for (const name of ['setText', 'prefersReducedMotion', 'isEditableTarget',
                            'showFormError', 'clearFormError']) {
          if (typeof ui[name] !== 'function') throw new Error(name + ' missing');
        }
        console.log('exports ok');
        """
    )


def test_set_text_only_writes_when_value_changes() -> None:
    run_ui(
        """
        let writes = 0;
        let value = '';
        const node = {
          get textContent() { return value; },
          set textContent(next) { value = next; writes += 1; },
        };
        ui.setText(node, '已连接');
        ui.setText(node, '已连接');
        if (writes !== 1) throw new Error('expected one write, got ' + writes);
        if (value !== '已连接') throw new Error('text mismatch');
        ui.setText(null, 'ignored');
        console.log('setText ok');
        """
    )


def test_is_editable_target_detects_inputs_only() -> None:
    run_ui(
        """
        if (!ui.isEditableTarget(new Element(true))) throw new Error('input should be editable');
        if (ui.isEditableTarget(new Element(false))) throw new Error('plain element is not editable');
        if (ui.isEditableTarget({})) throw new Error('non element should be false');
        console.log('editable ok');
        """
    )


def test_show_form_error_marks_field_and_focuses_it() -> None:
    run_ui(
        """
        const error = { textContent: '', classes: new Set(),
          classList: { add(c) { this.owner.classes.add(c); }, remove(c) { this.owner.classes.delete(c); },
                       contains(c) { return this.owner.classes.has(c); } } };
        error.classList.owner = error;
        const field = { attrs: {}, setAttribute(k, v) { this.attrs[k] = v; }, focused: false, focus() { this.focused = true; } };
        ui.showFormError(error, '先给这个 DDL 起个名字。', field);
        if (error.textContent !== '先给这个 DDL 起个名字。') throw new Error('message missing');
        if (!error.classes.has('is-visible')) throw new Error('visible class missing');
        if (field.attrs['aria-invalid'] !== 'true') throw new Error('aria-invalid missing');
        if (!field.focused) throw new Error('field should be focused');
        console.log('show error ok');
        """
    )


def test_clear_form_error_only_clears_when_visible() -> None:
    run_ui(
        """
        function makeError(visible) {
          const classes = new Set(visible ? ['is-visible'] : []);
          const error = { textContent: 'x', classes, classList: {
            add(c) { classes.add(c); }, remove(c) { classes.delete(c); }, contains(c) { return classes.has(c); },
          } };
          return error;
        }
        function makeField() {
          return { attrs: { 'aria-invalid': 'true' },
                   setAttribute(k, v) { this.attrs[k] = v; },
                   removeAttribute(k) { delete this.attrs[k]; } };
        }
        const visibleError = makeError(true);
        const fieldA = makeField();
        ui.clearFormError(visibleError, [fieldA]);
        if (visibleError.textContent !== '' || visibleError.classes.has('is-visible')) throw new Error('visible error not cleared');
        if ('aria-invalid' in fieldA.attrs) throw new Error('aria-invalid not removed');

        const hiddenError = makeError(false);
        const fieldB = makeField();
        ui.clearFormError(hiddenError, [fieldB]);
        if (hiddenError.textContent !== 'x') throw new Error('hidden error should be untouched');
        if (fieldB.attrs['aria-invalid'] !== 'true') throw new Error('hidden field should be untouched');
        console.log('clear error ok');
        """
    )


def test_prefers_reduced_motion_delegates_to_match_media() -> None:
    run_ui(
        """
        if (ui.prefersReducedMotion() !== true) throw new Error('reduce should be true');
        console.log('motion ok');
        """
    )

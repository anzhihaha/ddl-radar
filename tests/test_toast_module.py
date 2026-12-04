from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = "node"


def run_toast(source: str) -> str:
    """Evaluate assertions against web/toast.js with a stub toast element."""
    script = f"""
        const fs = require('fs');
        const vm = require('vm');
        function classList() {{
          const values = new Set();
          return {{
            add: (name) => values.add(name),
            remove: (name) => values.delete(name),
            contains: (name) => values.has(name),
          }};
        }}
        function element(extra = {{}}) {{
          return {{ textContent: '', hidden: false, disabled: false, inert: true,
                   classList: classList(), ...extra }};
        }}
        const window = {{ setTimeout, clearTimeout }};
        const context = {{ window, console, setTimeout, clearTimeout }};
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/toast.js', 'utf8'), context);
        const factory = window.DDLRadarToast.createToastController;
        (async () => {{
          {source}
        }})().then(() => process.exit(0), (error) => {{
          console.error(error);
          process.exit(1);
        }});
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


def test_toast_module_exports_factory() -> None:
    run_toast(
        """
        if (typeof factory !== 'function') throw new Error('factory missing');
        const controller = factory({ root: element(), messageElement: element(), undoButton: element() });
        for (const name of ['show', 'hide', 'isVisible']) {
          if (typeof controller[name] !== 'function') throw new Error(name + ' missing');
        }
        console.log('exports ok');
        """
    )


def test_show_updates_message_and_undo_button() -> None:
    run_toast(
        """
        const root = element();
        const message = element();
        const undo = element();
        const controller = factory({ root, messageElement: message, undoButton: undo });
        controller.show('已删除「实验」', { canUndo: true, duration: 50 });
        if (message.textContent !== '已删除「实验」') throw new Error('message');
        if (!root.classList.contains('is-visible')) throw new Error('visible class');
        if (undo.hidden) throw new Error('undo should be visible');
        if (root.inert !== false) throw new Error('root should be interactive');
        if (!controller.isVisible()) throw new Error('isVisible should be true');
        console.log('show ok');
        """
    )


def test_hide_resets_state_and_calls_on_hide() -> void:
    run_toast(
        """
        let hidden = 0;
        const root = element();
        const undo = element();
        const controller = factory({
          root, messageElement: element(), undoButton: undo,
          onHide: () => { hidden += 1; },
        });
        controller.show('提示', { canUndo: true, duration: 5000 });
        controller.hide();
        if (root.classList.contains('is-visible')) throw new Error('still visible');
        if (!undo.hidden) throw new Error('undo should be hidden');
        if (root.inert !== true) throw new Error('root should be inert');
        if (hidden !== 1) throw new Error('onHide calls: ' + hidden);
        console.log('hide ok');
        """
    )


def test_toast_auto_hides_after_the_duration() -> void:
    run_toast(
        """
        const root = element();
        const controller = factory({ root, messageElement: element(), undoButton: element() });
        controller.show('短提示', { duration: 20 });
        if (!controller.isVisible()) throw new Error('should start visible');
        await new Promise((resolve) => setTimeout(resolve, 80));
        if (controller.isVisible()) throw new Error('should auto hide');
        console.log('auto hide ok');
        """
    )


def test_showing_twice_keeps_only_the_latest_timer() -> void:
    run_toast(
        """
        const root = element();
        const message = element();
        const controller = factory({ root, messageElement: message, undoButton: element() });
        controller.show('第一条', { duration: 30 });
        controller.show('第二条', { duration: 30 });
        if (message.textContent !== '第二条') throw new Error('message should be replaced');
        await new Promise((resolve) => setTimeout(resolve, 80));
        if (controller.isVisible()) throw new Error('should hide once');
        console.log('replace ok');
        """
    )

"""Runs steps of JavaScript on one of the phone pages in a real browser engine.

Not named test_*.py on purpose: unittest discovery would import it as a
test module.
"""
import json

# Page time stands still: a timer the page sets waits in `timers` until a step
# calls `runTimers(ms)`, which runs those due within `ms`. On a slow machine a
# read the page times for later would otherwise land between two steps.
FROZEN_TIME = """(() => {
  const now = Date.now();
  Date.now = () => now;
  let last = 0;
  window.timers = new Map();
  window.setTimeout = (f, ms) => { timers.set(++last, [f, ms || 0]); return last; };
  window.clearTimeout = (id) => { timers.delete(id); };
  window.setInterval = () => 0;
  window.runTimers = (ms) => {
    for (const [id, [f, wait]] of [...timers]) if (wait <= ms) { timers.delete(id); f(); }
  };
})();
"""

# Only ends a page that never loads or a step that never answers. Starting the
# browser engine's process took up to 15 s on a full machine.
HANG_GUARD_S = 120

# The one view of this process. Each new view starts a browser process of its
# own, which on a full machine takes seconds; a page loaded into a view that
# is there takes a fraction of one.
views = []


def close_view():
    """For a module's tearDownModule."""
    from tests.qt_test_support import reap_widget
    while views:
        reap_widget(views.pop())


def run_page(html: str, steps: list[str], stub: str = "", width: int = 390):
    """Load `html` after `stub`, run each of `steps` once the one before has
    answered, and return the last one's JSON. A stubbed `fetch` that answers
    at once has settled by then: its promises run before the step answers."""
    from PySide6.QtCore import QEventLoop, QTimer, QUrl
    from PySide6.QtWebEngineCore import QWebEngineScript
    from PySide6.QtWebEngineWidgets import QWebEngineView

    from tests.qt_test_support import qapp
    qapp()
    if not views:
        views.append(QWebEngineView())
    view = views[0]
    script = QWebEngineScript()
    script.setSourceCode(FROZEN_TIME + stub)
    script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
    script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
    view.page().scripts().clear()
    view.page().scripts().insert(script)
    view.resize(width, 800)
    view.show()
    loop = QEventLoop()
    waiting = ["the page to load"]
    answers = []

    def step(i: int):
        if not waiting:
            return              # given up: this answer comes too late
        if i == len(steps):
            waiting.clear()
            loop.quit()
            return
        waiting[0] = f"step {i + 1} of {len(steps)}: {steps[i][:80]}"
        view.page().runJavaScript(steps[i], 0, lambda r: (answers.append(r), step(i + 1)))

    loaded = view.loadFinished.connect(lambda _ok: step(0))
    guard = QTimer()
    guard.setSingleShot(True)
    guard.timeout.connect(loop.quit)
    guard.start(HANG_GUARD_S * 1000)
    view.setHtml(html, QUrl("http://127.0.0.1/"))
    loop.exec()
    guard.stop()
    view.loadFinished.disconnect(loaded)
    if waiting:
        missing = waiting.pop()
        close_view()            # a stuck page must not reach the next test
        raise AssertionError(f"waited {HANG_GUARD_S} s for {missing}")
    return json.loads(answers[-1]) if answers[-1] else None

"""Real keyboard path on two desktop browsers and a phone-sized viewport."""

import json
import os
import socket
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import pytest
import uvicorn
from clients import PW

from server import db, storage, verifier, worker
from server.app import app


@pytest.mark.parametrize("env,width", [("PULSE_BROWSER", 1280), ("PULSE_EDGE", 375)])
def test_keyboard(trial, monkeypatch, env, width):
    if not os.getenv(env):
        pytest.skip("Set " + env + " to a browser binary")
    from playwright.sync_api import sync_playwright

    with TemporaryDirectory() as temp, socket.socket() as listener:
        monkeypatch.setattr(storage, "ROOT", Path(temp))
        listener.bind(("127.0.0.1", 0))
        srv = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="error"))
        thread = Thread(target=srv.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            for _ in range(150):
                if srv.started:
                    break
                time.sleep(0.05)
            assert srv.started
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    executable_path=os.environ[env], headless=True
                )
                page = browser.new_page(viewport={"width": width, "height": 814})
                page.set_default_timeout(12000)
                errors = []
                page.on("pageerror", lambda ex: errors.append(str(ex)))
                # Enable native picker interception before the first keyboard event.
                # Installing it on the same tick as Enter can miss the first chooser.
                choosers = []
                page.on("filechooser", choosers.append)
                page.goto(f"http://127.0.0.1:{listener.getsockname()[1]}/")
                kb = page.keyboard
                press = kb.press

                def tab(to):
                    to.wait_for(state="attached")
                    for _ in range(55):
                        if to.evaluate("el=>el===document.activeElement"):
                            assert to.evaluate(
                                "el=>el.matches(':focus-visible') && (getComputedStyle(el).outlineStyle!=='none'||getComputedStyle(el.closest('label')).outlineStyle!=='none')"
                            )
                            return
                        press("Tab")
                    raise AssertionError(str(to))

                def activate(text):
                    tab(page.get_by_role("button", name=text, exact=True))
                    press("Enter")

                def fit():
                    assert page.evaluate(
                        "document.documentElement.scrollWidth<=innerWidth"
                    )
                    assert page.locator("dialog").evaluate(
                        "el=>el.scrollWidth<=el.clientWidth"
                    )

                tab(page.locator("input[name=username]"))
                kb.type("p01" if width > 400 else "p02")
                press("Tab")
                kb.type(PW)
                press("Enter")
                activate("Tạo phiên đo")
                page.locator("dialog .tabs").wait_for()
                fit()
                activate("Xác nhận tạo phiên")
                activate("Nộp tệp")
                element = page.locator("input[type=file]")

                def choose(name, data):
                    tab(element)
                    with page.expect_file_chooser() as f:
                        press("Enter")
                    assert f.value is choosers[-1]
                    f.value.set_files(
                        {"name": name, "mimeType": "text/csv", "buffer": data}
                    )

                choose("empty.csv", b"")
                page.get_by_role("alert").filter(has_text="không rỗng").wait_for()
                choose(
                    "focus-demo.csv",
                    (db.ROOT / "docs/phase-7/focus-demo.csv").read_bytes(),
                )
                fit()
                tab(page.locator(".uploadForm .primary"))
                with page.expect_response("**/complete"):
                    press("Enter")
                assert verifier.verify_one()
                page.get_by_text("Đang dùng", exact=True).wait_for()
                assert worker.run_one() and worker.run_one()
                press("Escape")
                page.locator("dialog").wait_for(state="detached")
                activate("Xem kết quả")
                page.get_by_text("Thống kê toàn phiên", exact=True).wait_for()
                page.locator(".trace.ch2 svg").wait_for()
                fit()
                activate("Phóng to")
                tab(page.get_by_role("button", name="Toàn bộ", exact=True))
                assert not errors, errors
                if os.getenv("PULSE_EVIDENCE"):
                    record = {
                        "browser": Path(os.environ[env]).stem,
                        "version": browser.version,
                        "width": width,
                        "keyboard": True,
                        "emptyFileCorrected": True,
                        "resultOpened": True,
                        "pageErrors": len(errors),
                    }
                    (
                        db.ROOT / f"docs/evidence/phase-7-keyboard-{width}.json"
                    ).write_text(json.dumps(record, indent=2) + "\n")
                browser.close()
        finally:
            srv.should_exit = True
            thread.join(timeout=10)

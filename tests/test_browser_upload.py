"""Optional real-browser integration test. Uses a private DB schema and disposable storage."""

import io
import os
import socket
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlsplit

import pytest
import uvicorn
from clients import PW
from PIL import Image

from server import db, storage, verifier, worker
from server.app import app


@pytest.mark.skipif(
    not os.environ.get("PULSE_BROWSER"), reason="optional local Chromium"
)
def test_browser_upload(trial, monkeypatch):
    from playwright.sync_api import sync_playwright

    with TemporaryDirectory() as temp, socket.socket() as listener:
        root = Path(temp)
        monkeypatch.setattr(storage, "ROOT", root / "storage")
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        cfg = uvicorn.Config(app, access_log=False, log_level="error")
        http = uvicorn.Server(cfg)
        thread = Thread(target=http.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if http.started:
                    break
                time.sleep(0.05)
            assert http.started
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    executable_path=os.environ["PULSE_BROWSER"], headless=True
                )
                page = browser.new_page(viewport={"width": 1280, "height": 840})
                page.set_default_timeout(15000)
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(f"http://127.0.0.1:{port}/")
                page.locator("input[name=username]").fill("p01")
                page.locator("input[name=password]").fill(PW)

                def click(name):
                    page.get_by_role("button", name=name, exact=True).click()

                click("Đăng nhập")
                click("Tạo phiên đo")
                click("Sleep")
                page.locator("dialog input[type=date]").fill("2026-10-29")
                large = bool(os.environ.get("PULSE_SAMPLE"))
                page.locator("input[name=start]").fill("22:57" if large else "23:59")
                page.locator("input[name=end]").fill("05:59" if large else "00:00")
                page.locator("input[name=overnight]").check()
                click("Xác nhận tạo phiên")
                click("Nộp tệp")
                sent = []

                def record(res):
                    if res.request.method == "PUT" and res.status == 200:
                        sent.append(int(urlsplit(res.url).path.split("/")[-1]))

                page.on("response", record)
                chosen = page.locator("input[type=file]")
                if os.environ.get("PULSE_SAMPLE"):
                    sample = Path(os.environ["PULSE_SAMPLE"])
                else:
                    sample = db.ROOT / "docs/phase-2/sleep-4.csv"
                    monkeypatch.setattr(storage, "PART", 40)
                page.route("**/parts/4?*", lambda route: route.abort(), times=1)
                chosen.set_input_files(sample)
                page.locator(".uploadForm .primary").click()
                page.get_by_role("alert").filter(has_text="Mất kết nối").wait_for(
                    timeout=60000
                )
                assert sent == [1, 2, 3]
                page.reload()
                click("Nộp tệp")
                with page.expect_file_chooser() as fc:
                    click("Chọn lại để tiếp tục")
                fc.value.set_files(sample)
                with page.expect_response("**/complete", timeout=120000):
                    page.locator(".uploadForm .primary").click()
                assert sent == list(
                    range(
                        1,
                        1 + (sample.stat().st_size + storage.PART - 1) // storage.PART,
                    )
                )
                assert verifier.verify_one()
                page.get_by_text("Đang dùng", exact=True).wait_for()
                assert not errors, errors
                page.set_viewport_size({"width": 375, "height": 780})
                assert page.locator("dialog").evaluate(
                    "(el)=>el.scrollWidth<=el.clientWidth"
                )
                png = io.BytesIO()
                Image.new("RGB", (10, 10)).save(png, "PNG")
                chosen.set_input_files(
                    {
                        "name": "2026-10-30.png",
                        "mimeType": "image/png",
                        "buffer": png.getvalue(),
                    }
                )
                page.locator("input[name=notes]").fill("Ảnh kiểm thử")
                with page.expect_response("**/complete"):
                    page.locator(".uploadForm .primary").click()
                assert verifier.verify_one()
                page.get_by_text("Ảnh kiểm thử", exact=True).wait_for()
                click("Đóng")
                page.get_by_text("Đã nộp CSV", exact=False).first.wait_for()
                click("Tệp và phiên bản")
                page.get_by_text("Ảnh kiểm thử", exact=True).wait_for()
                click("Xem kiểm tra và phân tích")
                page.get_by_role("button", name="Hủy tác vụ").wait_for()
                page.goto("about:blank")
                assert worker.run_one() and worker.run_one()
                page.goto(f"http://127.0.0.1:{port}/")
                click("Xem kết quả")
                page.locator(".trace.ch2 svg").wait_for()
                page.get_by_text("Đạt kiểm tra", exact=True).wait_for()
                page.get_by_text("Thống kê toàn phiên", exact=True).wait_for()
                assert page.locator("dialog").evaluate(
                    "(el)=>el.scrollWidth<=el.clientWidth"
                )
                with page.expect_response("**/signal?**"):
                    click("Phóng to")
                page.locator(".trace.ch2 svg").wait_for()
                click("Toàn bộ")
                page.set_viewport_size({"width": 1280, "height": 900})
                page.locator(".trace.ch2 svg").wait_for()
                if os.getenv("PULSE_SCREENSHOT"):
                    page.screenshot(path=os.environ["PULSE_SCREENSHOT"])
                click("Analyze data")
                page.get_by_text(
                    "Đã có kết quả cho đúng phiên bản đầu vào này.", exact=True
                ).wait_for()
                assert not errors, errors
                browser.close()
        finally:
            http.should_exit = True
            thread.join(timeout=10)

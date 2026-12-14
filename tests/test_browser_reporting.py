"""Optional real-browser integration test. Uses a private DB schema and disposable storage."""

import os
import socket
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import pytest
import uvicorn
from clients import PW
from test_phase6 import RAW, approve, sample

from server import storage, worker
from server.app import app


@pytest.mark.skipif(
    not os.environ.get("PULSE_BROWSER"), reason="optional local Chromium"
)
def test_browser_reporting(setup, monkeypatch):
    from playwright.sync_api import sync_playwright

    with TemporaryDirectory() as temp, socket.socket() as listener:
        root = Path(temp)
        monkeypatch.setattr(storage, "ROOT", root / "storage")
        admin, _, people = setup
        for i, day in enumerate(["25", "27", "29"]):
            path, rid = sample(
                admin,
                people["P01"],
                RAW.replace(b"-3", str(-3 - i).encode()),
                "NO_SOUND" if i == 1 else "SOUND",
                "2026-10-" + day,
            )
            if i < 2:
                approve(admin, path, rid)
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
                page.locator("input[name=username]").fill("admin")
                page.locator("input[name=password]").fill(PW)

                def click(name):
                    page.get_by_role("button", name=name, exact=True).click()

                click("Đăng nhập")
                click("Tổng quan")
                page.get_by_label("Từ ngày").fill("2026-10-23")
                page.get_by_label("Đến ngày").fill("2026-10-29")
                click("29/10/2026")
                click("Xem kết quả")
                for name in ["Chấp nhận", "Chọn làm kết quả chính thức"]:
                    click(name)
                    page.locator(".review6 textarea[name=reason]").fill("Đã đối chiếu")
                    click("Xác nhận")
                page.get_by_text("Đang dùng cho báo cáo", exact=True).wait_for()
                click("Đóng")
                click("Tổng quan")
                page.locator(".plot6 i").nth(2).wait_for()
                assert page.locator(".chosen6").count() == 3
                assert page.locator(".grid6 span").first.bounding_box()["height"] < 25
                page.get_by_label("Chọn tất cả").check()
                with page.expect_response(
                    lambda r: r.url.endswith("/exports") and r.request.method == "POST"
                ) as response:
                    click("Xuất báo cáo (3)")
                assert response.value.status == 202
                assert worker.run_one()
                with page.expect_download() as pending:
                    page.get_by_role("link", name="Tải PDF").click()
                assert pending.value.path().read_bytes().startswith(b"%PDF")
                for width in [1280, 375]:
                    page.set_viewport_size({"width": width, "height": 835})
                    if os.getenv("PULSE_REPORTS"):
                        page.screenshot(
                            path=Path(os.environ["PULSE_REPORTS"])
                            / f"dashboard-{width}.png",
                            full_page=True,
                        )
                    assert page.evaluate(
                        "document.documentElement.scrollWidth <= window.innerWidth"
                    )
                page.get_by_label("Âm thanh", exact=True).select_option("NO_SOUND")
                page.locator(".table6 tbody tr").first.wait_for()
                assert page.locator(".table6 tbody tr").count() == 1
                assert page.locator(".survey6").count() == 0
                for user in ["p01", "admin"]:
                    page = browser.new_page(viewport={"width": 1280, "height": 820})
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.set_default_timeout(10000)
                    page.goto(f"http://127.0.0.1:{port}/")
                    page.locator("input[name=username]").fill(user)
                    page.locator("input[name=password]").fill(PW)
                    click("Đăng nhập")
                    if user == "p01":
                        click("Tổng quan")
                        page.get_by_label("Từ ngày").fill("2026-10-23")
                        page.get_by_label("Đến ngày").fill("2026-10-29")
                        click("7 ngày")
                        page.locator(".survey6 summary").click()
                        assert page.locator(".survey6 .entry").count() == 3
                        click("29/10/2026")
                        click("Xem kết quả")
                        page.locator(".review6").wait_for()
                        assert page.locator(".review6 button:visible").count() == 0
                    else:
                        click("Tổng quan")
                        page.get_by_label("Từ ngày").fill("2026-10-23")
                        page.get_by_label("Đến ngày").fill("2026-10-29")
                        page.locator(".filters6 select").first.select_option("")
                        page.get_by_text(
                            "Chênh lệch theo nhóm", exact=False
                        ).first.wait_for()
                        page.get_by_text("1/1 người · 3 phiên", exact=False).wait_for()
                        click("Quản trị")
                        page.locator(".profiles6 summary").first.click()
                        page.locator(".profiles6 input[name=code]").fill("QA-Focus")
                        click("Tạo bản nháp")
                        page.on("dialog", lambda dlg: dlg.accept())
                        click("Công bố và khóa")
                        page.get_by_text("Đã công bố cấu hình.", exact=True).wait_for()
                        page.get_by_text("Nhật ký thao tác", exact=True).wait_for()
                assert not errors, errors
                browser.close()
        finally:
            http.should_exit = True
            thread.join(timeout=10)

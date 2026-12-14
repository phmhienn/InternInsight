"""One report snapshot, three renderers. Never treat user text as a formula or markup."""

import csv
import os
from pathlib import Path
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

MODES = {
    "preview": "Xem trước · Chưa xác nhận",
    "historical": "Lịch sử",
    "official": "Đã duyệt và chọn",
}
CONDITIONS = {
    "SOUND": "Có âm thanh",
    "NO_SOUND": "Không âm thanh",
    "UNKNOWN": "Chưa rõ",
}
DECISIONS = {"ACCEPTED": "Chấp nhận", "REJECTED": "Từ chối", "UNREVIEWED": "Chưa duyệt"}
COLUMNS = [
    "Chế độ",
    "Lập lúc",
    "Mốc lịch sử",
    "Nghiên cứu",
    "Người đo",
    "Ngày đo",
    "Phiên",
    "Loại",
    "Âm thanh",
    "Chỉ số",
    "Mã",
    "Giá trị",
    "Đơn vị",
    "Trạng thái",
    "Lý do thiếu",
    "Số dùng",
    "Số loại",
    "QC",
    "Phương pháp",
    "Cấu hình",
    "Bản CSV",
    "Bản thông tin",
    "Mã lần chạy",
    "SHA-256 CSV",
    "Quyết định tại mốc",
    "Người duyệt",
    "Lý do duyệt",
    "Lý do chọn",
    "Quyết định khi lập",
    "Ghi chú",
    "Mã duyệt",
    "Mã lựa chọn",
    "SHA-256 thuật toán",
]


def text_value(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def values(s):
    for m in s["metrics"]:
        series = m["value"] if isinstance(m["value"], dict) else {"": m["value"]}
        for label, value in series.items() or [("", None)]:
            yield [
                m["code"],
                label,
                value,
                m["unit"],
                m["status"],
                m["reason"],
                m["used"],
                m["excluded"],
            ]


def rows(snap):
    yield COLUMNS
    for s in snap["items"]:
        for metric in values(s):
            yield [
                MODES[snap["mode"]],
                snap["timestamp"],
                snap["asOf"],
                s["study"],
                s["person"],
                s["date"],
                s["session"],
                s["kind"],
                CONDITIONS[s["condition"]],
                *metric,
                s["qc"],
                s["method"],
                s["profile"],
                s["csv"],
                s["revision"],
                s["runId"],
                s["sha"],
                s["decision"],
                s["reviewer"],
                s["reason"],
                s["selectionReason"],
                s["latest"],
                snap["note"],
                s["reviewId"],
                s["selectionId"],
                s["digest"],
            ]


def spreadsheet(snap, path, fmt):
    if fmt == "CSV":
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            for row in rows(snap):
                writer.writerow(list(map(text_value, row)))
        return
    book = Workbook()
    ws = book.active
    ws.title = "Kết quả"
    ws.freeze_panes = "D2"
    ws.sheet_view.showGridLines = False
    for idx, row in enumerate(rows(snap), 1):
        ws.append(row)
        ws.row_dimensions[idx].height = 32 if idx == 1 else 38
        for i, value in enumerate(row, 1):
            cell = ws.cell(idx, i)
            if isinstance(value, str):
                cell.data_type = "s"
            if idx == 1:
                ws.column_dimensions[get_column_letter(i)].width = (
                    42 if i in (23, 24, 27, 28, 30, 31, 32, 33) else 25
                )
                cell.font = Font(bold=True, color="FFFFFF")
            if idx == 1 or idx % 2 == 0:
                cell.fill = PatternFill(
                    "solid", fgColor="213453" if idx == 1 else "EEF5FA"
                )
            cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.auto_filter.ref = ws.dimensions
    book.save(path)


def fonts():
    if "Pulse" not in pdfmetrics.getRegisteredFontNames():
        windows = Path(os.getenv("WINDIR", "C:/Windows")) / "Fonts"
        linux = Path("/usr/share/fonts/truetype/dejavu")
        for name, win, unix in [
            ("Pulse", "arial.ttf", "DejaVuSans.ttf"),
            ("PulseBold", "arialbd.ttf", "DejaVuSans-Bold.ttf"),
        ]:
            pdfmetrics.registerFont(
                TTFont(name, str(windows / win if os.name == "nt" else linux / unix))
            )


def pdf(snap, path):
    fonts()
    navy = "#192D4D"
    teal = "#087868"
    grey = "#4B6079"
    doc = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=33,
        rightMargin=33,
        topMargin=68,
        bottomMargin=50,
        title="PulseLab · Kết quả thử nghiệm",
        author="PulseLab",
    )

    def paragraph(value, size=9, bold=False, color=navy):
        style = ParagraphStyle(
            "report",
            fontName="PulseBold" if bold else "Pulse",
            fontSize=size,
            leading=size * 1.4,
            textColor=colors.HexColor(color),
        )
        return Paragraph(
            escape(str(value if value is not None else "—")).replace("\n", "<br/>"),
            style,
        )

    def header(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor(navy))
        canvas.rect(0, 789, A4[0], 53, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("PulseBold", 15)
        canvas.drawString(38, 810, "PulseLab")
        canvas.setFont("PulseBold", 10)
        canvas.drawRightString(557, 811, MODES[snap["mode"]])
        canvas.setFillColor(colors.HexColor(grey))
        canvas.setFont("Pulse", 8)
        canvas.drawString(38, 26, "Báo cáo thử nghiệm  ·  " + snap["timestamp"])
        canvas.drawRightString(557, 26, "Trang " + str(doc.page))
        canvas.restoreState()

    story = []
    for idx, s in enumerate(snap["items"]):
        if idx:
            story.append(PageBreak())
        story.extend(
            [
                paragraph(
                    s["person"] + "   /   " + s["kind"] + "   /   " + s["date"],
                    16,
                    True,
                ),
                Spacer(1, 5),
                paragraph(
                    s["study"]
                    + "   ·   "
                    + s["session"]
                    + "   ·   "
                    + CONDITIONS[s["condition"]]
                    + "   ·   QC "
                    + s["qc"],
                    10,
                    True,
                    teal,
                ),
                Spacer(1, 7),
                paragraph(
                    f"CSV v{s['csv']}   ·   Thông tin v{s['revision']}   ·   {s['profile']}   ·   {s['method']}",
                    9,
                    False,
                    grey,
                ),
            ]
        )
        if snap["asOf"]:
            story.append(paragraph("Mốc lịch sử  " + snap["asOf"]))
        story.extend(
            [
                paragraph(
                    "Quyết định tại mốc  "
                    + DECISIONS[s["decision"]]
                    + "   ·   Khi lập  "
                    + DECISIONS[s["latest"]]
                ),
                Spacer(1, 10),
            ]
        )
        tab = [
            [
                paragraph(h, 8, True, "#FFFFFF")
                for h in [
                    "Chỉ số / mã",
                    "Giá trị",
                    "Đơn vị",
                    "Dùng / loại",
                    "Lý do thiếu",
                ]
            ]
        ]
        for code, label, v, unit, status, reason, n, omitted in values(s):
            val = str(v) if v is not None else "—"
            tab.append(
                [
                    paragraph(t, 7.5)
                    for t in [
                        code + (" · " + label if label else ""),
                        val,
                        unit,
                        f"{n} / {omitted}" if n is not None else "—",
                        reason or "",
                    ]
                ]
            )
        table = Table(
            tab, colWidths=[132, 106, 42, 84, 152], repeatRows=1, hAlign="LEFT"
        )
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(navy)),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.HexColor("#EEF4F9"), colors.white],
                    ),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.extend([table, Spacer(1, 9), paragraph("Nguồn kết quả", 10, True, teal)])
        for title, value in [
            ("Lần chạy", s["runId"]),
            ("SHA-256 CSV", s["sha"]),
            ("SHA-256 thuật toán", s["digest"]),
            ("Người duyệt", s["reviewer"]),
            ("Lý do duyệt", s["reason"]),
            ("Lý do chọn", s["selectionReason"]),
            ("Ghi chú", snap["note"]),
        ]:
            if value:
                story.append(paragraph(title + "   ·   " + value, 8, False, grey))
        story.extend(
            [
                Spacer(1, 6),
                paragraph(
                    "Điểm và thời lượng thiếu căn cứ được để trống. Mã theo số dòng, không quy đổi sang thời gian. Đơn vị raw chưa xác nhận.",
                    8,
                ),
            ]
        )
    doc.build(story, onFirstPage=header, onLaterPages=header)


def write(snap, path, fmt):
    if fmt == "PDF":
        pdf(snap, path)
    else:
        spreadsheet(snap, path, fmt)

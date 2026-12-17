
import io
import re
import json
import math
import threading

from xml.sax.saxutils import escape

import matplotlib



def _office_embedded_korean_font():
    from pathlib import Path
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    candidates = [
        Path("/usr/share/fonts/truetype/nanum/NanumGothic.ttf"),
        Path("/usr/local/share/fonts/NanumGothic.ttf"),
        Path("C:/Windows/Fonts/malgun.ttf"),
    ]

    font_path = next(
        (p for p in candidates if p.is_file()),
        None
    )

    if font_path is None:
        raise RuntimeError(
            "PDF 한글 TTF 글꼴을 찾을 수 없습니다."
        )

    font_name = "OfficeKoreanEmbedded"

    if font_name not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(
            TTFont(font_name, str(font_path))
        )

    pdfmetrics.registerFontFamily(
        font_name,
        normal=font_name,
        bold=font_name,
        italic=font_name,
        boldItalic=font_name
    )

    return font_name



matplotlib.use("Agg")

import matplotlib.pyplot as plt

from matplotlib import font_manager

from docx import Document
from docx.shared import Inches, Pt
from docx.oxml.ns import qn

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image,
    Table,
    TableStyle
)

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont


PLOT_LOCK = threading.RLock()

MAX_CHARTS = 12
MAX_CHART_ROWS = 24
MAX_REPORT_CHARS = 200000

PDF_FONT = "OfficeKoreanEmbedded"


def korean_font():

    preferred = [
        "NanumGothic",
        "Noto Sans CJK KR",
        "Malgun Gothic",
        "AppleGothic"
    ]

    for name in preferred:

        for path in font_manager.findSystemFonts():

            try:

                prop = font_manager.FontProperties(
                    fname=path
                )

                if prop.get_name() == name:
                    return prop

            except Exception:
                continue

    return None


def finite_number(value):

    try:

        number = float(value)

        if math.isfinite(number):
            return number

    except (TypeError, ValueError):
        pass

    return None


def safe_filename(value):

    value = re.sub(
        r"[^a-zA-Z0-9가-힣_-]",
        "_",
        str(value)
    )

    return value[:80] or "chart"


def make_chart(
    title,
    records,
    label_key,
    series,
    chart_type="bar",
    font=None
):

    records = list(records)[:MAX_CHART_ROWS]

    if not records:
        return None

    labels = [
        str(row.get(label_key, "-"))
        for row in records
    ]

    usable = []

    for key, name in series:

        values = [
            finite_number(row.get(key))
            for row in records
        ]

        if any(value is not None for value in values):

            usable.append((
                name,
                [
                    float("nan") if value is None
                    else value
                    for value in values
                ]
            ))

    if not usable:
        return None

    with PLOT_LOCK:

        fig, ax = plt.subplots(
            figsize=(10, 5)
        )

        try:

            x = list(range(len(labels)))

            if chart_type == "line":

                for name, values in usable:

                    ax.plot(
                        x,
                        values,
                        marker="o",
                        linewidth=2,
                        label=name
                    )

            else:

                width = 0.8 / len(usable)

                for index, (name, values) in enumerate(usable):

                    positions = [
                        i + (
                            index - (len(usable)-1)/2
                        ) * width
                        for i in x
                    ]

                    ax.bar(
                        positions,
                        values,
                        width=width,
                        label=name
                    )

            ax.set_title(
                title,
                fontproperties=font,
                fontsize=15
            )

            ax.set_xticks(x)

            ax.set_xticklabels(
                labels,
                rotation=35 if len(labels) > 5 else 0,
                ha="right" if len(labels) > 5 else "center",
                fontproperties=font
            )

            ax.legend(prop=font)

            ax.grid(
                axis="y",
                alpha=0.25
            )

            ax.ticklabel_format(
                axis="y",
                style="plain"
            )

            fig.tight_layout()

            buffer = io.BytesIO()

            fig.savefig(
                buffer,
                format="png",
                dpi=150,
                bbox_inches="tight"
            )

            return buffer.getvalue()

        finally:

            plt.close(fig)


def generate_charts(result):

    analysis = result.get("advanced_analysis")

    if not analysis:
        return []

    charts = []

    font = korean_font()

    # 글꼴이 없는 서버에서는 깨진 한글 대신
    # 영문 제목과 범례를 사용합니다.

    korean = font is not None

    def add(
        sheet,
        key,
        title,
        records,
        label_key,
        series,
        chart_type="bar"
    ):

        if len(charts) >= MAX_CHARTS:
            return

        records = list(records or [])

        if not records:
            return

        original_count = len(records)

        if not korean:

            records = [
                {
                    **row,
                    label_key: str(index + 1)
                }
                for index, row in enumerate(records)
            ]

        png = make_chart(
            title,
            records,
            label_key,
            series,
            chart_type,
            font
        )

        if png:

            charts.append({
                "title": title,
                "filename": (
                    f"{len(charts)+1:02d}_"
                    f"{safe_filename(sheet)}_"
                    f"{key}.png"
                ),
                "png": png,
                "original_rows": original_count,
                "displayed_rows": min(
                    original_count,
                    MAX_CHART_ROWS
                ),
                "label_mode": (
                    "KOREAN" if korean else "INDEX"
                )
            })

    for sheet, data in analysis.get("sheets", {}).items():

        for item in data.get("specialized_analysis", []):

            kind = item.get("analysis_type")

            if kind == "SALES":

                series = [
                    ("sales", "매출" if korean else "Sales"),
                    ("cost", "비용" if korean else "Cost"),
                    ("profit", "이익" if korean else "Profit")
                ]

                add(
                    sheet,
                    "monthly_sales",
                    ("월별 경영 실적" + (" (만원)" if item.get("amount_unit") == "만원" else "")) if korean
                    else "Monthly performance",
                    item.get("by_month", []),
                    "month",
                    series,
                    "line"
                )

                add(
                    sheet,
                    "department_sales",
                    ("부서별 경영 실적" + (" (만원)" if item.get("amount_unit") == "만원" else "")) if korean
                    else "Department performance",
                    item.get("by_department", []),
                    "department",
                    series
                )

                add(
                    sheet,
                    "monthly_margin",
                    "월별 이익률 (%)" if korean
                    else "Monthly profit margin (%)",
                    item.get("by_month", []),
                    "month",
                    [
                        (
                            "profit_margin_pct",
                            "이익률" if korean else "Margin"
                        )
                    ],
                    "line"
                )

                achievement = item.get(
                    "target_achievement_pct"
                )

                if finite_number(achievement) is not None:

                    add(
                        sheet,
                        "target_achievement",
                        "매출 목표 달성률 (%)" if korean
                        else "Target achievement (%)",
                        [
                            {
                                "name": "목표" if korean else "Target",
                                "value": 100
                            },
                            {
                                "name": "실적" if korean else "Actual",
                                "value": achievement
                            }
                        ],
                        "name",
                        [
                            (
                                "value",
                                "달성률" if korean
                                else "Achievement"
                            )
                        ]
                    )

            elif kind == "SAFETY":

                series = [
                    (
                        "accidents",
                        "사고" if korean else "Accidents"
                    ),
                    (
                        "near_misses",
                        "아차사고" if korean else "Near misses"
                    )
                ]

                add(
                    sheet,
                    "site_safety",
                    "현장별 안전 실적" if korean
                    else "Safety by site",
                    item.get("by_site", []),
                    "site",
                    series
                )

                add(
                    sheet,
                    "monthly_safety",
                    "월별 안전 실적" if korean
                    else "Monthly safety",
                    item.get("by_month", []),
                    "month",
                    series,
                    "line"
                )

            elif kind == "TRADING":

                add(
                    sheet,
                    "direction_pnl",
                    "거래 방향별 순손익" if korean
                    else "PnL by direction",
                    item.get("by_direction", []),
                    "direction",
                    [
                        (
                            "sum",
                            "순손익" if korean else "Net PnL"
                        )
                    ]
                )

                add(
                    sheet,
                    "trade_outcomes",
                    "거래 결과" if korean
                    else "Trade outcomes",
                    [
                        {
                            "name": "승리" if korean else "Wins",
                            "count": item.get("wins")
                        },
                        {
                            "name": "패배" if korean else "Losses",
                            "count": item.get("losses")
                        },
                        {
                            "name": "본전" if korean else "Breakeven",
                            "count": item.get("breakeven")
                        }
                    ],
                    "name",
                    [
                        (
                            "count",
                            "거래 수" if korean else "Trades"
                        )
                    ]
                )

    return charts


def render_report_text(result):

    if result.get("status") != "DRAFT_READY":
        raise ValueError("다운로드 가능한 업무 결과가 없습니다.")

    output = result.get("output")

    if not isinstance(output, str) or not output.strip():
        raise ValueError("보고서 내용이 없습니다.")

    if len(output) > MAX_REPORT_CHARS:
        raise ValueError("보고서 최대 길이 초과")

    return output


def export_txt_v12(result):

    return render_report_text(result).encode("utf-8-sig")


def export_markdown_v12(result):

    return render_report_text(result).encode("utf-8")


def export_json_v12(result):

    return json.dumps(
        result,
        ensure_ascii=False,
        indent=2,
        allow_nan=False
    ).encode("utf-8")


def is_table_separator(line):

    cells = line.strip().strip("|").split("|")

    return all(
        re.fullmatch(r":?-{3,}:?", cell.strip())
        for cell in cells
    )


def report_blocks(text):

    lines = text.splitlines()

    index = 0

    while index < len(lines):

        line = lines[index].strip()

        if not line:

            index += 1
            continue

        if (
            line.startswith("|")
            and index + 1 < len(lines)
            and is_table_separator(lines[index + 1])
        ):

            rows = [
                [
                    cell.strip()
                    for cell in line.strip("|").split("|")
                ]
            ]

            index += 2

            while (
                index < len(lines)
                and lines[index].strip().startswith("|")
            ):

                rows.append([
                    cell.strip()
                    for cell in lines[index]
                    .strip()
                    .strip("|")
                    .split("|")
                ])

                index += 1

            if all(
                len(row) == len(rows[0])
                for row in rows
            ):

                yield ("table", rows)

            else:

                for row in rows:
                    yield ("text", " | ".join(row))

            continue

        if line.startswith("### "):

            yield ("h3", line[4:])

        elif line.startswith("## "):

            yield ("h2", line[3:])

        elif line.startswith("# "):

            yield ("h1", line[2:])

        elif line.startswith("- "):

            yield ("bullet", line[2:])

        else:

            yield ("text", line)

        index += 1


def chart_note(chart):

    notes = []

    if chart["original_rows"] > chart["displayed_rows"]:

        notes.append(
            f"전체 {chart['original_rows']}개 중 "
            f"앞 {chart['displayed_rows']}개 표시"
        )

    if chart.get("label_mode") == "INDEX":

        notes.append(
            "가로축은 원본 순서의 번호입니다."
        )

    return " / ".join(notes)


def inline_parts(value):
    for part in re.split(r"(\*\*[^*\n]+\*\*|`[^`\n]+`)", str(value)):
        if part.startswith("**") and part.endswith("**"):
            yield part[2:-2], True
        elif part.startswith("`") and part.endswith("`"):
            yield part[1:-1], False
        else:
            yield part, False


def pdf_inline(value):
    return "".join("<b>" + escape(t) + "</b>" if bold else escape(t) for t, bold in inline_parts(value))


def word_inline(paragraph, value):
    for text, bold in inline_parts(value):
        paragraph.add_run(text).bold = bold
    return paragraph


def export_docx_v12(result, charts=None):

    text = render_report_text(result)

    charts = charts or []

    document = Document()

    normal = document.styles["Normal"]

    normal.font.name = "맑은 고딕"
    normal.font.size = Pt(10)

    normal.element.get_or_add_rPr().rFonts.set(
        qn("w:eastAsia"),
        "맑은 고딕"
    )

    for kind, content in report_blocks(text):

        if kind == "h1":

            document.add_heading(content, level=0)

        elif kind == "h2":

            document.add_heading(content, level=1)

        elif kind == "h3":

            document.add_heading(content, level=2)

        elif kind == "bullet":

            word_inline(document.add_paragraph(style="List Bullet"), content)

        elif kind == "table":

            table = document.add_table(
                rows=0,
                cols=len(content[0])
            )

            table.style = "Table Grid"

            for row in content:

                cells = table.add_row().cells

                for cell, value in zip(cells, row):
                    word_inline(cell.paragraphs[0], value)

        else:

            word_inline(document.add_paragraph(), content)

    if charts:

        document.add_heading(
            "분석 그래프",
            level=1
        )

        for chart in charts:

            document.add_heading(
                chart["title"],
                level=2
            )

            document.add_picture(
                io.BytesIO(chart["png"]),
                width=Inches(6)
            )

            note = chart_note(chart)

            if note:
                document.add_paragraph(note)

    document.add_paragraph(
        "본 문서는 검토용 초안입니다."
    )

    buffer = io.BytesIO()

    document.save(buffer)

    return buffer.getvalue()


def export_pdf_v12(result, charts=None):

    from reportlab.platypus import KeepTogether, PageBreak

    text = render_report_text(result)

    charts = charts or []

    if PDF_FONT not in pdfmetrics.getRegisteredFontNames():

        _office_embedded_korean_font()

    styles = {}

    for name, size, leading in [
        ("h1", 21, 29),
        ("h2", 15, 22),
        ("h3", 12, 18),
        ("text", 10, 16),
        ("bullet", 10, 16),
        ("table", 8, 12)
    ]:

        styles[name] = ParagraphStyle(
            name,
            fontName=PDF_FONT,
            fontSize=size,
            leading=leading,
            spaceAfter=6,
            wordWrap="CJK",
            keepWithNext=name in ("h1", "h2", "h3")
        )

    buffer = io.BytesIO()

    pdf = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=45,
        bottomMargin=45,
        title="AI Office Agent V1.2.2 Report"
    )

    story = []

    for kind, content in report_blocks(text):

        if kind == "table":

            rows = [
                [
                    Paragraph(
                        pdf_inline(cell),
                        styles["table"]
                    )
                    for cell in row
                ]
                for row in content
            ]

            table = Table(
                rows,
                colWidths=[
                    pdf.width / len(rows[0])
                ] * len(rows[0]),
                repeatRows=1
            )

            table.setStyle(TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#E8EDF3")
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.lightgrey
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP"
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    6
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    6
                )
            ]))

            story.extend([
                table,
                Spacer(1, 12)
            ])

        else:

            value = str(content)

            if kind == "bullet":
                value = "- " + value

            story.append(
                Paragraph(
                    pdf_inline(value),
                    styles[kind]
                )
            )

    if charts:

        story.append(PageBreak())
        story.append(
            Paragraph(
                "분석 그래프",
                styles["h2"]
            )
        )

        for chart in charts:

            chart_group = [
                Paragraph(
                    escape(chart["title"]),
                    styles["h3"]
                )
            ]

            image = Image(
                io.BytesIO(chart["png"])
            )

            scale = min(
                pdf.width / image.imageWidth,
                310 / image.imageHeight
            )

            image.drawWidth = (
                image.imageWidth * scale
            )

            image.drawHeight = (
                image.imageHeight * scale
            )

            chart_group.append(image)

            note = chart_note(chart)

            if note:

                chart_group.append(
                    Paragraph(
                        escape(note),
                        styles["text"]
                    )
                )

            chart_group.append(Spacer(1, 12))

            story.append(
                KeepTogether(chart_group)
            )

    story.append(
        Paragraph(
            "본 문서는 검토용 초안입니다.",
            styles["text"]
        )
    )

    def page_number(canvas, doc):

        canvas.saveState()

        canvas.setFont(PDF_FONT, 9)

        canvas.drawCentredString(
            A4[0] / 2,
            22,
            f"AI Office Agent V1.2.2 | {doc.page}"
        )

        canvas.restoreState()

    pdf.build(
        story,
        onFirstPage=page_number,
        onLaterPages=page_number
    )

    return buffer.getvalue()


def build_downloads(result):

    charts = generate_charts(result)

    return {
        "charts": charts,
        "files": {
            "report.txt": export_txt_v12(result),
            "report.md": export_markdown_v12(result),
            "report.docx": export_docx_v12(
                result, charts
            ),
            "report.pdf": export_pdf_v12(
                result, charts
            ),
            "analysis.json": export_json_v12(result)
        }
    }

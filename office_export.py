
import io
import re

from docx import Document


def export_txt(text):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("다운로드할 결과가 없습니다.")

    return text.encode("utf-8-sig")


def export_markdown(text):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("다운로드할 결과가 없습니다.")

    return text.encode("utf-8")


def export_docx(text):

    if not isinstance(text, str) or not text.strip():
        raise ValueError("다운로드할 결과가 없습니다.")

    document = Document()

    document.add_heading(
        "AI Office Agent 업무 결과",
        0
    )

    document.add_paragraph(
        "AI 생성 결과 — 사용자 검토용 초안"
    )

    for line in text.splitlines():

        line = line.strip()

        if not line:
            continue

        heading = re.match(
            r"^(#{1,6})\s+(.+)$",
            line
        )

        if heading:

            document.add_heading(
                heading.group(2).replace("**", ""),
                level=min(len(heading.group(1)), 4)
            )

        elif line.startswith(("- ", "* ")):

            document.add_paragraph(
                line[2:].replace("**", ""),
                style="List Bullet"
            )

        elif line == "---":

            continue

        else:

            document.add_paragraph(
                line.replace("**", "")
            )

    buffer = io.BytesIO()

    document.save(buffer)

    return buffer.getvalue()

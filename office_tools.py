
import io
import json
import math
import zipfile

from pathlib import Path

import pandas as pd

from pypdf import PdfReader
from docx import Document


MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_TEXT_LENGTH = 150000
MAX_ROWS = 50000
MAX_COLUMNS = 200
MAX_PAGES = 100
MAX_SHEETS = 10

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".csv",
    ".xlsx"
}


def decode_text(raw):

    for encoding in (
        "utf-8-sig",
        "cp949",
        "euc-kr"
    ):

        try:
            return raw.decode(encoding)

        except UnicodeDecodeError:
            continue

    raise ValueError("지원하지 않는 문자 인코딩")


def validate_file(filename, raw):

    if type(filename) is not str:
        raise ValueError("잘못된 파일명")

    if type(raw) is not bytes:
        raise ValueError("잘못된 파일 데이터")

    if not raw:
        raise ValueError("빈 파일")

    if len(raw) > MAX_FILE_BYTES:
        raise ValueError("최대 파일 크기 10MB 초과")

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("지원하지 않는 파일 형식")

    if extension in {".docx", ".xlsx"}:

        with zipfile.ZipFile(io.BytesIO(raw)) as archive:

            entries = archive.infolist()

            if len(entries) > 2000:
                raise ValueError("압축 파일 항목 초과")

            if sum(
                item.file_size for item in entries
            ) > 50 * 1024 * 1024:

                raise ValueError("압축 해제 용량 초과")

    return extension


def read_document(filename, raw):

    extension = validate_file(filename, raw)

    metadata = {
        "filename": Path(filename).name,
        "extension": extension,
        "file_size": len(raw)
    }

    if extension == ".txt":

        text = decode_text(raw)

    elif extension == ".pdf":

        reader = PdfReader(io.BytesIO(raw))

        if reader.is_encrypted:
            raise ValueError("암호화 PDF 미지원")

        if len(reader.pages) > MAX_PAGES:
            raise ValueError("최대 PDF 페이지 수 초과")

        pages = []

        for index, page in enumerate(reader.pages, 1):

            content = page.extract_text() or ""

            pages.append(
                f"[페이지 {index}]\n{content}"
            )

        text = "\n\n".join(pages)

        metadata["pages"] = len(reader.pages)

        if not any(
            p.split("\n", 1)[-1].strip()
            for p in pages
        ):

            raise ValueError(
                "텍스트 추출 불가: OCR 필요"
            )

    elif extension == ".docx":

        document = Document(io.BytesIO(raw))

        parts = [
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        for index, table in enumerate(
            document.tables, 1
        ):

            parts.append(f"[표 {index}]")

            for row in table.rows:

                parts.append(
                    " | ".join(
                        cell.text
                        for cell in row.cells
                    )
                )

        text = "\n".join(parts)

        metadata["tables"] = len(document.tables)

    else:

        raise ValueError("문서 형식이 아닙니다")

    if not text.strip():
        raise ValueError("추출된 문서 내용 없음")

    metadata["original_characters"] = len(text)
    metadata["truncated"] = len(text) > MAX_TEXT_LENGTH

    return {
        "status": "DOCUMENT_READY",
        "metadata": metadata,
        "text": text[:MAX_TEXT_LENGTH]
    }


def safe_number(value):

    try:

        value = float(value)

        return value if math.isfinite(value) else None

    except (TypeError, ValueError):

        return None


def analyze_dataframe(frame):

    if len(frame) > MAX_ROWS:
        raise ValueError("최대 데이터 행 수 초과")

    if len(frame.columns) > MAX_COLUMNS:
        raise ValueError("최대 데이터 열 수 초과")

    numeric = {}

    for column in frame.select_dtypes(
        include="number"
    ).columns:

        series = frame[column].dropna()

        if series.empty:
            continue

        numeric[str(column)] = {
            "count": int(series.count()),
            "sum": safe_number(series.sum()),
            "mean": safe_number(series.mean()),
            "median": safe_number(series.median()),
            "min": safe_number(series.min()),
            "max": safe_number(series.max()),
            "std": safe_number(series.std())
        }

    preview = json.loads(
        frame.head(10).to_json(
            orient="records",
            force_ascii=False,
            date_format="iso"
        )
    )

    return {
        "rows": int(len(frame)),
        "columns": int(len(frame.columns)),

        "column_names": [
            str(c) for c in frame.columns
        ],

        "data_types": {
            str(c): str(t)
            for c, t in frame.dtypes.items()
        },

        "missing_total": int(
            frame.isna().sum().sum()
        ),

        "missing_by_column": {
            str(c): int(n)
            for c, n in frame.isna().sum().items()
        },

        "duplicate_rows": int(
            frame.duplicated().sum()
        ),

        "numeric_statistics": numeric,
        "preview": preview
    }


def read_dataset(filename, raw):

    extension = validate_file(filename, raw)

    if extension == ".csv":

        frame = pd.read_csv(
            io.StringIO(decode_text(raw)),
            nrows=MAX_ROWS + 1
        )

        sheets = {
            "CSV": analyze_dataframe(frame)
        }

    elif extension == ".xlsx":

        sheets = {}

        with pd.ExcelFile(
            io.BytesIO(raw),
            engine="openpyxl"
        ) as workbook:

            if len(workbook.sheet_names) > MAX_SHEETS:
                raise ValueError("최대 시트 수 초과")

            for sheet in workbook.sheet_names:

                frame = workbook.parse(
                    sheet,
                    nrows=MAX_ROWS + 1
                )

                sheets[sheet] = analyze_dataframe(
                    frame
                )

    else:

        raise ValueError("데이터 형식이 아닙니다")

    return {
        "status": "DATASET_READY",
        "filename": Path(filename).name,
        "sheet_count": len(sheets),
        "sheets": sheets
    }


def process_file(filename, raw):

    extension = validate_file(filename, raw)

    if extension in {".csv", ".xlsx"}:

        return read_dataset(filename, raw)

    return read_document(filename, raw)


import re
import math
import json
import io

from collections import Counter

import pandas as pd

from office_tools import (
    process_file,
    validate_file,
    decode_text
)

from advanced_analysis import advanced_analyze
from task_router import route_task
from mvp_gateway import prepare_task, prepare_result


TASKS = (
    "DOCUMENT_SUMMARY",
    "DOCUMENT_ANALYSIS",
    "REPORT_DRAFT",
    "EMAIL_DRAFT",
    "TEXT_CLASSIFICATION",
    "DATA_ANALYSIS",
    "TASK_PLANNING"
)

TASK_NAMES = {
    "DOCUMENT_SUMMARY": "문서 요약",
    "DOCUMENT_ANALYSIS": "문서 분석",
    "REPORT_DRAFT": "보고서 작성",
    "EMAIL_DRAFT": "이메일 작성",
    "TEXT_CLASSIFICATION": "텍스트 분류",
    "DATA_ANALYSIS": "데이터 분석",
    "TASK_PLANNING": "업무 계획 수립"
}

STOPWORDS = {
    "그리고", "그러나", "따라서",
    "대한", "위한", "관련", "통해",
    "있는", "하는", "있다", "한다",
    "것이다", "됩니다", "입니다",
    "있습니다", "합니다", "해주세요",
    "작성해줘", "분석해줘", "요약해줘",
    "the", "and", "for", "with",
    "this", "that", "from"
}

CATEGORY_WORDS = {
    "재무·회계": [
        "매출", "비용", "이익", "예산",
        "회계", "재무", "손익", "결산"
    ],
    "인사·총무": [
        "채용", "인사", "직원", "급여",
        "근태", "복지", "휴가", "교육"
    ],
    "안전·보건": [
        "안전", "사고", "위험", "보건",
        "재해", "점검", "보호구", "아차사고"
    ],
    "영업·마케팅": [
        "고객", "영업", "광고", "판매",
        "마케팅", "계약", "홍보"
    ],
    "IT·개발": [
        "개발", "코드", "서버", "데이터",
        "프로그램", "시스템", "API", "오류"
    ],
    "생산·품질": [
        "생산", "품질", "불량", "공정",
        "설비", "제조", "검사"
    ],
    "투자·거래": [
        "투자", "거래", "수익률", "손절",
        "익절", "레버리지", "포지션"
    ]
}


def keywords(text, limit=10):

    words = re.findall(
        r"[가-힣]{2,}|[A-Za-z][A-Za-z0-9]{1,}",
        text.lower()
    )

    counts = Counter(
        word for word in words
        if word not in STOPWORDS
    )

    return [
        {"keyword": word, "count": count}
        for word, count in counts.most_common(limit)
    ]


def split_sentences(text):

    return [
        sentence.strip()
        for sentence in re.split(
            r"(?<=[.!?。])\s+|\n+",
            text
        )
        if len(sentence.strip()) >= 5
    ]


def summarize_text(text, limit=5):

    sentences = split_sentences(text)

    if not sentences:
        return [text.strip()] if text.strip() else []

    frequency = {
        item["keyword"]: item["count"]
        for item in keywords(text, 30)
    }

    scored = []

    for index, sentence in enumerate(sentences):

        words = re.findall(
            r"[가-힣]{2,}|[A-Za-z][A-Za-z0-9]{1,}",
            sentence.lower()
        )

        score = sum(
            frequency.get(word, 0)
            for word in words
        ) / math.sqrt(max(len(words), 1))

        scored.append((index, score, sentence))

    selected = sorted(
        scored,
        key=lambda item: (-item[1], item[0])
    )[:limit]

    selected.sort(key=lambda item: item[0])

    return [item[2] for item in selected]


def document_summary(text):

    sentences = summarize_text(text, 5)
    terms = keywords(text)

    lines = [
        "# 문서 핵심 요약",
        "",
        "## 주요 내용"
    ]

    lines.extend(
        f"- {sentence}"
        for sentence in sentences
    )

    lines.extend([
        "",
        "## 핵심 키워드",
        ", ".join(
            item["keyword"] for item in terms
        ) or "추출된 키워드 없음",
        "",
        "※ 원문 문장 추출 방식의 요약입니다."
    ])

    return "\n".join(lines)


def document_analysis(text):

    sentences = split_sentences(text)
    terms = keywords(text)

    lines = [
        "# 문서 분석 보고서",
        "",
        "## 문서 기본 정보",
        f"- 전체 문자 수: {len(text):,}",
        f"- 추출 문장 수: {len(sentences):,}",
        "",
        "## 주요 내용"
    ]

    lines.extend(
        f"- {sentence}"
        for sentence in summarize_text(text, 5)
    )

    lines.extend([
        "",
        "## 주요 키워드 빈도"
    ])

    lines.extend(
        f"- {item['keyword']}: {item['count']}회"
        for item in terms
    )

    lines.extend([
        "",
        "## 검토 권고 사항",
        "- 주요 수치의 원본 근거를 확인하십시오.",
        "- 누락된 일정과 담당자를 확인하십시오.",
        "- 최종 문서의 사실관계를 검토하십시오.",
        "",
        "※ 의미 추론이 아닌 규칙 기반 분석입니다."
    ])

    return "\n".join(lines)


def classify_text(text):

    scores = {}

    lowered = text.lower()

    for category, terms in CATEGORY_WORDS.items():

        scores[category] = sum(
            lowered.count(term.lower())
            for term in terms
        )

    ordered = sorted(
        scores.items(),
        key=lambda item: -item[1]
    )

    maximum = ordered[0][1]

    if maximum == 0:

        category = "기타·미분류"

    else:

        category = " / ".join(
            name for name, score in ordered
            if score == maximum
        )

    lines = [
        "# 텍스트 분류 결과",
        "",
        f"## 주요 분류: {category}",
        "",
        "## 분야별 키워드 점수"
    ]

    lines.extend(
        f"- {name}: {score}점"
        for name, score in ordered
    )

    lines.extend([
        "",
        "※ 점수는 키워드 일치 횟수이며",
        "확률이나 AI 신뢰도가 아닙니다."
    ])

    return "\n".join(lines)


def email_draft(request, reference=""):

    purpose = request.strip()

    if "사과" in purpose:
        opening = "불편을 드린 점에 대해 사과드립니다."
        closing = "관련 사항을 확인하고 후속 조치를 검토하겠습니다."

    elif "회의" in purpose:
        opening = "회의 관련 사항을 안내드립니다."
        closing = "일정과 참석 가능 여부를 확인 부탁드립니다."

    elif "요청" in purpose:
        opening = "업무 관련하여 요청 사항을 전달드립니다."
        closing = "검토 후 회신 부탁드립니다."

    elif "감사" in purpose:
        opening = "도움과 협조에 감사드립니다."
        closing = "앞으로도 많은 협조 부탁드립니다."

    else:
        opening = "업무 관련 사항을 전달드립니다."
        closing = "내용 확인 후 회신 부탁드립니다."

    lines = [
        "# 이메일 초안",
        "",
        "제목: 업무 관련 안내 [제목 검토 필요]",
        "",
        "수신: [수신자 입력]",
        "",
        "안녕하세요.",
        "",
        opening,
        "",
        "전달할 사항:",
        purpose
    ]

    if reference.strip():
        lines.extend([
            "",
            "참고 내용:",
            *summarize_text(reference, 3)
        ])

    lines.extend([
        "",
        closing,
        "",
        "감사합니다.",
        "",
        "[발신자 이름]",
        "",
        "※ 발송 전 수신자와 세부 내용을 확인하십시오."
    ])

    return "\n".join(lines)


def task_plan(request, reference=""):

    lines = [
        "# 업무 실행 계획",
        "",
        "## 업무 목표",
        request.strip(),
        "",
        "## 단계별 실행 계획",
        "",
        "### 1단계: 요구사항 확인",
        "- [ ] 업무 범위 및 목표 확정",
        "- [ ] 담당자와 마감일 확인",
        "",
        "### 2단계: 준비",
        "- [ ] 필요 자료 및 자원 확보",
        "- [ ] 위험 요소와 우선순위 확인",
        "",
        "### 3단계: 실행",
        "- [ ] 세부 업무 수행",
        "- [ ] 진행 상황 기록",
        "",
        "### 4단계: 검토",
        "- [ ] 결과와 목표 비교",
        "- [ ] 오류 및 누락 사항 수정",
        "",
        "### 5단계: 완료",
        "- [ ] 최종 결과 정리",
        "- [ ] 담당자 검토 및 승인 요청",
        "",
        "## 일정",
        "- 시작일: [확정 필요]",
        "- 종료일: [확정 필요]",
        "- 담당자: [확정 필요]"
    ]

    if reference.strip():
        lines.extend([
            "",
            "## 참고 자료",
            *summarize_text(reference, 5)
        ])

    return "\n".join(lines)


def normalize_column(value):

    return re.sub(
        r"[\s_\-()/％%]",
        "",
        str(value).lower()
    )


def prepare_dataframe(frame):

    frame = frame.copy()

    aliases = {
        "목표매출": {
            "목표액",
            "목표액만원",
            "매출목표",
            "매출목표만원",
            "목표매출",
            "목표매출액",
            "목표매출만원",
            "목표매출액만원",
            "target",
            "targetsales"
        },
        "월": {
            "월", "월별", "기준월",
            "연월", "month", "yearmonth"
        },
        "부서": {
            "부서", "부서명", "팀",
            "팀명", "department", "team"
        }
    }

    for canonical, candidates in aliases.items():

        matches = [
            col for col in frame.columns
            if normalize_column(col) in candidates
        ]

        if len(matches) > 1:
            raise ValueError(
                f"중복 의미의 열 발견: {canonical}"
            )

        if len(matches) == 1:
            frame = frame.rename(
                columns={matches[0]: canonical}
            )

    return frame


def add_sales_metrics(result):

    for item in result.get("specialized_analysis", []):

        if item.get("analysis_type") != "SALES":
            continue

        monthly = item.get("by_month", [])

        if not monthly:
            continue

        def month_key(row):

            value = str(row.get("month", "")).strip()

            match = re.fullmatch(
                r"(\d{4})[-/](\d{1,2})",
                value
            )

            if match:
                year, month = map(int, match.groups())

                if 1 <= month <= 12:
                    return ("year_month", year * 12 + month)

            match = re.fullmatch(
                r"(\d{1,2})월?",
                value
            )

            if match:
                month = int(match.group(1))

                if 1 <= month <= 12:
                    return ("month", month)

            return None

        keys = [month_key(row) for row in monthly]

        if (
            any(key is None for key in keys)
            or len({key[0] for key in keys}) != 1
            or len(set(keys)) != len(keys)
        ):

            item["growth_status"] = (
                "MONTH_FORMAT_NOT_RECOGNIZED"
            )

            continue

        monthly.sort(key=lambda row: month_key(row)[1])

        previous = None

        for row in monthly:

            row["sales_growth_pct"] = None
            row["profit_growth_pct"] = None

            consecutive = (
                previous is not None
                and month_key(row)[1]
                - month_key(previous)[1] == 1
            )

            if consecutive:

                for source, target in [
                    ("sales", "sales_growth_pct"),
                    ("profit", "profit_growth_pct")
                ]:

                    old = previous.get(source)
                    new = row.get(source)

                    if (
                        old is not None
                        and new is not None
                        and old > 0
                    ):

                        row[target] = round(
                            (new - old) / old * 100,
                            6
                        )

            previous = row

        item["growth_status"] = "CALCULATED"

    return result


def analyze_dataframe_v12(frame, initial_balance=None):

    prepared = prepare_dataframe(frame)

    result = advanced_analyze(
        prepared,
        initial_balance=initial_balance
    )

    result = add_sales_metrics(result)
    for item in result.get("specialized_analysis", []):
        if item.get("analysis_type") == "SALES":
            # Only label currency when both source monetary columns explicitly agree.
            cols = [str(c) for c in frame.columns]
            sales = [c for c in cols if "매출" in c and "목표" not in c]
            costs = [c for c in cols if "비용" in c or "원가" in c]
            item["amount_unit"] = "만원" if len(sales)==len(costs)==1 and all("만원" in c for c in sales+costs) else None
    return result


def analyze_dataset(
    filename,
    raw,
    initial_balance=None
):

    validate_file(filename, raw)

    extension = filename.lower().rsplit(".", 1)[-1]

    if extension == "csv":

        frame = pd.read_csv(
            io.StringIO(decode_text(raw)),
            nrows=50001
        )

        frames = {"CSV": frame}

    elif extension == "xlsx":

        with pd.ExcelFile(
            io.BytesIO(raw),
            engine="openpyxl"
        ) as excel:

            if len(excel.sheet_names) > 10:
                raise ValueError("최대 10개 시트 허용")

            frames = {
                name: excel.parse(
                    name,
                    nrows=50001
                )
                for name in excel.sheet_names
            }

    else:

        raise ValueError("CSV 또는 XLSX 파일이 필요합니다.")

    return {
        "filename": filename,
        "sheet_count": len(frames),
        "sheets": {
            name: analyze_dataframe_v12(
                frame,
                initial_balance
            )
            for name, frame in frames.items()
        }
    }


def format_number(value):

    if value is None:
        return "계산 불가"

    return f"{float(value):,.2f}"




def management_review(analysis, selection=None):
    """Render only Python-owned facts; AI may prioritize known evidence IDs."""
    import json
    sections = []
    for sheet, result in analysis["sheets"].items():
        for item in result.get("specialized_analysis", []):
            if item.get("analysis_type") != "SALES":
                continue
            facts = {}
            months = item.get("by_month", [])
            mismatch = [r for r in months if r.get("sales_growth_pct") is not None and r.get("profit_growth_pct") is not None and r["sales_growth_pct"] > 0 and r["profit_growth_pct"] < 0]
            if mismatch:
                r = min(mismatch, key=lambda r:r["profit_growth_pct"])
                facts["growth_gap"] = (f"{r['month']} 매출 성장률 {r['sales_growth_pct']:.2f}%, 이익 성장률 {r['profit_growth_pct']:.2f}%: 매출 증가에도 이익이 감소했습니다.", "해당 월의 비용 항목과 판매 구성을 비교 검토하십시오.")
            ranked = [r for r in item.get("by_department", []) if r.get("profit_margin_pct") is not None]
            if len(ranked)>1:
                low=min(ranked,key=lambda r:r["profit_margin_pct"]); high=max(ranked,key=lambda r:r["profit_margin_pct"])
                if low["profit_margin_pct"] < high["profit_margin_pct"]:
                    facts["margin_gap"]=(f"{low['department']} 이익률 {low['profit_margin_pct']:.2f}%와 {high['department']} 이익률 {high['profit_margin_pct']:.2f}% 사이에 차이가 있습니다.", "부서별 비용 구조와 상품 구성을 비교하십시오.")
            declines=[r for r in months if r.get("sales_growth_pct") is not None and r["sales_growth_pct"]<0]
            if declines:
                r=min(declines,key=lambda r:r["sales_growth_pct"])
                facts["sales_decline"]=(f"{r['month']} 매출 성장률 {r['sales_growth_pct']:.2f}%로 전월 대비 감소했습니다.", "매출 감소 월의 주문 및 고객 변동을 점검하십시오.")
            diff=item.get("target_difference")
            if diff is not None and diff<0:
                facts["target_shortfall"]=(f"목표 미달 금액은 {abs(diff):,.2f}입니다(원본 단위).", "목표 대비 실적 차이를 세부 항목별로 점검하십시오.")
            sections.append((sheet,item,facts))
    # Strict schema: no arbitrary AI prose or numeric claims are published.
    allowed={k for _,_,facts in sections for k in facts}
    order=[]; accepted=False
    if selection is not None:
        try:
            obj=json.loads(selection)
            ids=obj["priority_ids"]
            if set(obj)=={"priority_ids"} and isinstance(ids,list) and all(isinstance(k,str) and k in allowed for k in ids) and len(ids)==len(set(ids)) and set(ids)==allowed:
                order=ids; accepted=True
        except (ValueError,TypeError,KeyError):
            pass
    lines=["## 경영 해석 (검토 필요)", "", "해석 방식: " + ("AI 근거 우선순위 선택 · Python 문장 및 수치 생성" if accepted else "Python 기반 평가 (AI 선택 미사용 또는 검증 실패)")]
    for sheet,item,facts in sections:
        keys=([k for k in order if k in facts] if accepted else list(facts))[:3]
        lines.extend(["",f"### {sheet} 주요 문제점 및 검토 사항"])
        lines.extend("- "+facts[k][0] for k in keys)
        if len(keys)<3: lines.append("- 추가 문제점을 확정할 근거가 부족합니다.")
        lines.extend(["", "### 경영 개선 방안"])
        lines.extend("- "+facts[k][1] for k in keys)
        if len(keys)<3: lines.append("- 추가 자료 확보 후 개선 과제를 확정하십시오.")
        lines.extend(["", "### 종합 평가"])
        a=item.get("target_achievement_pct"); margin=item.get("profit_margin_pct")
        if a is not None: lines.append(f"- 목표 달성률: {a:.2f}%.")
        else: lines.append("- 목표 달성률을 확정할 수 없습니다.")
        if margin is not None: lines.append(f"- 전체 이익률: {margin:.2f}%.")
        lines.append("- 관찰된 실적을 바탕으로 검토하되 원인은 추가 자료로 확인하십시오.")
    return "\n".join(lines), sorted(allowed), accepted


def data_report(analysis, *, api_calls=0):

    lines = [
        "# 데이터 분석 보고서",
        "",
        f"분석 파일: {analysis['filename']}",
        "",
        "※ 금액은 원본 데이터의 단위를 따릅니다."
    ]

    for sheet, result in analysis["sheets"].items():

        lines.extend([
            "",
            f"## {sheet}",
            f"- 데이터 행: {result['rows']:,}",
            f"- 데이터 열: {result['columns']:,}",
            f"- 결측값: {result.get('missing_values', 0)}",
            f"- 중복 행: {result.get('duplicate_rows', 0)}"
        ])

        for item in result.get("specialized_analysis", []):

            kind = item.get("analysis_type")

            if kind == "SALES":

                lines.extend([
                    "",
                    "### 매출 및 경영 실적"
                ])

                metrics = [
                    ("전체 매출", "total_sales", ""),
                    ("전체 비용", "total_cost", ""),
                    ("전체 이익", "total_profit", ""),
                    ("목표 매출", "total_target", ""),
                    ("목표 대비 차이", "target_difference", ""),
                    ("이익률", "profit_margin_pct", "%"),
                    ("목표 달성률", "target_achievement_pct", "%")
                ]

                for label, key, unit in metrics:

                    value = item.get(key)

                    lines.append(
                        f"- {label}: "
                        f"{format_number(value)}"
                        f"{unit if value is not None else ''}"
                    )

                departments = item.get(
                    "by_department", []
                )

                if departments:

                    best = max(
                        departments,
                        key=lambda row: row["sales"]
                    )

                    lines.extend([
                        "",
                        "### 부서별 성과",
                        "- 최고 매출 부서: " + ", ".join(str(row["department"]) for row in departments if row["sales"] == best["sales"])
                    ])

                if departments:
                    ranked = [r for r in departments if r.get("profit_margin_pct") is not None]
                    if ranked:
                        best_margin = max(ranked, key=lambda r: r["profit_margin_pct"])
                        names = ", ".join(str(row["department"]) for row in ranked if row["profit_margin_pct"] == best_margin["profit_margin_pct"])
                        lines.append(f"- 최고 이익률 부서: {names} ({best_margin['profit_margin_pct']:.2f}%)")

                    lines.extend([
                        "",
                        "| 부서 | 매출 | 비용 | 이익 | 이익률 |",
                        "|---|---:|---:|---:|---:|"
                    ])

                    for row in departments:

                        department = str(
                            row.get("department", "-")
                        ).replace("|", "/").replace("\\n", " ")

                        margin = row.get("profit_margin_pct")

                        margin_text = (
                            f"{margin:.2f}%"
                            if margin is not None
                            else "-"
                        )

                        lines.append(
                            f"| {department} | "
                            f"{format_number(row.get('sales'))} | "
                            f"{format_number(row.get('cost'))} | "
                            f"{format_number(row.get('profit'))} | "
                            f"{margin_text} |"
                        )

                monthly = item.get("by_month", [])

                if monthly:

                    lines.extend([
                        "",
                        "### 월별 실적",
                        "| 월 | 매출 | 비용 | 이익 | 매출 성장률 | 이익 성장률 |",
                        "|---|---:|---:|---:|---:|---:|"
                    ])

                    for row in monthly:

                        growth = row.get("sales_growth_pct")

                        profit_growth = row.get("profit_growth_pct")

                        profit_growth_text = (
                            f"{profit_growth:.2f}%"
                            if profit_growth is not None
                            else "-"
                        )

                        growth_text = (
                            f"{growth:.2f}%"
                            if growth is not None
                            else "-"
                        )

                        lines.append(
                            f"| {row['month']} | "
                            f"{format_number(row.get('sales'))} | "
                            f"{format_number(row.get('cost'))} | "
                            f"{format_number(row.get('profit'))} | "
                            f"{growth_text} | "
                            f"{profit_growth_text} |"
                        )

                achievement = item.get(
                    "target_achievement_pct"
                )

                lines.extend([
                    "",
                    "### 성과 평가 및 검토 권고"
                ])

                difference = item.get("target_difference")

                if difference is not None:

                    if difference > 0:
                        lines.append(
                            "- 목표 초과 달성 금액: "
                            + format_number(difference)
                        )

                    elif difference < 0:
                        lines.append(
                            "- 목표 미달 금액: "
                            + format_number(abs(difference))
                        )

                    else:
                        lines.append("- 목표 매출과 실제 매출 일치")

                if achievement is not None:

                    if achievement >= 100:
                        lines.append("- 전체 매출 목표 달성")
                    else:
                        lines.append("- 전체 매출 목표 미달")
                        lines.append("- 목표 미달 부문과 원인 검토 필요")

                if item.get("total_profit", 0) < 0:
                    lines.append("- 손실 발생: 비용 구조 검토 필요")

                if item.get("excluded_rows", 0) > 0:
                    lines.append("- 제외된 데이터 확인 필요")

                lines.append(
                    "- 부서별 매출과 이익률을 함께 검토하십시오."
                )

            else:

                lines.extend([
                    "",
                    f"### 전문 분석: {kind}",
                    json.dumps(
                        item,
                        ensure_ascii=False,
                        indent=2,
                        allow_nan=False
                    )
                ])

        stats = result.get("numeric_statistics", [])

        if stats:

            lines.extend([
                "",
                "### 수치형 데이터 통계",
                "| 항목 | 평균 | 최솟값 | 최댓값 |",
                "|---|---:|---:|---:|"
            ])

            for row in stats:

                lines.append(
                    f"| {row.get('index', '')} | "
                    f"{format_number(row.get('mean'))} | "
                    f"{format_number(row.get('min'))} | "
                    f"{format_number(row.get('max'))} |"
                )

    lines.extend([
        "",
        "## 분석 유의 사항",
        "- 상관관계는 인과관계를 의미하지 않습니다.",
        "- 분석 결과는 원본 자료의 정확성에 의존합니다.",
        "- 규칙 기반 평가이며 담당자의 검토가 필요합니다.",
        "",
        f"외부 AI API 호출: {api_calls}회"
    ])

    return "\n".join(lines)


def report_draft(request, reference=""):

    lines = [
        "# 업무 보고서 초안",
        "",
        "## 1. 보고 목적",
        request.strip(),
        "",
        "## 2. 주요 내용"
    ]

    if reference.strip():

        lines.extend(
            f"- {sentence}"
            for sentence in summarize_text(reference, 7)
        )

    else:

        lines.append(
            "- 구체적인 실적 및 근거 자료 입력 필요"
        )

    lines.extend([
        "",
        "## 3. 검토 사항",
        "- 목표 대비 실적 확인",
        "- 주요 문제점 및 원인 확인",
        "- 수치와 근거 자료 검증",
        "",
        "## 4. 향후 계획",
        "- 개선 과제 확정",
        "- 담당자 및 일정 지정",
        "- 후속 진행 상황 점검",
        "",
        "## 5. 결론",
        "- 담당자 검토 후 최종 확정 필요"
    ])

    return "\n".join(lines)


class LocalTaskEngineV12:

    def __init__(self):

        self.provider = "LOCAL"
        self.api_calls = 0

    def usage(self):

        return {
            "provider": "LOCAL",
            "model": None,
            "api_calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0
        }

    def close(self):

        pass

    def blocked_result(self):

        return {
            "status": "BLOCKED_EXTERNAL_ACTION",
            "provider": "LOCAL",
            "api_calls": 0,
            "external_execution_allowed": False,
            "external_mutation_allowed": False,
            "production_ready": False
        }

    def run(
        self,
        user_request,
        filename=None,
        file_bytes=None,
        selected_task=None,
        consent=False,
        initial_balance=None
    ):

        if not isinstance(user_request, str):
            raise ValueError("업무 요청은 문자열이어야 합니다.")

        request = user_request.strip()

        if not request or len(request) > 20000:
            raise ValueError("업무 요청 길이 오류")

        routed = route_task(request)

        if routed.get("status") == "BLOCKED_EXTERNAL_ACTION":
            return self.blocked_result()

        if selected_task == "AUTO":
            selected_task = None

        if selected_task is not None and selected_task not in TASKS:
            raise ValueError("지원하지 않는 업무 유형")

        if (filename is None) != (file_bytes is None):
            raise ValueError("파일 이름과 파일 데이터가 모두 필요합니다.")

        context = None
        advanced = None
        reference = ""

        if filename is not None:

            validate_file(filename, file_bytes)

            if filename.lower().endswith((".csv", ".xlsx")):

                advanced = analyze_dataset(
                    filename,
                    file_bytes,
                    initial_balance
                )

            else:

                context = process_file(
                    filename,
                    file_bytes
                )

                reference = context.get("text", "")

        task_type = (
            selected_task
            or routed.get("task_type")
        )

        if advanced is not None and selected_task is None:

            if task_type not in (
                "REPORT_DRAFT",
                "DATA_ANALYSIS"
            ):
                task_type = "DATA_ANALYSIS"

        if task_type not in TASKS:
            raise ValueError(
                "업무 유형을 직접 선택해 주세요."
            )

        source_text = reference or request

        if task_type == "DOCUMENT_SUMMARY":

            output = document_summary(source_text)

        elif task_type == "DOCUMENT_ANALYSIS":

            output = document_analysis(source_text)

        elif task_type == "TEXT_CLASSIFICATION":

            output = classify_text(source_text)

        elif task_type == "EMAIL_DRAFT":

            output = email_draft(request, reference)

        elif task_type == "TASK_PLANNING":

            output = task_plan(request, reference)

        elif task_type == "REPORT_DRAFT":

            output = (
                data_report(advanced)
                if advanced is not None
                else report_draft(request, reference)
            )

            if advanced is not None and any(
                item.get("analysis_type") == "SALES"
                for sheet in advanced["sheets"].values()
                for item in sheet.get("specialized_analysis", [])
            ):
                output += "\n\n" + management_review(advanced)[0]

        elif task_type == "DATA_ANALYSIS":

            if advanced is None:
                raise ValueError(
                    "데이터 분석에는 CSV 또는 XLSX 파일이 필요합니다."
                )

            output = data_report(advanced)
            if any(i.get("analysis_type") == "SALES" for sh in advanced["sheets"].values() for i in sh.get("specialized_analysis", [])):
                output += "\n\n" + management_review(advanced)[0]

        task = prepare_task(task_type, request)

        result = prepare_result(task, output)

        result.update({
            "provider": "LOCAL",
            "model": None,
            "routing_method": (
                "LOCAL_EXPLICIT"
                if selected_task
                else "LOCAL_RULE_BASED"
            ),
            "api_calls": 0,
            "usage": self.usage(),
            "file_processed": filename is not None,
            "source_metadata": (
                context.get("metadata", {})
                if context else {}
            ),
            "data_analysis": None,
            "advanced_analysis": advanced,
            "local_analysis": True,
            "production_ready": False,
            "local_engine_version": "1.2.3",
            "generation_method": "RULE_BASED"
        })

        return result

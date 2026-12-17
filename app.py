
import os

import pandas as pd
import streamlit as st

import json

from office_agent_v11 import OfficeAgentV11
from local_task_engine_v12 import LocalTaskEngineV12
from local_report_export_v12 import (
    generate_charts,
    build_downloads
)
import inspect
from multi_ai_engine import MODELS, AIProviderError
from office_export import (
    export_txt,
    export_markdown,
    export_docx
)




def render_v12_downloads(result):

    try:

        # STEP03 엔진의 실제 반환 구조 사용
        # 그래프를 중복 생성하지 않습니다.

        bundle = build_downloads(result)

        files = bundle["files"]
        charts = bundle["charts"]

        if not isinstance(files, dict):

            raise TypeError("Invalid files structure")

        if not isinstance(charts, list):

            raise TypeError("Invalid charts structure")

        labels = {
            "report.txt": "TXT 다운로드",
            "report.md": "Markdown 다운로드",
            "report.docx": "Word 다운로드",
            "report.pdf": "PDF 다운로드",
            "analysis.json": "JSON 다운로드"
        }

        mime_types = {
            "report.txt": "text/plain",
            "report.md": "text/markdown",
            "report.docx": (
                "application/vnd.openxmlformats-"
                "officedocument.wordprocessingml.document"
            ),
            "report.pdf": "application/pdf",
            "analysis.json": "application/json"
        }

        if set(files) != set(labels):

            raise ValueError("Invalid document file set")

        for name, raw in files.items():

            if not isinstance(raw, bytes) or not raw:

                raise TypeError("Invalid document bytes")

        for chart in charts:

            if not isinstance(chart, dict):

                raise TypeError("Invalid chart structure")

            if not isinstance(chart["png"], bytes):

                raise TypeError("Invalid PNG bytes")

            if not chart["png"].startswith(
                bytes.fromhex("89504e470d0a1a0a")
            ):

                raise ValueError("Invalid PNG header")

        st.subheader("문서 다운로드")

        for index, (name, raw) in enumerate(files.items()):

            st.download_button(
                label=labels[name],
                data=raw,
                file_name=name,
                mime=mime_types[name],
                key=f"v12_document_{index}"
            )

        if charts:

            st.subheader("자동 생성 그래프")

            for index, chart in enumerate(charts):

                st.image(
                    chart["png"],
                    caption=chart["title"]
                )

                original = chart.get("original_rows")
                displayed = chart.get("displayed_rows")

                if (
                    original is not None
                    and displayed is not None
                    and displayed < original
                ):

                    st.caption(
                        f"전체 {original}개 중 "
                        f"{displayed}개 표시"
                    )

                if chart.get("label_mode") == "INDEX":

                    st.caption(
                        "한글 글꼴 미설치로 "
                        "그래프에 숫자 인덱스를 표시합니다."
                    )

                st.download_button(
                    label="PNG 다운로드",
                    data=chart["png"],
                    file_name=chart["filename"],
                    mime="image/png",
                    key=f"v12_chart_{index}"
                )

    except Exception as error:

        st.error(
            "V1.2.2 문서 생성 오류: "
            + type(error).__name__
        )


st.set_page_config(
    page_title="AI Office Agent",
    page_icon="🤖",
    layout="wide"
)


TASK_LABELS = {

    "AUTO": "AI 자동 선택",

    "DOCUMENT_SUMMARY": "문서 요약",

    "DOCUMENT_ANALYSIS": "문서 분석",

    "REPORT_DRAFT": "업무 보고서 작성",

    "EMAIL_DRAFT": "이메일 초안 작성",

    "TEXT_CLASSIFICATION": "텍스트 분류",

    "DATA_ANALYSIS": "데이터 분석",

    "TASK_PLANNING": "업무 계획 작성"
}


defaults = {

    "result": None,

    "completed_tasks": 0,

    "total_api_calls": 0,

    "last_error": None,
    "total_tokens": 0
}

for name, value in defaults.items():

    if name not in st.session_state:

        st.session_state[name] = value


st.title("🤖 AI Office Agent V1.2.2")

st.caption(
    "V1.2.2 | GPT · Gemini · Python 업무 자동화"
)

st.write(
    "문서 분석부터 데이터 분석, 보고서 작성까지 "
    "자연어로 업무를 요청하세요."
)


# ==========================================
# 사이드바
# ==========================================

with st.sidebar:

    st.header("서비스 설정")

    provider = st.radio(
        "실행 모드",
        ["OPENAI", "GEMINI", "LOCAL"],
        format_func=lambda value: {
            "OPENAI": "OpenAI GPT",
            "GEMINI": "Google Gemini",
            "LOCAL": "Python LOCAL (API 비용 없음)"
        }[value],
        key="provider_v12"
    )

    model = None
    api_key = None
    allow_fallback = False
    max_retries = 0

    if provider == "LOCAL":

        st.success("외부 AI API 사용 안 함")
        st.caption("7가지 업무 지원 | 규칙 기반 처리")
        st.caption("API Key 및 외부 AI API 불필요")

    else:

        model = st.selectbox(
            "AI 모델",
            MODELS[provider],
            key="model_" + provider
        )

        api_key = st.text_input(
            provider + " API Key",
            type="password",
            key="key_" + provider
        ).strip()

        st.caption(
            "본인의 API Key를 입력하세요. "
            "소스 및 결과 파일에 저장하지 않습니다."
        )

        max_retries = st.selectbox(
            "서버 오류 최대 재시도",
            [0, 1, 2],
            index=2
        )

        allow_fallback = st.checkbox(
            "동일 제공업체 내 대체 모델 허용",
            key="fallback_" + provider
        )

        st.caption(
            "재시도 및 모델 전환은 "
            "추가 비용을 발생시킬 수 있습니다."
        )

    st.divider()

    st.subheader("지원 업무")

    for name in TASK_LABELS.values():

        st.write("• " + name)

    st.divider()

    st.caption(
        "사용자 검토용 초안 생성 전용"
    )

    st.caption(
        "이메일 발송 및 외부 시스템 변경 불가"
    )

    if st.button("결과 초기화"):

        st.session_state.result = None

        st.session_state.last_error = None

        st.session_state.completed_tasks = 0

        st.session_state.total_api_calls = 0
        st.session_state.total_tokens = 0

        st.rerun()


# ==========================================
# 사용 현황
# ==========================================

a, b, c, d, e = st.columns(5)

a.metric("지원 업무", 7)

b.metric("지원 파일 형식", 5)

c.metric(
    "완료 업무",
    st.session_state.completed_tasks
)

d.metric(
    "생성 API 요청",
    st.session_state.total_api_calls
)

e.metric(
    "확인된 사용 토큰",
    st.session_state.total_tokens
)


# ==========================================
# 업무 요청
# ==========================================

st.divider()

st.subheader("업무 요청")

selected_task = st.selectbox(
    "업무 유형",
    options=list(TASK_LABELS),
    format_func=lambda key: (
        "자동 선택 (규칙 기반)"
        if provider == "LOCAL" and key == "AUTO"
        else TASK_LABELS[key]
    ),
    key="task_" + provider
)

uploaded = st.file_uploader(

    "업무 자료 첨부 (선택 사항)",

    type=[
        "pdf",
        "docx",
        "txt",
        "csv",
        "xlsx"
    ],

    help="최대 10MB"
)

request = st.text_area(

    "AI에게 요청할 업무",

    placeholder=(
        "예: 첨부한 매출 자료를 분석하고 "
        "핵심 개선 사항이 포함된 보고서를 작성해줘."
    ),

    height=150,

    max_chars=20000
)

with st.expander("업무 요청 예시"):

    st.markdown(
        """
- 첨부 문서의 핵심 내용을 요약해줘.
- 부서별 매출 데이터를 분석해줘.
- 첨부 자료를 바탕으로 업무 보고서를 작성해줘.
- 거래처에 전달할 정중한 이메일 초안을 작성해줘.
- 다음 달 업무 계획을 세워줘.
        """
    )

if provider == "LOCAL":

    consent = False

    st.info(
        "Python LOCAL 모드: "
        "자료를 외부 AI API로 전송하지 않습니다. "
        "웹 서버에서 파일을 처리합니다. "
        "생성형 AI 대신 규칙과 Python 계산을 사용합니다."
    )

else:

    consent = st.checkbox(
        "업무 요청 및 첨부 자료에서 추출된 내용이 "
        + provider
        + " API로 전송되는 것에 동의합니다.",
        key="consent_" + provider
    )

st.caption(
    "개인정보, 회사 기밀 및 민감한 문서는 "
    "업로드하지 마세요."
)

initial_balance = None

if uploaded is not None and uploaded.name.lower().endswith(
    (".csv", ".xlsx")
):

    with st.expander("자동매매 분석 추가 설정"):

        use_initial = st.checkbox(
            "초기 잔액 직접 입력"
        )

        if use_initial:

            initial_balance = st.number_input(
                "초기 잔액",
                min_value=0.01,
                value=1000.0,
                step=100.0
            )

run_button = st.button(

    "AI 업무 실행",

    type="primary",

    width="stretch"
)


if run_button:

    st.session_state.result = None

    st.session_state.last_error = None

    if not request.strip():

        st.warning("업무 요청을 입력해주세요.")

    elif provider != "LOCAL" and not consent:

        st.warning("API 데이터 전송 동의가 필요합니다.")

    elif provider != "LOCAL" and not api_key:

        st.warning(provider + " API Key를 입력해주세요.")

    elif uploaded is not None and uploaded.size > 10 * 1024 * 1024:

        st.error("파일 크기는 10MB 이하여야 합니다.")

    else:

        agent = None

        try:

            with st.spinner("AI가 업무를 처리하고 있습니다..."):

                if provider == "LOCAL":

                    agent = LocalTaskEngineV12()

                else:

                    agent = OfficeAgentV11(
                        provider=provider,
                        api_key=api_key,
                        model=model,
                        max_retries=max_retries,
                        allow_fallback=allow_fallback
                    )

                result = agent.run(

                    user_request=request,

                    filename=(
                        uploaded.name
                        if uploaded is not None
                        else None
                    ),

                    file_bytes=(
                        uploaded.getvalue()
                        if uploaded is not None
                        else None
                    ),

                    selected_task=(
                        None
                        if selected_task == "AUTO"
                        else selected_task
                    ),
                    consent=consent,
                    initial_balance=initial_balance
                )

                st.session_state.result = result

                if result.get("status") == "DRAFT_READY":

                    st.session_state.completed_tasks += 1

        except AIProviderError as error:

            status = error.status_code

            advice = {
                400: "요청 형식 및 모델 설정을 확인하세요.",
                401: "API Key 인증을 확인하세요.",
                403: "API 권한을 확인하세요.",
                404: "모델 접근 권한을 확인하세요.",
                429: "결제 잔액 및 요청 한도를 확인하세요.",
                500: "AI 서버 오류가 발생했습니다.",
                502: "AI 서버 연결 오류가 발생했습니다.",
                503: "AI 서버가 일시적으로 혼잡합니다.",
                504: "AI 서버 응답 시간이 초과되었습니다."
            }

            st.session_state.last_error = (
                f"{provider} 업무 처리 실패 | "
                f"HTTP {status} | "
                + advice.get(
                    status,
                    "API 연결 또는 응답 형식을 확인하세요."
                )
            )

        except Exception as error:

            st.session_state.last_error = (
                "업무 처리 실패 | "
                f"오류 유형: {type(error).__name__} | "
                "파일 형식 및 업무 설정을 확인하세요."
            )

        finally:

            if agent is not None and provider != "LOCAL":

                st.session_state.total_api_calls += agent.api_calls

                st.session_state.total_tokens += (
                    agent.usage()["total_tokens"]
                )

                try:
                    agent.close()
                except Exception:
                    pass

        st.rerun()


# ==========================================
# 업무 결과
# ==========================================

if st.session_state.last_error:

    st.error(
        st.session_state.last_error
    )


result = st.session_state.result

if result:

    st.divider()

    st.subheader("업무 처리 결과")

    if result.get("status") == "BLOCKED_EXTERNAL_ACTION":

        st.warning(
            "외부 시스템 변경 요청은 실행할 수 없습니다."
        )

    elif result.get("status") != "DRAFT_READY":

        st.error("업무 결과를 생성하지 못했습니다.")

    else:

        st.success(
            "Python 업무 처리 완료"
            if result.get("provider") == "LOCAL"
            else "AI 업무 초안 생성 완료"
        )

        a, b, c = st.columns(3)

        a.metric(
            "업무 유형",
            TASK_LABELS.get(
                result.get("task_type"),
                "기타"
            )
        )

        b.metric(
            "API 요청",
            result.get("api_calls", 0)
        )

        c.metric(
            "검토 상태",
            "검토 필요"
        )

        st.caption(
            "제공업체: "
            + result.get("provider", "")
            + " | 사용 모델: "
            + str(result.get("model") or "Python LOCAL")
        )

        usage = result.get("usage", {})

        st.caption(
            "입력 토큰: "
            + str(usage.get("input_tokens", 0))
            + " | 출력 토큰: "
            + str(usage.get("output_tokens", 0))
            + " | 전체 토큰: "
            + str(usage.get("total_tokens", 0))
        )

        output = result["output"]

        result_tab, data_tab, advanced_tab, download_tab = st.tabs([

            "AI 업무 결과",

            "데이터 분석",

            "심화 분석 및 그래프",

            "결과 다운로드"
        ])

        with result_tab:

            st.markdown(output)

            st.info(
                "본 결과물은 자동 생성된 검토용 초안입니다. "
                "실제 업무에 사용하기 전에 내용을 검토하세요."
            )

        with data_tab:

            data = result.get("data_analysis")

            if not data:

                st.info("데이터 분석 자료가 없습니다.")

            else:

                for sheet, stats in data["sheets"].items():

                    st.subheader(sheet)

                    x, y, z = st.columns(3)

                    x.metric("행 수", stats["rows"])

                    y.metric("결측치", stats.get("missing_total", stats.get("missing_values", 0)))

                    z.metric("중복 행", stats["duplicate_rows"])

                    st.write("데이터 미리보기 — 최대 10행")

                    st.dataframe(
                        pd.DataFrame(stats.get("preview", [])),
                        width="stretch"
                    )

                    numeric = stats.get("numeric_statistics", [])

                    if numeric:

                        statistics = pd.DataFrame(numeric).T

                        st.write("수치형 데이터 통계")

                        st.dataframe(
                            statistics,
                            width="stretch"
                        )

                        column = st.selectbox(

                            "그래프 표시 항목",

                            list(numeric),

                            key="chart_" + sheet
                        )

                        preview = pd.DataFrame(
                            stats.get("preview", [])
                        )

                        if column in preview.columns:

                            values = pd.to_numeric(
                                preview[column],
                                errors="coerce"
                            )

                            st.caption(
                                "그래프는 미리보기 최대 10행 기준입니다."
                            )

                            st.bar_chart(values)

        with advanced_tab:

            advanced = result.get("advanced_analysis")

            if not advanced:

                st.info("심화 분석 자료가 없습니다.")

            else:

                for sheet, stats in advanced["sheets"].items():

                    st.subheader(sheet)

                    a, b, c = st.columns(3)

                    a.metric("전체 행", stats["rows"])
                    b.metric("결측치", stats["missing_values"])
                    c.metric("중복 행", stats["duplicate_rows"])

                    for analysis in stats.get("specialized_analysis", []):

                        kind = analysis["analysis_type"]

                        labels = {
                            "SALES": "기업 매출 분석",
                            "SAFETY": "산업안전 분석",
                            "TRADING": "자동매매 성과 분석"
                        }

                        st.subheader(labels.get(kind, kind))

                        if analysis.get("status") == "INVALID_PNL_DATA":

                            st.warning("유효하지 않은 손익 데이터가 있습니다.")
                            continue

                        if kind == "SALES":

                            metrics = [
                                ("전체 매출", "total_sales"),
                                ("전체 비용", "total_cost"),
                                ("전체 이익", "total_profit"),
                                ("이익률 (%)", "profit_margin_pct"),
                                ("목표 달성률 (%)", "target_achievement_pct")
                            ]

                        elif kind == "SAFETY":

                            metrics = [
                                ("교육 이수율 (%)", "training_completion_pct"),
                                ("사고 관측 비율 (%)", "accidents_per_100_observations"),
                                ("점검·사고 상관계수", "inspection_accident_correlation")
                            ]

                            st.json(analysis.get("totals", {}))

                            for note in analysis.get("notes", []):

                                st.caption(note)

                        else:

                            metrics = [
                                ("거래 횟수", "trades"),
                                ("승률 (%)", "win_rate_pct"),
                                ("순손익", "net_profit"),
                                ("수익률 (%)", "return_pct"),
                                ("Profit Factor", "profit_factor"),
                                ("MDD (%)", "mdd_pct"),
                                ("최대 연속 손실", "max_consecutive_losses"),
                                ("전체 수수료", "total_fees")
                            ]

                            st.caption(
                                "MDD는 청산 후 잔액 기준입니다. "
                                "초기 잔액 및 거래 순서에 따라 달라집니다."
                            )

                        cols = st.columns(3)

                        for i, (label, key) in enumerate(metrics):

                            value = analysis.get(key)

                            cols[i % 3].metric(
                                label,
                                "산출 불가"
                                if value is None
                                else f"{value:,.4f}".rstrip("0").rstrip(".")
                            )

                        for group in [
                            "by_month",
                            "by_department",
                            "by_site",
                            "by_direction"
                        ]:

                            rows = analysis.get(group)

                            if not rows:
                                continue

                            frame = pd.DataFrame(rows)

                            dimension = group.removeprefix("by_")

                            st.write(group)

                            st.dataframe(
                                frame,
                                width="stretch"
                            )

                            if dimension in frame.columns:

                                chart_columns = [
                                    name for name in [
                                        "sales", "cost", "profit",
                                        "accidents", "near_misses",
                                        "sum"
                                    ]
                                    if name in frame.columns
                                ]

                                if chart_columns:

                                    chart_data = frame.set_index(
                                        dimension
                                    )[chart_columns]

                                    st.bar_chart(chart_data)

                    if stats.get("numeric_statistics", []):

                        st.write("심화 수치 통계")

                        st.dataframe(
                            pd.DataFrame(
                                stats.get("numeric_statistics", [])
                            ),
                            width="stretch"
                        )

                    if stats.get("correlation", []):

                        st.write("변수 간 상관관계")

                        st.dataframe(
                            pd.DataFrame(
                                stats.get("correlation", [])
                            ),
                            width="stretch"
                        )

                        st.caption(
                            "상관관계는 인과관계를 의미하지 않습니다."
                        )

        with download_tab:

            render_v12_downloads(result)



st.divider()

st.caption(
    "AI Office Agent V1.2.2 | "
    "Developed by 인태준 | "
    "Simulation & Draft Only"
)

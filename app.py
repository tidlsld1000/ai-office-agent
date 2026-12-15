
import os

import pandas as pd
import streamlit as st

from office_agent import OfficeAgent
from office_export import (
    export_txt,
    export_markdown,
    export_docx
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


def read_api_key():

    key = (
        os.environ.get("GEMINI_API_KEY")
        or os.environ.get("GOOGLE_API_KEY")
    )

    if key:
        return key

    try:

        return (
            st.secrets.get("GEMINI_API_KEY")
            or st.secrets.get("GOOGLE_API_KEY")
        )

    except Exception:

        return None


defaults = {

    "result": None,

    "completed_tasks": 0,

    "total_api_calls": 0,

    "last_error": None
}

for name, value in defaults.items():

    if name not in st.session_state:

        st.session_state[name] = value


st.title("🤖 AI Office Agent")

st.caption(
    "V1.0 MVP | AI 기반 업무 자동화 서비스"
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

    model = st.selectbox(
        "Gemini 모델",
        [
            "gemini-flash-lite-latest",
            "gemini-2.5-flash-lite",
            "gemini-flash-latest"
        ]
    )

    configured_key = read_api_key()

    if configured_key:

        st.success("API Key 설정 완료")

        api_key = configured_key

    else:

        api_key = st.text_input(
            "Gemini API Key",
            type="password"
        )

        st.caption(
            "API Key는 소스 코드에 저장하지 않습니다."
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

        st.rerun()


# ==========================================
# 사용 현황
# ==========================================

a, b, c, d = st.columns(4)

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


# ==========================================
# 업무 요청
# ==========================================

st.divider()

st.subheader("업무 요청")

selected_task = st.selectbox(

    "업무 유형",

    options=list(TASK_LABELS),

    format_func=lambda key: TASK_LABELS[key]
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

consent = st.checkbox(

    "입력한 요청과 첨부 자료에서 추출된 내용이 "
    "Gemini API로 전송되는 것에 동의합니다."
)

st.caption(
    "개인정보, 회사 기밀 및 민감한 문서는 "
    "업로드하지 마세요."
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

    elif not consent:

        st.warning("API 데이터 전송 동의가 필요합니다.")

    elif not api_key:

        st.warning("Gemini API Key를 입력해주세요.")

    elif uploaded is not None and uploaded.size > 10 * 1024 * 1024:

        st.error("파일 크기는 10MB 이하여야 합니다.")

    else:

        agent = None

        try:

            with st.spinner("AI가 업무를 처리하고 있습니다..."):

                agent = OfficeAgent(
                    api_key=api_key,
                    model=model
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
                    )
                )

                st.session_state.result = result

                if result.get("status") == "DRAFT_READY":

                    st.session_state.completed_tasks += 1

        except Exception as error:

            st.session_state.last_error = (
                "업무 처리에 실패했습니다. "
                "API 설정, 사용량 및 파일 형식을 확인하세요. "
                f"오류 유형: {type(error).__name__}"
            )

        finally:

            if agent is not None:

                st.session_state.total_api_calls += agent.api_calls

                agent.client.close()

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

        st.success("AI 업무 초안 생성 완료")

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
            "사용 모델: " +
            result.get("model", "")
        )

        output = result["output"]

        result_tab, data_tab, download_tab = st.tabs([

            "AI 업무 결과",

            "데이터 분석",

            "결과 다운로드"
        ])

        with result_tab:

            st.markdown(output)

            st.info(
                "본 결과물은 AI 생성 초안입니다. "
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

                    y.metric("결측치", stats["missing_total"])

                    z.metric("중복 행", stats["duplicate_rows"])

                    st.write("데이터 미리보기 — 최대 10행")

                    st.dataframe(
                        pd.DataFrame(stats["preview"]),
                        width="stretch"
                    )

                    numeric = stats["numeric_statistics"]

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
                            stats["preview"]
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

        with download_tab:

            a, b, c = st.columns(3)

            a.download_button(

                "TXT 다운로드",

                data=export_txt(output),

                file_name="AI_Office_Result.txt",

                mime="text/plain"
            )

            b.download_button(

                "Markdown 다운로드",

                data=export_markdown(output),

                file_name="AI_Office_Result.md",

                mime="text/markdown"
            )

            c.download_button(

                "Word 다운로드",

                data=export_docx(output),

                file_name="AI_Office_Result.docx",

                mime=(
                    "application/vnd.openxmlformats-"
                    "officedocument.wordprocessingml.document"
                )
            )


st.divider()

st.caption(
    "AI Office Agent V1.0 MVP | "
    "Developed by 인태준 | "
    "Simulation & Draft Only"
)

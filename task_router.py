
import re


TASK_KEYWORDS = {

    "EMAIL_DRAFT": [
        "이메일", "메일", "email", "서신", "편지", "답장", "연락문", "업무 메시지"
    ],

    "REPORT_DRAFT": [
        "보고서", "회의록", "report"
    ],

    "TASK_PLANNING": [
        "계획", "일정", "로드맵",
        "우선순위", "plan"
    ],

    "TEXT_CLASSIFICATION": [
        "분류", "카테고리", "classify"
    ],

    "DATA_ANALYSIS": [
        "통계", "평균", "합계",
        "매출 분석", "데이터 분석",
        "엑셀 분석", "csv 분석"
    ],

    "DOCUMENT_SUMMARY": [
        "요약", "핵심 정리",
        "간단히 정리", "summarize"
    ],

    "DOCUMENT_ANALYSIS": [
        "분석", "검토", "문제점",
        "비교", "analyze"
    ]
}


BLOCKED_PATTERNS = [

    r"(이메일|메일).{0,15}(발송|전송|보내)",
    r"(파일|폴더).{0,15}(삭제|덮어쓰)",
    r"(시스템|서버).{0,15}(종료|변경)",
    r"(코드|명령어).{0,15}(실행)",
    r"(결제|송금|구매).{0,10}(실행|해줘)"
]


def route_task(user_request, context=None):

    if (
        type(user_request) is not str
        or not user_request.strip()
        or len(user_request) > 20000
    ):

        raise ValueError("잘못된 업무 요청")

    text = user_request.strip().lower()

    for pattern in BLOCKED_PATTERNS:

        if re.search(pattern, text):

            return {
                "status": "BLOCKED_EXTERNAL_ACTION",
                "task_type": None,
                "routing_method": "LOCAL_POLICY"
            }

    for task_type, keywords in TASK_KEYWORDS.items():

        if any(
            keyword in text
            for keyword in keywords
        ):

            if (
                task_type == "DOCUMENT_ANALYSIS"
                and isinstance(context, dict)
                and context.get("status")
                    == "DATASET_READY"
            ):

                task_type = "DATA_ANALYSIS"

            return {
                "status": "ROUTED",
                "task_type": task_type,
                "routing_method": "LOCAL_KEYWORD"
            }

    return {
        "status": "NEEDS_AI_ROUTING",
        "task_type": None,
        "routing_method": "AI_REQUIRED"
    }

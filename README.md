# AI Office Agent V1.0 MVP

AI 기반 업무 자동화 웹 서비스

## 주요 기능

- 자연어 업무 분류 및 자동 도구 선택
- PDF, DOCX, TXT 문서 처리
- CSV, XLSX 데이터 분석
- 문서 요약 및 보고서 작성
- 이메일 초안 및 업무 계획 작성
- TXT, Markdown, Word 다운로드

## 실행 방법

1. pip install -r requirements.txt
2. streamlit run app.py

Gemini API Key 설정이 필요합니다.

## 안전 정책

사용자 검토용 초안 생성 전용입니다.
실제 이메일 발송 및 시스템 변경은 불가합니다.
입력 자료는 동의 후 Gemini API로 전송됩니다.
Writer 및 Trust 엔진은 웹 앱과 미연결 상태입니다.
운영 수준의 보안 검증은 미완료 상태입니다.

## 개발자

인태준

## 프로젝트 기획서

[AI Office Agent 기획서](docs/AI_Office_Agent_Proposal.pdf)


---

## V1.1 Update

### Multi-provider AI Office Agent

- OpenAI GPT and Google Gemini support
- Python LOCAL data analysis without AI API calls
- Provider-specific model selection
- Bounded server-error retries
- Optional same-provider model fallback
- API request and token usage tracking
- Advanced sales, safety and trading analysis
- Aggregated tables and charts
- TXT, Markdown, DOCX and JSON exports
- User-provided API keys
- Explicit consent before external AI requests

### Security and limitations

- Draft generation and data analysis only
- No external execution or mutation
- No automatic cross-provider data transfer
- API keys are not included in release files
- Production security approval remains incomplete
- LOCAL mode processes files on the web server

### Run locally

    pip install -r requirements.txt
    streamlit run app.py

Developer: 인태준

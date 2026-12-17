# AI Office Agent V1.2.1

AI 기반 업무 자동화 및 Python 데이터 분석 프로젝트입니다.

개발자: 인태준

## 서비스

https://ai-office-agent-itj.streamlit.app/

## 실행 모드

- OpenAI GPT
- Google Gemini
- Python LOCAL

Python LOCAL 모드는 외부 생성형 AI API를 호출하지 않습니다.
규칙 기반 문서 처리와 Python 데이터 분석을 수행합니다.
웹 서버에서 처리되므로 사용자 PC에서만 실행되는 것은 아닙니다.

## 지원 업무

1. 문서 요약
2. 문서 분석
3. 업무 보고서 작성
4. 이메일 초안 작성
5. 텍스트 분류
6. 데이터 분석
7. 업무 계획 작성

## V1.2 주요 변경 사항

- LOCAL 업무 유형 7개 지원
- 규칙 기반 자동 업무 선택
- Excel 및 CSV 데이터 분석 개선
- 목표 매출 열 별칭 자동 인식
- 연월별 매출 및 이익 성장률 계산
- 한글 데이터 분석 보고서 생성
- 매출, 산업안전, 거래 데이터 그래프 생성
- TXT, Markdown, Word, PDF, JSON 다운로드
- PNG 그래프 다운로드
- 외부 AI 전송 동의 확인
- 기존 GPT 및 Gemini 실행 모드 유지

## 지원 파일

PDF, DOCX, TXT, CSV, XLSX

최대 업로드 크기: 10MB

이미지 기반 스캔 PDF의 OCR 처리는 지원하지 않습니다.

## 실행 방법

Python 3.10 이상 환경을 준비합니다.

    pip install -r requirements.txt
    streamlit run app.py

Linux 배포 환경에서는 packages.txt의 한글 글꼴 패키지가
필요할 수 있습니다.

GPT 및 Gemini 모드는 사용자 API Key와 외부 데이터 전송
동의가 필요합니다. API 사용 비용이 발생할 수 있습니다.

LOCAL 모드는 외부 AI API Key가 필요하지 않습니다.

## 검증 현황

STEP04-B-R3까지 누적 성공 검사: 456개

- 개발 환경 구축: 59개
- LOCAL 업무 엔진: 86개
- 문서 및 그래프 생성: 106개
- Streamlit 통합 준비: 51개
- Streamlit 통합 및 복구: 154개

위 수치는 단계별 성공 검사의 합계이며,
서로 다른 독립 테스트 456개를 의미하지는 않습니다.

V1.2 실제 클라우드 파일 업로드 및 다운로드,
GPT와 Gemini 실제 API 재검증은 배포 후 수행합니다.

## 안전 및 제한 사항

- 이메일 실제 발송 미지원
- 외부 파일 삭제 및 시스템 변경 미지원
- 자동 생성 결과는 담당자 검토 필요
- LOCAL 문서 작성은 규칙 및 템플릿 기반
- 생성형 AI와 동일한 추론 품질을 보장하지 않음
- 민감한 개인정보 및 기밀 문서 업로드 주의
- 실제 운영 승인 및 전체 보안 검증은 완료되지 않음

Simulation and Draft Only.

## 프로젝트 기획서

[AI Office Agent Proposal](docs/AI_Office_Agent_Proposal.pdf)


---

## V1.2.1 업데이트

- PDF 한글 TrueType 글꼴 내장
- PDF 제목과 그래프 페이지 분리 개선
- 목표 매출 및 목표 대비 차이 표시
- 목표 초과·미달 금액 표시
- 부서별 상세 실적 표 추가
- 월별 이익 성장률 추가
- LOCAL 업무 7종 및 문서 5종 유지
- 외부 AI API 호출 없이 LOCAL 분석 가능

### 검증 상태

- 기존 V1.2.0 자동 검사: 720개 성공
- PDF 글꼴 복구 검사: 58개 성공
- 보고서 통합 개선 검사: 109개 성공
- 개선 PDF 4페이지 시각 검토 완료
- 실제 V1.2.1 웹 재검증은 배포 이후 진행
- 실제 운영 및 전체 보안 승인은 별도 검증 필요

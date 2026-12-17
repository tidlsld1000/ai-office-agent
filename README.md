# 🤖 AI Office Agent V1.2.3

### Python · GPT · Gemini 기반 AI 업무 자동화 시스템

**개발자: 인태준**

자연어 업무 요청을 기반으로 문서 분석, 데이터 분석, 경영 실적 평가 및 보고서 작성을 자동화하는 AI 업무 지원 애플리케이션입니다.

## 🔗 프로젝트 링크

- Live Demo: https://ai-office-agent-itj.streamlit.app/
- GitHub: https://github.com/tidlsld1000/ai-office-agent
- Release: V1.2.3

## 1. 프로젝트 개발 배경

반복적인 문서 분석과 보고서 작성 업무를 자동화하고, 생성형 AI의 수치 오류 및 외부 API 장애 문제를 개선하기 위해 개발했습니다.

Python의 재현 가능한 데이터 분석과 생성형 AI의 근거 우선순위 선택을 결합하여 검토 가능한 업무 결과물을 제공합니다.

## 2. 핵심 개발 성과

| 항목 | 성과 |
|---|---|
| 누적 성공 검사 실행 | 2,115회 |
| 최종 자동 회귀 검사 | 309/309 PASS |
| GitHub 배포 검사 | 95/95 PASS |
| 원격 소스 무결성 | 19/19 파일 일치 |
| GPT 전체 토큰 감소 | V1.2.1 대비 44.37% |
| GPT 출력 토큰 감소 | V1.2.2 대비 83.75% |
| LOCAL 외부 AI 호출 | 0회 |
| 외부 AI 장애 대응 | Python 자동 대체 처리 |

누적 검사 실행 횟수는 고유 테스트 개수와 다르며, 토큰 감소율은 버전별 단일 실행 비교 결과입니다.

## 3. 주요 기능

### 지원 업무 7종

- 문서 요약
- 문서 분석
- 이메일 초안 작성
- 보고서 작성
- 업무 계획 수립
- 텍스트 분류
- 데이터 분석

### 지원 입력 파일

PDF, DOCX, TXT, CSV, XLSX

### 지원 출력 파일

PDF, DOCX, TXT, Markdown, JSON 및 PNG 분석 그래프

### 심화 데이터 분석

- 매출 및 경영 실적 분석
- 월별 성장률 및 부서별 수익성 분석
- 목표 매출 달성률 분석
- 산업안전 데이터 분석
- 자동매매 거래 성과 분석
- 주요 문제점 및 개선 방안 생성

## 4. 기술 스택

| 분야 | 기술 |
|---|---|
| Language | Python |
| Frontend | Streamlit |
| Generative AI | OpenAI API, Google Gemini API |
| Data Analysis | pandas, NumPy, openpyxl |
| Visualization | Matplotlib |
| Document Processing | pypdf, python-docx |
| Report Generation | ReportLab |
| Version Control | Git, GitHub |
| Deployment | Streamlit Community Cloud |
| Integrity Verification | SHA-256 |

## 5. 시스템 아키텍처

사용자 업무 요청 및 파일 입력

↓

입력 검증 및 업무 유형 분류

↓

Python 데이터 분석 및 공통 지표 계산

↓

LOCAL / GPT / Gemini 처리

↓

AI 근거 선택 및 응답 검증

↓

Python 기반 경영 해석 및 보고서 생성

↓

문서 및 그래프 다운로드

매출 분석에서는 Python이 수치를 계산하고, 외부 AI는 허용된 근거의 우선순위를 선택합니다.

외부 AI 처리에 실패하면 Python 기반 평가로 대체하여 보고서 생성이 중단되지 않도록 설계했습니다.

## 6. 핵심 소스 코드

| 파일 | 역할 |
|---|---|
| app.py | Streamlit 사용자 인터페이스 |
| office_agent_v11.py | AI 업무 처리 및 통합 |
| multi_ai_engine.py | GPT·Gemini API 연동 |
| local_task_engine_v12.py | LOCAL 업무 처리 및 경영 해석 |
| advanced_analysis.py | 심화 데이터 분석 |
| local_report_export_v12.py | 보고서 및 그래프 생성 |
| office_tools.py | 파일 처리 및 데이터 추출 |
| office_prompts.py | 업무별 프롬프트 구성 |
| task_router.py | 업무 분류 및 제한 정책 |
| mvp_gateway.py | 검토용 업무 초안 관리 |

## 7. 실제 데이터 분석 사례

240행 × 6열의 매출 테스트 데이터를 사용하여 LOCAL, GPT, Gemini의 분석 결과를 비교했습니다.

| 분석 항목 | 결과 |
|---|---:|
| 전체 매출 | 225,365만원 |
| 전체 비용 | 152,197만원 |
| 전체 이익 | 73,168만원 |
| 전체 이익률 | 32.47% |
| 목표 달성률 | 103.47% |
| 최고 이익률 부서 | 영업2팀 |
| 최고 부서 이익률 | 34.39% |

세 엔진의 최종 보고서에서 주요 분석 수치가 동일하게 유지되었습니다.

## 8. GPT 토큰 사용량 최적화

| 버전 | 입력 토큰 | 출력 토큰 | 전체 토큰 |
|---|---:|---:|---:|
| V1.2.1 | 1,817 | 2,995 | 4,812 |
| V1.2.2 | 2,462 | 1,446 | 3,908 |
| V1.2.3 | 2,442 | 235 | 2,677 |

보고서 전체를 AI가 생성하는 방식에서 Python 기반 수치 계산과 AI 근거 선택 방식으로 개선했습니다.

- 전체 토큰: V1.2.1 대비 44.37% 감소
- 전체 토큰: V1.2.2 대비 31.50% 감소
- 출력 토큰: V1.2.2 대비 83.75% 감소

실제 API 비용 절감률이나 평균 성능을 의미하지는 않습니다.

## 9. 장애 대응 및 검증

| 엔진 | 실제 웹 검증 결과 |
|---|---|
| Python LOCAL | 정상 처리 |
| GPT | 정상 AI 근거 선택 및 보고서 생성 |
| Gemini | AI 근거 선택 실패 후 Python 대체 처리 성공 |

Gemini의 실제 API 처리 실패 상황에서도 분석 수치와 경영 해석을 유지하고 보고서를 생성했습니다.

정확한 Gemini 장애 원인과 정상 응답 복구는 향후 개선 과제로 남겨두었습니다.

## 10. 실행 방법

Python 가상환경을 생성한 후 requirements.txt에 명시된 라이브러리를 설치합니다.

- pip install -r requirements.txt
- streamlit run app.py

LOCAL 모드는 외부 AI API 키 없이 사용할 수 있습니다.

GPT와 Gemini 사용 시 해당 제공업체의 API 키 및 외부 데이터 전송 동의가 필요합니다.

API 키는 공개 저장소에 업로드하지 않습니다.

## 11. 버전별 개발 이력

| 버전 | 주요 개선 사항 |
|---|---|
| V1.0 | AI 업무 자동화 기본 구조 |
| V1.1 | GPT·Gemini 통합 |
| V1.2.0 | Python LOCAL 및 문서 출력 |
| V1.2.1 | 심화 데이터 분석 |
| V1.2.2 | 공통 수치 분석 및 보고서 개선 |
| V1.2.3 | 근거 선택 검증, 경영 해석, 장애 대체 처리 |

## 12. 향후 개선 과제

- Gemini 정상 응답 복구 및 오류 진단
- 요청 엔진과 실제 처리 엔진의 상태 표시 개선
- 실제 웹 다운로드 형식 추가 검증
- PDF 페이지 레이아웃 개선
- 기업 환경 적용을 위한 추가 보안 및 운영 검증

## 13. 개발자

**인태준**

AI 응용 소프트웨어 개발 및 데이터 분석 프로젝트

Python 데이터 처리, 생성형 AI API 연동, 시스템 설계, 회귀 검사, 장애 대응 및 웹 서비스 배포 경험을 바탕으로 개발했습니다.

---

본 프로젝트는 취업용 포트폴리오 및 업무 지원 초안 생성 애플리케이션입니다. 실제 기업 운영 승인을 받은 시스템은 아니며, 생성된 결과물은 담당자의 검토가 필요합니다.

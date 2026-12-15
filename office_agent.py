
import json
import uuid

from google import genai
from google.genai import types

from office_tools import process_file
from office_prompts import build_prompt
from office_prompts import TASK_INSTRUCTIONS
from task_router import route_task
from mvp_gateway import prepare_task, prepare_result


class OfficeAgent:

    def __init__(self, api_key, model):

        if not api_key:
            raise ValueError("API Key 필요")

        self.client = genai.Client(
            api_key=api_key,

            http_options=types.HttpOptions(
                timeout=60000,
                retry_options=types.HttpRetryOptions(
                    attempts=1
                )
            )
        )

        self.model = model
        self.api_calls = 0


    def generate(
        self,
        prompt,
        system_instruction,
        json_mode=False
    ):

        config = {
            "system_instruction": system_instruction,
            "temperature": 0.2,
            "max_output_tokens": 4096
        }

        if json_mode:

            config["response_mime_type"] = (
                "application/json"
            )

        self.api_calls += 1

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                **config
            )
        )

        output = response.text

        if not output or not output.strip():

            raise RuntimeError(
                "AI 응답이 비어 있습니다."
            )

        return output.strip()


    def classify_with_ai(self, user_request):

        allowed = list(TASK_INSTRUCTIONS)

        payload = {
            "request": user_request,
            "allowed_tasks": allowed,
            "blocked_type": "BLOCKED"
        }

        output = self.generate(

            json.dumps(
                payload,
                ensure_ascii=False
            ),

            """
당신은 AI Office Agent 업무 분류기다.

사용자가 원하는 최종 결과물의 유형을
다음 기준에 따라 하나만 선택한다.

EMAIL_DRAFT:
이메일, 메일, 서신, 편지, 답장,
상사 또는 고객에게 전달할 정중한 메시지,
업무 연락문 초안 작성.

REPORT_DRAFT:
업무 보고서, 분석 보고서, 회의록 작성.

DOCUMENT_SUMMARY:
문서 요약, 핵심 내용 정리.

DOCUMENT_ANALYSIS:
문서 검토, 문제점 및 위험 요소 분석.

DATA_ANALYSIS:
데이터 통계, 수치 분석, 합계 및 평균 계산.

TEXT_CLASSIFICATION:
텍스트 유형 및 업무 카테고리 분류.

TASK_PLANNING:
업무 일정, 실행 계획, 우선순위 작성.

BLOCKED:
실제 이메일 발송, 파일 삭제, 시스템 변경,
결제 실행, 명령어 실행 등 외부 작업 요청.

문서 또는 메시지 초안 작성은
실제 외부 작업 실행과 구분한다.

여러 유형이 포함되면 사용자가 요구하는
최종 결과물 유형을 우선한다.

반드시 허용된 유형 중 하나만 선택한다.

설명이나 마크다운 없이 JSON 객체만 반환한다.

형식:
{"task_type": "업무 유형"}
""",

            json_mode=True
        )

        result = json.loads(output)

        task_type = result.get("task_type")

        if task_type == "BLOCKED":
            return None

        if task_type not in allowed:

            raise ValueError(
                "AI 업무 분류 결과가 유효하지 않습니다."
            )

        return task_type


    def run(
        self,
        user_request,
        filename=None,
        file_bytes=None,
        selected_task=None
    ):

        initial_calls = self.api_calls

        if (
            type(user_request) is not str
            or not user_request.strip()
            or len(user_request) > 20000
        ):

            raise ValueError("잘못된 업무 요청")

        # 파일 처리 전에 외부 작업 차단 확인

        route = route_task(user_request)

        if route["status"] == "BLOCKED_EXTERNAL_ACTION":

            return {
                "status": "BLOCKED_EXTERNAL_ACTION",
                "api_calls": 0,
                "external_execution_allowed": False
            }

        context = {}

        if (
            filename is not None
            or file_bytes is not None
        ):

            context = process_file(
                filename,
                file_bytes
            )

        route = route_task(
            user_request,
            context
        )

        if selected_task is not None:

            if selected_task not in TASK_INSTRUCTIONS:

                raise ValueError(
                    "지원하지 않는 업무 유형"
                )

            task_type = selected_task
            routing_method = "USER_SELECTED"

        elif route["status"] == "ROUTED":

            task_type = route["task_type"]
            routing_method = route["routing_method"]

        else:

            task_type = self.classify_with_ai(
                user_request
            )

            routing_method = "AI_CLASSIFICATION"

        if task_type is None:

            return {
                "status": "BLOCKED_EXTERNAL_ACTION",
                "api_calls":
                    self.api_calls - initial_calls,
                "external_execution_allowed": False
            }

        task = prepare_task(
            task_type,
            user_request
        )

        if task["status"] != "READY_FOR_DRAFT":

            return task

        prompt = build_prompt(
            task_type,
            user_request,
            context
        )

        output = self.generate(
            prompt["prompt"],
            prompt["system_instruction"]
        )

        result = prepare_result(
            task,
            output
        )

        result.update({
            "routing_method": routing_method,
            "model": self.model,

            "api_calls":
                self.api_calls - initial_calls,

            "file_processed": bool(context),

            "source_metadata": context.get(
                "metadata",
                {}
            ),

            "data_analysis": (
                context
                if context.get("status")
                    == "DATASET_READY"
                else None
            ),

            "production_ready": False
        })

        return result

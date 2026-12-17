
import io
import json
from pathlib import Path

import pandas as pd

from office_tools import process_file, validate_file
from office_prompts import build_prompt, TASK_INSTRUCTIONS
from task_router import route_task
from mvp_gateway import prepare_task, prepare_result

from multi_ai_engine import MultiAIEngine
from advanced_analysis import advanced_analyze


MAX_ANALYSIS_CONTEXT = 120000


def read_advanced_data(
    filename,
    raw,
    initial_balance=None
):

    from local_task_engine_v12 import analyze_dataset
    return analyze_dataset(filename, raw, initial_balance)


class OfficeAgentV11:

    def __init__(
        self,
        provider="OPENAI",
        api_key=None,
        model=None,
        max_retries=2,
        allow_fallback=False,
        engine=None
    ):

        self.provider = provider.upper()
        self.engine = None

        if self.provider == "LOCAL":

            if engine is not None:
                raise ValueError("LOCAL 모드는 AI 엔진 불필요")

        else:

            self.engine = engine or MultiAIEngine(
                provider=self.provider,
                api_key=api_key,
                model=model,
                max_retries=max_retries,
                allow_fallback=allow_fallback
            )

            if self.engine.provider != self.provider:
                raise ValueError("AI 제공업체 불일치")

    @property
    def api_calls(self):

        return (
            self.engine.api_calls
            if self.engine else 0
        )

    def usage(self):

        if self.engine:

            return self.engine.usage()

        return {
            "provider": "LOCAL",
            "model": None,
            "api_calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0
        }

    def blocked_result(self):

        return {
            "status": "BLOCKED_EXTERNAL_ACTION",
            "provider": self.provider,
            "api_calls": 0,
            "external_execution_allowed": False,
            "external_mutation_allowed": False,
            "production_ready": False
        }

    def classify(self, request):

        payload = {
            "request": request,
            "allowed_tasks": list(TASK_INSTRUCTIONS),
            "blocked_type": "BLOCKED"
        }

        output = self.engine.generate(
            prompt=json.dumps(
                payload,
                ensure_ascii=False
            ),
            system_instruction=(
                "사용자 업무 요청을 분류한다. "
                "허용된 업무 유형 중 하나를 선택한다. "
                "이메일 발송, 파일 삭제, 시스템 변경, "
                "명령어 실행은 BLOCKED로 분류한다. "
                "이메일 초안과 실제 발송은 구분한다. "
                "JSON 객체로 task_type만 반환한다."
            ),
            json_mode=True
        )

        task_type = json.loads(output).get(
            "task_type"
        )

        if task_type == "BLOCKED":
            return None

        if task_type not in TASK_INSTRUCTIONS:
            raise ValueError("AI 업무 분류 오류")

        return task_type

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
            raise TypeError("업무 요청은 문자열 필요")

        if not user_request.strip():
            raise ValueError("업무 요청 필요")

        if len(user_request) > 20000:
            raise ValueError("업무 요청 길이 초과")

        before = self.api_calls

        routing = route_task(user_request)

        if routing["status"] == "BLOCKED_EXTERNAL_ACTION":
            return self.blocked_result()

        if selected_task == "AUTO":
            selected_task = None

        if (
            selected_task is not None
            and selected_task not in TASK_INSTRUCTIONS
        ):
            raise ValueError("지원하지 않는 업무")

        if self.provider != "LOCAL" and not consent:

            return {
                "status": "CONSENT_REQUIRED",
                "api_calls": 0,
                "external_execution_allowed": False,
                "external_mutation_allowed": False
            }

        context = None
        advanced = None

        if filename is not None or file_bytes is not None:

            context = process_file(
                filename,
                file_bytes
            )

            if Path(filename).suffix.lower() in (
                ".csv", ".xlsx"
            ):

                advanced = read_advanced_data(
                    filename,
                    file_bytes,
                    initial_balance
                )

        routing = route_task(
            user_request,
            context
        )

        if routing["status"] == "BLOCKED_EXTERNAL_ACTION":
            return self.blocked_result()

        task_type = (
            selected_task
            or routing.get("task_type")
        )

        routing_method = (
            "USER_SELECTED"
            if selected_task
            else routing.get("routing_method")
        )

        if self.provider == "LOCAL":

            if advanced is None:
                raise ValueError(
                    "LOCAL 분석에는 CSV 또는 XLSX 필요"
                )

            if selected_task not in (
                None, "DATA_ANALYSIS"
            ):
                raise ValueError(
                    "LOCAL 모드는 데이터 분석 전용"
                )

            task_type = "DATA_ANALYSIS"
            routing_method = "LOCAL_ANALYSIS"

        elif task_type is None:

            task_type = self.classify(user_request)
            routing_method = "AI_ROUTING"

            if task_type is None:

                result = self.blocked_result()

                result["api_calls"] = (
                    self.api_calls - before
                )

                return result

        task = prepare_task(
            task_type,
            user_request
        )

        if task["status"] != "READY_FOR_DRAFT":
            raise ValueError("업무 준비 실패")

        if self.provider == "LOCAL":

            output = (
                "# Python 데이터 분석 결과\n\n"
                "외부 AI API를 호출하지 않았습니다.\n\n"
                + json.dumps(
                    advanced,
                    ensure_ascii=False,
                    indent=2,
                    allow_nan=False
                )
            )

        else:

            reference = context

            if advanced is not None:

                reference = {
                    "status": "DATASET_READY",
                    "python_verified_analysis": advanced
                }

                encoded = json.dumps(
                    reference,
                    ensure_ascii=False,
                    allow_nan=False
                )

                if len(encoded) > MAX_ANALYSIS_CONTEXT:

                    raise ValueError(
                        "AI 분석 전달 범위 초과. "
                        "LOCAL 분석을 이용하거나 "
                        "파일을 나누어 분석하세요."
                    )

            prompt = build_prompt(
                task_type,
                user_request,
                reference
            )

            instructions = (
                prompt["system_instruction"]
                + "\nPython 계산 결과가 제공되면 "
                "해당 수치를 우선 사용한다. "
                "제공되지 않은 수치를 추정하지 않는다. "
                "상관관계와 인과관계를 구분한다. "
                "계산 기준과 데이터 한계를 명시한다."
            )

            sales_report = advanced is not None and task_type in ("REPORT_DRAFT", "DATA_ANALYSIS") and any(
                item.get("analysis_type") == "SALES"
                for sheet in advanced["sheets"].values()
                for item in sheet.get("specialized_analysis", [])
            )
            if sales_report:
                from local_task_engine_v12 import data_report, management_review
                _, ids, _ = management_review(advanced)
                instructions += "\nJSON 객체만 반환한다. priority_ids 배열에 제공된 모든 근거 ID를 중복 없이 중요도 순으로 배열한다. 다른 필드나 설명을 추가하지 않는다."
                provider_failure = False

                try:
                    output = self.engine.generate(
                        prompt=prompt["prompt"] + "\n허용 근거 ID: " + json.dumps(ids),
                        system_instruction=instructions,
                        json_mode=True
                    )
                except (RuntimeError, ValueError, OSError):
                    provider_failure = True
                    output = None

                review, _, _ = management_review(advanced, output)

                if provider_failure:
                    review += (
                        "\n\n외부 AI 근거 선택에 실패하여 "
                        "Python 기반 평가로 대체했습니다."
                    )

                output = data_report(
                    advanced,
                    api_calls=self.api_calls - before
                ) + "\n\n" + review
            else:
                output = self.engine.generate(
                    prompt=prompt["prompt"],
                    system_instruction=instructions
                )

        result = prepare_result(
            task,
            output
        )

        result.update({
            "provider": self.provider,
            "model": self.usage()["model"],
            "routing_method": routing_method,
            "api_calls": self.api_calls - before,
            "usage": self.usage(),
            "file_processed": context is not None,
            "source_metadata": (
                context.get("metadata", {})
                if context else {}
            ),
            "data_analysis": (
                context
                if context
                and context.get("status") == "DATASET_READY"
                else None
            ),
            "advanced_analysis": advanced,
            "local_analysis": self.provider == "LOCAL",
            "production_ready": False
        })

        return result

    def close(self):

        if self.engine:
            self.engine.close()

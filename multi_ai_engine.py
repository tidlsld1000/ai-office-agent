
import json
import time

from openai import OpenAI
from google import genai
from google.genai import types


MODELS = {
    "OPENAI": [
        "gpt-6-luna",
        "gpt-6.2-sol",
        "gpt-5.4-mini"
    ],
    "GEMINI": [
        "gemini-flash-lite-latest",
        "gemini-2.5-flash-lite",
        "gemini-flash-latest"
    ]
}


class AIProviderError(RuntimeError):

    def __init__(self, provider, status, code):

        self.provider = provider
        self.status_code = status
        self.error_code = code

        super().__init__(
            f"{provider} API 오류: "
            f"HTTP {status}, {code}"
        )


def classify_error(error):

    status = getattr(error, "status_code", None)

    if status is None:
        status = getattr(error, "code", None)

    try:
        status = int(status)
    except (TypeError, ValueError):
        status = None

    code = getattr(error, "code", None)

    if not isinstance(code, str):
        code = type(error).__name__

    return status, code


class MultiAIEngine:

    def __init__(
        self,
        provider,
        api_key,
        model=None,
        max_retries=2,
        allow_fallback=False,
        client=None,
        sleeper=time.sleep
    ):

        provider = provider.upper()

        if provider not in MODELS:
            raise ValueError("지원하지 않는 AI 제공업체")

        if not api_key:
            raise ValueError("API Key 필요")

        self.provider = provider
        self.model = model or MODELS[provider][0]

        if self.model not in MODELS[provider]:
            raise ValueError("지원하지 않는 모델")

        if not isinstance(max_retries, int):
            raise ValueError("재시도 횟수 오류")

        if not 0 <= max_retries <= 2:
            raise ValueError("최대 재시도 2회")

        self.max_retries = max_retries
        self.allow_fallback = bool(allow_fallback)
        self.sleeper = sleeper

        self.api_calls = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.total_tokens = 0
        self.last_model = None
        self.attempts = []

        if client is not None:

            self.client = client

        elif provider == "OPENAI":

            self.client = OpenAI(
                api_key=api_key,
                timeout=60.0,
                max_retries=0
            )

        else:

            self.client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(
                    timeout=60000,
                    retry_options=types.HttpRetryOptions(
                        attempts=1
                    )
                )
            )

    def _record_usage(self, usage):

        if not usage:
            return

        if self.provider == "OPENAI":

            self.input_tokens += (
                getattr(usage, "input_tokens", 0) or 0
            )

            self.output_tokens += (
                getattr(usage, "output_tokens", 0) or 0
            )

            self.total_tokens += (
                getattr(usage, "total_tokens", 0) or 0
            )

        else:

            self.input_tokens += (
                getattr(
                    usage, "prompt_token_count", 0
                ) or 0
            )

            self.output_tokens += (
                getattr(
                    usage, "candidates_token_count", 0
                ) or 0
            )

            self.total_tokens += (
                getattr(
                    usage, "total_token_count", 0
                ) or 0
            )

    def _generate_once(
        self,
        model,
        prompt,
        system_instruction,
        json_mode
    ):

        self.api_calls += 1

        if self.provider == "OPENAI":

            params = {
                "model": model,
                "instructions": system_instruction,
                "input": prompt,
                "max_output_tokens": 4096,
                "store": False
            }

            if json_mode:

                params["text"] = {
                    "format": {
                        "type": "json_object"
                    }
                }

                params["input"] += (
                    "\nReturn a valid JSON object."
                )

            response = self.client.responses.create(
                **params
            )

            self._record_usage(response.usage)

            result = response.output_text

        else:

            config = {
                "system_instruction": system_instruction,
                "temperature": 0.2,
                "max_output_tokens": 4096
            }

            if json_mode:

                config["response_mime_type"] = (
                    "application/json"
                )

            response = (
                self.client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        **config
                    )
                )
            )

            self._record_usage(
                getattr(response, "usage_metadata", None)
            )

            result = response.text

        if not isinstance(result, str):
            raise ValueError("AI 응답 형식 오류")

        if not result.strip():
            raise ValueError("AI 응답이 비어 있음")

        if json_mode:

            parsed = json.loads(result)

            if not isinstance(parsed, dict):
                raise ValueError("JSON 객체 필요")

        return result

    def generate(
        self,
        prompt,
        system_instruction,
        json_mode=False
    ):

        models = [self.model]

        if self.allow_fallback:

            models.extend(
                model for model in MODELS[self.provider]
                if model != self.model
            )

        model_index = 0

        # 전체 요청 기준 최대 3회 호출
        for attempt in range(self.max_retries + 1):

            model = models[model_index]

            try:

                result = self._generate_once(
                    model,
                    prompt,
                    system_instruction,
                    json_mode
                )

                self.last_model = model

                self.attempts.append({
                    "model": model,
                    "status": "SUCCESS"
                })

                return result

            except Exception as error:

                status, code = classify_error(error)

                self.attempts.append({
                    "model": model,
                    "status": status,
                    "error": code
                })

                transient = (
                    status in (500, 502, 503, 504)
                )

                # 결제·인증·권한 오류는 재시도 금지
                if not transient:

                    raise AIProviderError(
                        self.provider,
                        status,
                        code
                    ) from None

                if attempt >= self.max_retries:

                    raise AIProviderError(
                        self.provider,
                        status,
                        code
                    ) from None

                # 첫 재시도는 동일 모델
                # 이후에는 허용된 경우만 모델 전환
                if (
                    attempt >= 1
                    and model_index + 1 < len(models)
                ):
                    model_index += 1

                self.sleeper(2 ** attempt)

        raise RuntimeError("AI 실행 실패")

    def usage(self):

        return {
            "provider": self.provider,
            "model": self.last_model,
            "api_calls": self.api_calls,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens
        }

    def close(self):

        self.client.close()

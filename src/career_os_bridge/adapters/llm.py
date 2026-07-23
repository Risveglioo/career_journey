from typing import Protocol, TypeVar

from pydantic import BaseModel, ValidationError


class RawLLMProvider(Protocol):
    def generate(self, task: str, input_data: dict) -> object: ...


ModelT = TypeVar("ModelT", bound=BaseModel)


class StructuredLLMClient:
    def __init__(self, provider: RawLLMProvider, max_repairs: int = 2) -> None:
        self.provider = provider
        self.max_repairs = max_repairs

    def generate_structured(
        self, task: str, input_data: dict, output_schema: type[ModelT]
    ) -> ModelT:
        schema = output_schema.model_json_schema()
        schema_task = (
            f"{task}\n\n"
            "严格返回符合 output_schema 的单个 JSON 对象。"
            "不得省略 required 字段，不得返回 Markdown、解释或额外包裹层。"
            "枚举值、数字范围、数组长度和嵌套结构必须完全符合 schema。"
        )
        payload = {**input_data, "output_schema": schema}
        last_error: ValidationError | None = None
        attempts = self.max_repairs + 1
        for attempt in range(attempts):
            raw = self.provider.generate(schema_task, payload)
            try:
                return output_schema.model_validate(raw)
            except ValidationError as error:
                last_error = error
                payload = {
                    **input_data,
                    "output_schema": schema,
                    "invalid_output": raw,
                    "validation_errors": error.errors(include_url=False),
                    "repair_attempt": attempt + 1,
                    "repair_instruction": (
                        "根据 validation_errors 修复 invalid_output。"
                        "必须重新返回完整 JSON 对象，不能只返回修改片段。"
                    ),
                }
        attempt_label = "three" if attempts == 3 else str(attempts)
        details = "; ".join(
            f"{'.'.join(map(str, item['loc']))}: {item['msg']}"
            for item in (last_error.errors(include_url=False) if last_error else [])[:5]
        )
        message = f"structured output invalid after {attempt_label} attempts"
        if details:
            message = f"{message}: {details}"
        raise ValueError(message) from last_error

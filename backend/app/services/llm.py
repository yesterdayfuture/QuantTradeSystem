from __future__ import annotations

from openai import OpenAI

from app.core.config import get_settings
from app.models.entities import LLMModel


def estimate_tokens(text: str) -> int:
    return max(1, len(text or "") // 4)


def model_api_key(model: LLMModel) -> str:
    settings = get_settings()
    return (model.api_key_alias or "").strip() or settings.openai_api_key


def run_openai_chat_with_usage(model: LLMModel, prompt: str, system_prompt: str, temperature: float = 0.2) -> tuple[str, int, int]:
    api_key = model_api_key(model)
    if not api_key:
        raise ValueError("未配置模型密钥或 QTS_OPENAI_API_KEY")
    client = OpenAI(api_key=api_key, base_url=model.endpoint or None)
    response = client.chat.completions.create(
        model=model.name,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
    )
    content = response.choices[0].message.content or ""
    input_tokens = getattr(response.usage, "prompt_tokens", None) if response.usage else None
    output_tokens = getattr(response.usage, "completion_tokens", None) if response.usage else None
    return content, input_tokens or estimate_tokens(system_prompt + prompt), output_tokens or estimate_tokens(content)


def run_openai_chat(model: LLMModel, prompt: str, system_prompt: str, temperature: float = 0.2) -> str:
    api_key = model_api_key(model)
    if not api_key:
        raise ValueError("未配置模型密钥或 QTS_OPENAI_API_KEY")
    client = OpenAI(api_key=api_key, base_url=model.endpoint or None)
    response = client.chat.completions.create(
        model=model.name,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content or ""

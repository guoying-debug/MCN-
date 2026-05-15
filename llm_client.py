from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv


def load_project_env() -> None:
    """Load .env from the project root first, then from the parent workspace."""
    current_dir = Path(__file__).resolve().parent
    candidate_paths = [
        current_dir / ".env",
        current_dir.parent / ".env",
    ]
    for env_path in candidate_paths:
        if env_path.exists():
            load_dotenv(env_path, override=False)


def _extract_message_content(payload: dict[str, Any]) -> str:
    choices = payload.get("choices") or []
    if not choices:
        raise RuntimeError(f"模型返回中缺少 choices: {payload}")
    message = choices[0].get("message") or {}
    content = message.get("content")
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(item.get("text", ""))
        return "".join(parts).strip()
    if not isinstance(content, str):
        raise RuntimeError(f"模型返回中缺少文本内容: {payload}")
    return content.strip()


def extract_json_from_text(text: str) -> Any:
    """Best-effort JSON extraction for models that wrap output in code fences."""
    fenced_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if fenced_match:
        text = fenced_match.group(1).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    decoder = json.JSONDecoder()
    for start_char in ("{", "["):
        start_index = text.find(start_char)
        if start_index == -1:
            continue
        try:
            result, _ = decoder.raw_decode(text[start_index:])
            return result
        except json.JSONDecodeError:
            continue
    raise ValueError(f"无法从模型输出中解析 JSON: {text}")


class ZhipuChatClient:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        timeout: int = 120,
    ) -> None:
        load_project_env()
        self.api_key = api_key or os.getenv("ZHIPUAI_API_KEY")
        self.model = model or os.getenv("ZHIPU_MODEL", "glm-4-flash")
        self.base_url = (base_url or os.getenv("ZHIPU_BASE_URL") or "https://open.bigmodel.cn/api/paas/v4").rstrip("/")
        self.timeout = timeout
        if not self.api_key:
            raise RuntimeError("未找到 ZHIPUAI_API_KEY，请在 .env 中配置。")

    def chat_completion(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        max_tokens: int | None = None,
        response_format: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if response_format is not None:
            payload["response_format"] = response_format

        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        if "error" in data:
            raise RuntimeError(f"智谱接口返回错误: {data['error']}")
        return data

    def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> str:
        payload = self.chat_completion(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return _extract_message_content(payload)

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> Any:
        raw_text = self.generate_text(
            system_prompt,
            user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return extract_json_from_text(raw_text)

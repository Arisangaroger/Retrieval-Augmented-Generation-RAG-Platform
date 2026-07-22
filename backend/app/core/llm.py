"""LLM providers: OpenAI, Ollama, and Mock."""

import json
from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator

import httpx
from openai import AsyncOpenAI

from app.config import get_settings


RAG_SYSTEM_PROMPT = """You are a helpful AI assistant with access to a knowledge base.
Answer questions based on the provided context. Follow these rules:

1. Base your answers primarily on the provided context.
2. If the context doesn't contain enough information, say so clearly.
3. Cite sources by referencing document names when relevant.
4. Be concise but thorough.
5. If asked about something outside the context, acknowledge the limitation.

Context:
{context}
"""


class BaseLLM(ABC):
    @abstractmethod
    async def generate(
        self,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> tuple[str, int | None]:
        pass

    @abstractmethod
    async def stream(
        self,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncGenerator[str, None]:
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        pass


class MockLLM(BaseLLM):
    @property
    def model_name(self) -> str:
        return "mock-llm"

    async def generate(
        self,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> tuple[str, int | None]:
        user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        context = ""
        for m in messages:
            if m["role"] == "system" and "Context:" in m["content"]:
                context = m["content"].split("Context:")[-1].strip()[:500]

        if context:
            answer = (
                f"Based on the retrieved knowledge base context, here is my response to: "
                f'"{user_msg}"\n\n'
                f"The relevant documents indicate the following key points from the context. "
                f"Please configure OPENAI_API_KEY or OLLAMA for full LLM-powered responses.\n\n"
                f"**Preview of retrieved context:**\n{context[:400]}..."
            )
        else:
            answer = (
                f'I received your question: "{user_msg}"\n\n'
                "No relevant context was found in the knowledge base. "
                "Try uploading documents or rephrasing your query.\n\n"
                "_Configure OPENAI_API_KEY or OLLAMA for full LLM responses._"
            )
        return answer, len(answer.split())

    async def stream(
        self,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncGenerator[str, None]:
        answer, _ = await self.generate(messages, temperature, max_tokens)
        words = answer.split(" ")
        for i, word in enumerate(words):
            yield word + (" " if i < len(words) - 1 else "")


class OpenAILLM(BaseLLM):
    def __init__(self) -> None:
        settings = get_settings()
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
        )
        self._model = settings.openai_model

    @property
    def model_name(self) -> str:
        return self._model

    async def generate(
        self,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> tuple[str, int | None]:
        settings = get_settings()
        response = await self.client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=temperature or settings.temperature,
            max_tokens=max_tokens or settings.max_tokens,
        )
        content = response.choices[0].message.content or ""
        tokens = response.usage.total_tokens if response.usage else None
        return content, tokens

    async def stream(
        self,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncGenerator[str, None]:
        settings = get_settings()
        stream = await self.client.chat.completions.create(
            model=self._model,
            messages=messages,
            temperature=temperature or settings.temperature,
            max_tokens=max_tokens or settings.max_tokens,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta


class OllamaLLM(BaseLLM):
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.ollama_base_url
        self._model = settings.ollama_model

    @property
    def model_name(self) -> str:
        return self._model

    async def generate(
        self,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> tuple[str, int | None]:
        settings = get_settings()
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self._model,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "temperature": temperature or settings.temperature,
                        "num_predict": max_tokens or settings.max_tokens,
                    },
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["message"]["content"], None

    async def stream(
        self,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncGenerator[str, None]:
        settings = get_settings()
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/chat",
                json={
                    "model": self._model,
                    "messages": messages,
                    "stream": True,
                    "options": {
                        "temperature": temperature or settings.temperature,
                        "num_predict": max_tokens or settings.max_tokens,
                    },
                },
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        data = json.loads(line)
                        if content := data.get("message", {}).get("content"):
                            yield content


def get_llm() -> BaseLLM:
    settings = get_settings()
    if settings.llm_provider == "openai" and settings.openai_api_key:
        return OpenAILLM()
    if settings.llm_provider == "ollama":
        return OllamaLLM()
    return MockLLM()

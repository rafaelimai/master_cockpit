import os
from typing import Protocol
import requests


class Provider(Protocol):
    name: str

    def capabilities(self) -> dict: ...
    def readiness(self) -> dict: ...
    def models(self) -> list[dict]: ...


class StaticProvider:
    def __init__(self, name: str, capabilities: list[str]):
        self.name = name
        self._capabilities = capabilities

    def capabilities(self) -> dict:
        return {"provider": self.name, "capabilities": self._capabilities, "implemented": False}

    def readiness(self) -> dict:
        return {"status": "unknown", "reason": "provider_adapter_not_configured"}


class ProviderRegistry:
    def __init__(self, endpoints: dict[str, str] | None = None):
        endpoints = endpoints or {}
        self._providers = {
            "llama_cpp": LlamaCppProvider(endpoints.get("llama_cpp", "http://127.0.0.1:8080")),
            "comfyui": StaticProvider("comfyui", ["image_generation"]),
            "dreamverse": StaticProvider("dreamverse", []),
        }

    def get(self, name: str) -> Provider | None:
        return self._providers.get(name)

    def capabilities(self) -> list[dict]:
        return [provider.capabilities() for provider in self._providers.values()]


class LlamaCppProvider:
    """Small HTTP adapter for llama.cpp's OpenAI-compatible server."""

    name = "llama_cpp"

    def __init__(self, endpoint: str, timeout: float | None = None):
        self.endpoint = endpoint.rstrip("/")
        self.timeout = timeout if timeout is not None else float(os.getenv("COCKPIT_LLM_TIMEOUT", "600"))

    def capabilities(self) -> dict:
        return {"provider": self.name, "capabilities": ["chat_completion", "streaming"], "implemented": True}

    def readiness(self) -> dict:
        try:
            response = requests.get(f"{self.endpoint}/health", timeout=3)
            ready = response.status_code == 200
            return {"status": "ready" if ready else "unavailable", "http_status": response.status_code}
        except requests.RequestException as exc:
            return {"status": "unavailable", "reason": type(exc).__name__}

    def models(self) -> list[dict]:
        try:
            response = requests.get(f"{self.endpoint}/v1/models", timeout=3)
            response.raise_for_status()
            data = response.json()
            return data.get("data", [])
        except (requests.RequestException, ValueError) as exc:
            raise RuntimeError("Não foi possível identificar os modelos no llama.cpp") from exc

    def chat(self, payload: dict) -> dict:
        try:
            response = requests.post(
                f"{self.endpoint}/v1/chat/completions", json=payload, timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.Timeout as exc:
            raise RuntimeError("llama.cpp não respondeu dentro do prazo") from exc
        except requests.RequestException as exc:
            raise RuntimeError("Falha ao chamar llama.cpp") from exc
        except ValueError as exc:
            raise RuntimeError("llama.cpp retornou JSON inválido") from exc


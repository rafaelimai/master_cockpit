from typing import Protocol


class Provider(Protocol):
    name: str

    def capabilities(self) -> dict: ...
    def readiness(self) -> dict: ...


class StaticProvider:
    def __init__(self, name: str, capabilities: list[str]):
        self.name = name
        self._capabilities = capabilities

    def capabilities(self) -> dict:
        return {"provider": self.name, "capabilities": self._capabilities, "implemented": False}

    def readiness(self) -> dict:
        return {"status": "unknown", "reason": "provider_adapter_not_configured"}


class ProviderRegistry:
    def __init__(self):
        self._providers = {
            "llama_cpp": StaticProvider("llama_cpp", ["chat_completion"]),
            "comfyui": StaticProvider("comfyui", ["image_generation"]),
            "dreamverse": StaticProvider("dreamverse", []),
        }

    def get(self, name: str) -> Provider | None:
        return self._providers.get(name)

    def capabilities(self) -> list[dict]:
        return [provider.capabilities() for provider in self._providers.values()]


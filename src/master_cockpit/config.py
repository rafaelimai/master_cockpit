from pathlib import Path
try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

from pydantic import BaseModel, Field


class ServiceConfig(BaseModel):
    id: str
    display_name: str
    endpoint: str | None = None
    managed: bool = False


class ModelConfig(BaseModel):
    id: str
    revision: str = "local"
    alias: str | None = None
    provider: str
    context_window: int = 32768
    capabilities: dict[str, bool] = Field(default_factory=dict)
    availability: str = "registered"
    model_path: str | None = None
    runtime_service: str = "llama-cpp"
    runtime_args: list[str] = Field(default_factory=list)


class Settings(BaseModel):
    database_path: Path = Path("data/master_cockpit.db")
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8765, ge=1, le=65535)
    services: list[ServiceConfig] = Field(default_factory=list)
    models: list[ModelConfig] = Field(default_factory=list)
    llama_cpp_binary: str = "/usr/local/bin/llama-server"
    llama_cpp_context_size: int = Field(default=32768, ge=512, le=131072)
    llama_cpp_activation_timeout: int = Field(default=600, ge=30, le=3600)


def default_settings() -> Settings:
    return Settings(
        services=[
            ServiceConfig(id="llama-cpp", display_name="llama.cpp", endpoint="http://127.0.0.1:8080"),
            ServiceConfig(id="comfyui", display_name="ComfyUI", endpoint="http://127.0.0.1:8188"),
            ServiceConfig(id="dreamverse", display_name="DreamVerse", endpoint="http://127.0.0.1:8092"),
        ]
    )


def load_settings(path: Path | None = None) -> Settings:
    if path is None:
        path = Path("config/config.toml")
    if not path.exists():
        return default_settings()
    with path.open("rb") as handle:
        return Settings.model_validate(tomllib.load(handle))


from pathlib import Path

from pydantic import BaseModel, Field


class ServiceConfig(BaseModel):
    id: str
    display_name: str
    endpoint: str | None = None
    managed: bool = False


class Settings(BaseModel):
    database_path: Path = Path("data/master_cockpit.db")
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8765, ge=1, le=65535)
    services: list[ServiceConfig] = []


def default_settings() -> Settings:
    return Settings(
        services=[
            ServiceConfig(id="llama-cpp", display_name="llama.cpp", endpoint="http://127.0.0.1:8080"),
            ServiceConfig(id="comfyui", display_name="ComfyUI", endpoint="http://127.0.0.1:8188"),
            ServiceConfig(id="dreamverse", display_name="DreamVerse", endpoint="http://127.0.0.1:8092"),
        ]
    )


from unittest.mock import Mock, patch

import requests

from master_cockpit.providers.base import LlamaCppProvider


def test_llama_provider_reports_real_capability():
    provider = LlamaCppProvider("http://llama:8080")
    assert provider.capabilities()["implemented"] is True
    assert "chat_completion" in provider.capabilities()["capabilities"]


@patch("master_cockpit.providers.base.requests.get")
def test_llama_provider_readiness(mock_get):
    mock_get.return_value.status_code = 200
    assert LlamaCppProvider("http://llama:8080").readiness() == {"status": "ready", "http_status": 200}
    mock_get.assert_called_once_with("http://llama:8080/health", timeout=3)


@patch("master_cockpit.providers.base.requests.post")
def test_llama_provider_forwards_chat_payload(mock_post):
    response = Mock()
    response.json.return_value = {"id": "chatcmpl-1", "choices": []}
    mock_post.return_value = response
    payload = {"model": "qwen", "messages": [{"role": "user", "content": "oi"}]}

    result = LlamaCppProvider("http://llama:8080").chat(payload)

    assert result["id"] == "chatcmpl-1"
    mock_post.assert_called_once_with(
        "http://llama:8080/v1/chat/completions", json=payload, timeout=600.0
    )


@patch("master_cockpit.providers.base.requests.post", side_effect=requests.Timeout)
def test_llama_provider_translates_timeout(mock_post):
    try:
        LlamaCppProvider("http://llama:8080").chat({})
    except RuntimeError as exc:
        assert "não respondeu" in str(exc)
    else:
        raise AssertionError("timeout deveria virar RuntimeError")

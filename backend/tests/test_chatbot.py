"""Tests for the GroqCloud + Live DB Chatbot endpoint and UI command detection."""
from unittest.mock import AsyncMock, patch


def test_chat_ui_theme_and_language_commands(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Already in dark mode -> should report already dark and return no actions
    r1 = client.post(
        "/api/chat",
        json={
            "message": "cambia a modo oscuro",
            "current_theme": "dark",
            "current_language": "es",
        },
        headers=headers,
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["actions"] == []
    assert "ya está en modo oscuro" in d1["reply"].lower()

    # In light mode -> asking for dark mode should return set_theme=dark
    r2 = client.post(
        "/api/chat",
        json={
            "message": "cambia a modo oscuro",
            "current_theme": "light",
            "current_language": "es",
        },
        headers=headers,
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert {"type": "set_theme", "value": "dark"} in d2["actions"]

    # Switch to English
    r3 = client.post(
        "/api/chat",
        json={
            "message": "switch to english",
            "current_theme": "dark",
            "current_language": "es",
        },
        headers=headers,
    )
    assert r3.status_code == 200
    d3 = r3.json()
    assert {"type": "set_language", "value": "en"} in d3["actions"]


def test_chat_db_question_with_mocked_groq(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}

    class FakeResp:
        status_code = 200

        def raise_for_status(self):
            return None

        def json(self):
            return {
                "choices": [
                    {"message": {"content": "Actualmente hay riesgos registrados en PostgreSQL."}}
                ]
            }

    with patch("app.services.chatbot_service.settings.GROQ_API_KEY", "gsk_test_fake_key_123456"), \
         patch("app.services.chatbot_service.httpx.AsyncClient.post", new=AsyncMock(return_value=FakeResp())):
        r = client.post(
            "/api/chat",
            json={
                "message": "¿Cuántos riesgos hay en la base de datos?",
                "current_theme": "dark",
                "current_language": "es",
            },
            headers=headers,
        )
        assert r.status_code == 200
        data = r.json()
        assert data["provider"] == "groqcloud"
        assert "PostgreSQL" in data["reply"]

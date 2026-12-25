import httpx

from app.config import settings


def send_email(destination: str, message: str, notification_id: str):
    return httpx.post(
        "https://api.resend.com/emails",
        headers={
            "Authorization": f"Bearer {settings.resend_api_key}",
            "Idempotency-Key": f"pulse/{notification_id}",
        },
        json={
            "from": settings.resend_from_email,
            "to": [destination],
            "subject": message.splitlines()[0],
            "text": message,
        },
        timeout=10, trust_env=False,
    )

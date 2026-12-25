import re

import httpx


WEBHOOK = re.compile(r"https://hooks\.slack(?:-gov)?\.com/services/[A-Za-z0-9]+/[A-Za-z0-9]+/[A-Za-z0-9]+\Z")


def valid_webhook(url: str):
    return WEBHOOK.fullmatch(url) is not None


def send_slack(destination: str, message: str):
    if not valid_webhook(destination):
        raise ValueError("Invalid Slack webhook")
    # Plain text blocks avoid interpreting monitor names as mentions or Slack markup.
    return httpx.post(
        destination,
        json={
            "text": message, "unfurl_links": False, "unfurl_media": False,
            "blocks": [{"type": "section", "text": {"type": "plain_text", "text": message}}],
        },
        timeout=10, trust_env=False,
    )

import argparse
import sys
import smtplib
from pathlib import Path
from email.message import EmailMessage

sys.path.insert(0, "/home/lambda/SwiftAgent-be")

from app.core.config import settings
from app.services.email_utils import add_html_with_inline_images

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = PROJECT_ROOT / "app" / "email_templates"

DEFAULT_RECIPIENTS = ["aleenfestus@gmail.com", "abdulabiola21@gmail.com"]
BASE_URL = "https://api.swiftagents.org"

PLACEHOLDER_REPLACEMENTS = {
    "{{d0}}": "1",
    "{{d1}}": "2",
    "{{d2}}": "3",
    "{{d3}}": "4",
    "{{d4}}": "5",
    "{{d5}}": "6",
    "{{app_name}}": "SwiftAgent",
    "{{purpose_label}}": "verification",
    "{{ttl_minutes}}": "10",
    "{{name}}": "John Doe",
    "{{dashboardUrl}}": "https://swiftagents.org",
    "{{base_url}}": BASE_URL,
}


def render_template(html: str) -> str:
    for placeholder, replacement in PLACEHOLDER_REPLACEMENTS.items():
        html = html.replace(placeholder, replacement)
    return html


def send_templates(recipients: list[str]) -> None:
    html_files = sorted([f for f in TEMPLATES_DIR.iterdir() if f.suffix == ".html"])
    if not html_files:
        raise SystemExit(f"No email templates found in {TEMPLATES_DIR}")

    with smtplib.SMTP_SSL(settings.ZOHO_SMTP_SERVER, settings.ZOHO_SMTP_PORT) as smtp:
        smtp.login(settings.ZOHO_EMAIL, settings.ZOHO_APP_PASSWORD)

        for template_path in html_files:
            html = template_path.read_text(encoding="utf-8")
            html = render_template(html)

            msg = EmailMessage()
            msg["Subject"] = f"Live email template: {template_path.name}"
            msg["From"] = settings.ZOHO_EMAIL
            msg["To"] = ", ".join(recipients)
            msg.set_content(f"Forwarding live email template file {template_path.name}.")
            add_html_with_inline_images(msg, html)

            print(f"Sending {template_path.name} to {recipients}...")
            smtp.send_message(msg)
            print(f"Sent {template_path.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Forward all live email templates to one or more recipients.")
    parser.add_argument(
        "--to",
        dest="recipients",
        nargs="+",
        default=DEFAULT_RECIPIENTS,
        help="Recipient email address(es) to send templates to. Defaults to aleenfestus@gmail.com and abdulabiola21@gmail.com.",
    )
    args = parser.parse_args()
    send_templates(args.recipients)

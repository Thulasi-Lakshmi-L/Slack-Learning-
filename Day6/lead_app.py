import logging
import os
import requests
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("day6_lead_modal")

app = App(token=os.environ.get("SLACK_BOT_TOKEN"))


def get_salesforce_token() -> tuple[str, str]:
    """Authenticates via OAuth 2.0 Client Credentials flow using Consumer Key & Secret."""
    domain = os.environ["SF_DOMAIN"].strip().rstrip("/")
    if not domain.startswith("http"):
        domain = f"https://{domain}"

    resp = requests.post(
        f"{domain}/services/oauth2/token",
        data={
            "grant_type": "client_credentials",
            "client_id": os.environ["SF_CONSUMER_KEY"].strip(),
            "client_secret": os.environ["SF_CONSUMER_SECRET"].strip(),
        },
        timeout=15,
    )
    data = resp.json()
    if resp.status_code != 200 or "access_token" not in data:
        raise RuntimeError(f"Salesforce OAuth failed ({resp.status_code}): {data}")

    return data["access_token"], data["instance_url"]


def create_lead_in_salesforce(first_name: str, last_name: str, company: str, email: str) -> str:
    """Creates a Lead via Salesforce REST API and returns the new 18-char Lead ID."""
    access_token, instance_url = get_salesforce_token()

    payload = {
        "LastName": last_name,
        "Company": company,
    }
    if first_name:
        payload["FirstName"] = first_name
    if email:
        payload["Email"] = email

    resp = requests.post(
        f"{instance_url}/services/data/v60.0/sobjects/Lead/",
        json=payload,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        timeout=15,
    )
    data = resp.json()
    if resp.status_code == 201 and data.get("success") and data.get("id"):
        return data["id"]
    raise RuntimeError(f"Salesforce Lead creation failed ({resp.status_code}): {data}")


@app.command("/create-lead")
def open_create_lead_modal(ack, body, client):
    ack()
    client.views_open(
        trigger_id=body["trigger_id"],
        view={
            "type": "modal",
            "callback_id": "create_lead_modal",
            "title": {"type": "plain_text", "text": "Create Salesforce Lead"},
            "submit": {"type": "plain_text", "text": "Create Lead"},
            "close": {"type": "plain_text", "text": "Cancel"},
            "blocks": [
                {
                    "type": "input",
                    "block_id": "first_name_block",
                    "optional": True,
                    "label": {"type": "plain_text", "text": "First Name"},
                    "element": {
                        "type": "plain_text_input",
                        "action_id": "first_name_input",
                        "placeholder": {"type": "plain_text", "text": "e.g., Priya"},
                    },
                },
                {
                    "type": "input",
                    "block_id": "last_name_block",
                    "label": {"type": "plain_text", "text": "Last Name"},
                    "element": {
                        "type": "plain_text_input",
                        "action_id": "last_name_input",
                        "placeholder": {"type": "plain_text", "text": "e.g., Sharma"},
                    },
                },
                {
                    "type": "input",
                    "block_id": "company_block",
                    "label": {"type": "plain_text", "text": "Company"},
                    "element": {
                        "type": "plain_text_input",
                        "action_id": "company_input",
                        "placeholder": {"type": "plain_text", "text": "e.g., Nubis IT Services"},
                    },
                },
                {
                    "type": "input",
                    "block_id": "email_block",
                    "optional": True,
                    "label": {"type": "plain_text", "text": "Email"},
                    "element": {
                        "type": "plain_text_input",
                        "action_id": "email_input",
                        "placeholder": {"type": "plain_text", "text": "e.g., priya@example.com"},
                    },
                },
            ],
        },
    )


@app.view("create_lead_modal")
def handle_create_lead_submission(ack, body, view, client):
    values = view["state"]["values"]
    first_name = (values["first_name_block"]["first_name_input"].get("value") or "").strip()
    last_name = (values["last_name_block"]["last_name_input"].get("value") or "").strip()
    company = (values["company_block"]["company_input"].get("value") or "").strip()
    email = (values["email_block"]["email_input"].get("value") or "").strip()

    errors = {}
    if not last_name:
        errors["last_name_block"] = "Last Name is required."
    if not company:
        errors["company_block"] = "Company is required."
    if errors:
        ack(response_action="errors", errors=errors)
        return

    ack()
    user_id = body["user"]["id"]

    try:
        lead_id = create_lead_in_salesforce(first_name, last_name, company, email)
        logger.info(f"Created Salesforce Lead {lead_id} for {last_name} ({company})")

        client.chat_postMessage(
            channel=user_id,
            text=(
                f":white_check_mark: *Salesforce Lead Created!*\n"
                f"• *Name:* {first_name} {last_name}\n"
                f"• *Company:* {company}\n"
                f"• *Email:* {email or 'N/A'}\n"
                f"• *Salesforce Lead ID:* `{lead_id}`"
            ),
        )
    except Exception as e:
        logger.error(f"Error creating lead: {e}")
        client.chat_postMessage(
            channel=user_id,
            text=f":x: *Failed to create Salesforce Lead:* {str(e)}",
        )


if __name__ == "__main__":
    logger.info("Starting Day 6 Lead Modal app in Socket Mode...")
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()
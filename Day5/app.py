import json
import logging
import os
import uuid
from pathlib import Path
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

app = App(token=os.environ["SLACK_BOT_TOKEN"])
APPROVER_CHANNEL = os.environ.get("APPROVER_CHANNEL_ID", "")
DATA_FILE = Path(__file__).parent / "approvals.json"

CUSTOMER_PRODUCTS = {
    "Acme Corp": ["Enterprise CRM", "Data Cloud Add-on", "Marketing Pro"],
    "Globex Industries": ["Analytics Suite", "API Gateway"],
    "Initech": ["Core Platform", "Dedicated Support"],
}


def load_approvals() -> list[dict]:
    if not DATA_FILE.exists():
        return []
    return json.loads(DATA_FILE.read_text(encoding="utf-8-sig"))


def save_approvals(records: list[dict]) -> None:
    DATA_FILE.write_text(json.dumps(records, indent=2), encoding="utf-8")


# ==========================================
# LAB 5.1: /discount Modal & Validation
# ==========================================
@app.command("/discount")
def open_discount_modal(ack, body, client):
    ack()
    client.views_open(
        trigger_id=body["trigger_id"],
        view={
            "type": "modal",
            "callback_id": "discount_modal_submit",
            "title": {"type": "plain_text", "text": "Discount Approval"},
            "submit": {"type": "plain_text", "text": "Submit"},
            "close": {"type": "plain_text", "text": "Cancel"},
            "blocks": [
                {
                    "type": "input",
                    "block_id": "account_block",
                    "label": {"type": "plain_text", "text": "Account Name"},
                    "element": {
                        "type": "plain_text_input",
                        "action_id": "account_input",
                        "placeholder": {"type": "plain_text", "text": "e.g. Acme Corp"},
                    },
                },
                {
                    "type": "input",
                    "block_id": "value_block",
                    "label": {"type": "plain_text", "text": "Opportunity Value ($)"},
                    "element": {
                        "type": "number_input",
                        "is_decimal_allowed": True,
                        "action_id": "value_input",
                    },
                },
                {
                    "type": "input",
                    "block_id": "discount_block",
                    "label": {"type": "plain_text", "text": "Discount (%)"},
                    "element": {
                        "type": "number_input",
                        "is_decimal_allowed": True,
                        "action_id": "discount_input",
                    },
                },
                {
                    "type": "input",
                    "block_id": "justification_block",
                    "label": {"type": "plain_text", "text": "Justification"},
                    "element": {
                        "type": "plain_text_input",
                        "multiline": True,
                        "action_id": "justification_input",
                    },
                },
            ],
        },
    )


@app.view("discount_modal_submit")
def handle_discount_submission(ack, body, view, client):
    values = view["state"]["values"]
    account = values["account_block"]["account_input"]["value"].strip()
    opp_value = float(values["value_block"]["value_input"]["value"])
    discount_pct = float(values["discount_block"]["discount_input"]["value"])
    justification = values["justification_block"]["justification_input"]["value"].strip()
    user_id = body["user"]["id"]

    # Inline validation: discount must be <= 40%
    if discount_pct > 40 or discount_pct <= 0:
        ack(
            response_action="errors",
            errors={
                "discount_block": "Discount must be between 0.1% and 40%. Discounts above 40% are not permitted."
            },
        )
        return

    ack()

    needs_approval = discount_pct > 15
    status = "Pending" if needs_approval else "Auto-Approved"
    req_id = str(uuid.uuid4())[:8]

    record = {
        "id": req_id,
        "user_id": user_id,
        "account": account,
        "opp_value": opp_value,
        "discount_pct": discount_pct,
        "justification": justification,
        "status": status,
    }
    records = load_approvals()
    records.append(record)
    save_approvals(records)

    if needs_approval and APPROVER_CHANNEL:
        client.chat_postMessage(
            channel=APPROVER_CHANNEL,
            text=f"Discount approval needed for {account} ({discount_pct}%)",
            blocks=[
                {
                    "type": "header",
                    "text": {"type": "plain_text", "text": "Discount Approval Request"},
                },
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*Account:*\n{account}"},
                        {"type": "mrkdwn", "text": f"*Requested By:*\n<@{user_id}>"},
                        {"type": "mrkdwn", "text": f"*Deal Value:*\n${opp_value:,.2f}"},
                        {"type": "mrkdwn", "text": f"*Discount:*\n{discount_pct}%"},
                    ],
                },
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": f"*Justification:*\n{justification}"},
                },
                {
                    "type": "actions",
                    "block_id": f"approval_actions_{req_id}",
                    "elements": [
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "Approve"},
                            "style": "primary",
                            "action_id": "approve_discount",
                            "value": req_id,
                        },
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "Reject"},
                            "style": "danger",
                            "action_id": "reject_discount",
                            "value": req_id,
                        },
                    ],
                },
            ],
        )
    else:
        client.chat_postMessage(
            channel=user_id,
            text=f"Your {discount_pct}% discount for *{account}* was auto-approved (<= 15%).",
        )


@app.action("approve_discount")
@app.action("reject_discount")
def handle_approval_decision(ack, body, client):
    ack()
    action = body["actions"][0]
    req_id = action["value"]
    decision = "Approved" if action["action_id"] == "approve_discount" else "Rejected"
    approver_id = body["user"]["id"]

    records = load_approvals()
    target = None
    for r in records:
        if r["id"] == req_id:
            r["status"] = decision
            target = r
            break
    save_approvals(records)

    if target:
        client.chat_update(
            channel=body["channel"]["id"],
            ts=body["message"]["ts"],
            text=f"Discount {decision} for {target['account']}",
            blocks=[
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*{decision}* by <@{approver_id}> — *{target['account']}* ({target['discount_pct']}% off ${target['opp_value']:,.2f})",
                    },
                }
            ],
        )


# ==========================================
# LAB 5.2: App Home Dashboard & Refresh
# ==========================================
def publish_home_view(client, user_id: str):
    records = load_approvals()
    user_records = [r for r in records if r["user_id"] == user_id]
    pending = [r for r in user_records if r["status"] == "Pending"]
    approved = [r for r in user_records if r["status"] == "Approved"]
    auto_approved = [r for r in user_records if r["status"] == "Auto-Approved"]

    blocks = [
        {
            "type": "header",
            "text": {"type": "plain_text", "text": "Sales Deal & Approval Dashboard"},
        },
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Refresh Dashboard"},
                    "action_id": "refresh_home_btn",
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Configure Deal (Multi-Step)"},
                    "style": "primary",
                    "action_id": "open_multistep_btn",
                },
            ],
        },
        {"type": "divider"},
        {
            "type": "section",
            "fields": [
                {"type": "mrkdwn", "text": f"*Total Requests:*\n{len(user_records)}"},
                {"type": "mrkdwn", "text": f"*Pending Approvals:*\n{len(pending)}"},
                {"type": "mrkdwn", "text": f"*Approved:*\n{len(approved) + len(auto_approved)}"},
            ],
        },
        {"type": "divider"},
        {
            "type": "section",
            "text": {"type": "mrkdwn", "text": "*Your Pending Approvals*"},
        },
    ]

    if not pending:
        blocks.append(
            {
                "type": "context",
                "elements": [{"type": "mrkdwn", "text": "No pending discount approvals."}],
            }
        )
    else:
        for item in pending:
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"• *{item['account']}* — `{item['discount_pct']}%` on `${item['opp_value']:,.2f}` (ID: `{item['id']}`)",
                    },
                }
            )

    client.views_publish(
        user_id=user_id,
        view={"type": "home", "blocks": blocks},
    )


@app.event("app_home_opened")
def handle_app_home_opened(event, client):
    publish_home_view(client, event["user"])


@app.action("refresh_home_btn")
def handle_refresh_home(ack, body, client):
    ack()
    publish_home_view(client, body["user"]["id"])


# ==========================================
# LAB 5.3: Multi-Step Modal (views_push)
# ==========================================
@app.action("open_multistep_btn")
def open_step_one_modal(ack, body, client):
    ack()
    customer_options = [
        {"text": {"type": "plain_text", "text": name}, "value": name}
        for name in CUSTOMER_PRODUCTS
    ]
    client.views_open(
        trigger_id=body["trigger_id"],
        view={
            "type": "modal",
            "callback_id": "multistep_step1_submit",
            "title": {"type": "plain_text", "text": "Step 1: Select Customer"},
            "submit": {"type": "plain_text", "text": "Next"},
            "close": {"type": "plain_text", "text": "Cancel"},
            "blocks": [
                {
                    "type": "input",
                    "block_id": "customer_block",
                    "label": {"type": "plain_text", "text": "Choose a Customer"},
                    "element": {
                        "type": "static_select",
                        "action_id": "customer_select",
                        "options": customer_options,
                    },
                }
            ],
        },
    )


@app.view("multistep_step1_submit")
def handle_step_one_submission(ack, view):
    selected_customer = view["state"]["values"]["customer_block"]["customer_select"][
        "selected_option"
    ]["value"]
    products = CUSTOMER_PRODUCTS.get(selected_customer, [])
    product_options = [
        {"text": {"type": "plain_text", "text": p}, "value": p} for p in products
    ]

    # Push Step 2 onto the modal stack and pass customer in private_metadata
    ack(
        response_action="push",
        view={
            "type": "modal",
            "callback_id": "multistep_step2_submit",
            "private_metadata": json.dumps({"customer": selected_customer}),
            "title": {"type": "plain_text", "text": "Step 2: Product Lines"},
            "submit": {"type": "plain_text", "text": "Finish"},
            "close": {"type": "plain_text", "text": "Back"},
            "blocks": [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Customer:* {selected_customer}",
                    },
                },
                {
                    "type": "input",
                    "block_id": "products_block",
                    "label": {"type": "plain_text", "text": "Select Product Lines"},
                    "element": {
                        "type": "multi_static_select",
                        "action_id": "products_select",
                        "options": product_options,
                    },
                },
            ],
        },
    )


@app.view("multistep_step2_submit")
def handle_step_two_submission(ack, body, view, client):
    # Clear the entire modal stack on final submit
    ack(response_action="clear")
    metadata = json.loads(view["private_metadata"])
    customer = metadata["customer"]
    selected_opts = view["state"]["values"]["products_block"]["products_select"][
        "selected_options"
    ]
    chosen_products = [opt["value"] for opt in selected_opts]

    client.chat_postMessage(
        channel=body["user"]["id"],
        text=f"Deal configured for {customer}",
        blocks=[
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Deal Configuration Saved*\n• *Customer:* {customer}\n• *Product Lines:* {', '.join(chosen_products)}",
                },
            }
        ],
    )


if __name__ == "__main__":
    logger.info("Starting Day 5 Slack Bolt app...")
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()
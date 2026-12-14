import hmac
import logging
import os
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from slack_bolt import App as SlackApp
from slack_bolt.adapter.flask import SlackRequestHandler

from order_client import get_order
from salesforce_client import find_accounts, account_record_url, SalesforceConfigError

load_dotenv()
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    force=True
)

logging.getLogger("urllib3").setLevel(logging.DEBUG)

logger = logging.getLogger("day7-integration-lab")

slack = SlackApp(
    token=os.getenv("SLACK_BOT_TOKEN"),
    signing_secret=os.getenv("SLACK_SIGNING_SECRET"),
)
handler = SlackRequestHandler(slack)
web = Flask(__name__)


def money(value):
    if value in (None, ""):
        return "Not provided"
    try:
        return f"${Decimal(str(value)):,.2f}"
    except (InvalidOperation, ValueError):
        return str(value)


# ---------------- Lab 7.2: /account <name> ----------------
@slack.command("/account")
def account_command(ack, command, respond, logger):
    ack()  # Acknowledge within Slack's short response deadline.
    name = (command.get("text") or "").strip()
    if not name:
        respond(response_type="ephemeral", text="Usage: `/account <account name>`")
        return

    try:
        records = find_accounts(name, limit=5)
        if not records:
            respond(response_type="ephemeral", text=f"No Salesforce accounts found for *{name}*.")
            return

        blocks = [{"type": "section", "text": {
            "type": "mrkdwn", "text": f"*Salesforce account search:* `{name}`"
        }}]
        for account in records:
            owner = (account.get("Owner") or {}).get("Name", "Unknown")
            opps = (account.get("Opportunities") or {}).get("records", [])
            opp_text = "\n".join(
                f"• {o.get('Name', 'Unnamed')} — {o.get('StageName', 'No stage')} — {money(o.get('Amount'))}"
                for o in opps
            ) or "No opportunities returned"
            blocks.extend([
                {"type": "section", "text": {"type": "mrkdwn", "text":
                    f"*<{account_record_url(account['Id'])}|{account.get('Name', 'Unnamed account')}>*\n"
                    f"Owner: {owner} | Industry: {account.get('Industry') or 'Not set'}\n"
                    f"Last activity: {account.get('LastActivityDate') or 'No activity date'}\n"
                    f"Phone: {account.get('Phone') or 'Not provided'}\n"
                    f"*Recent opportunities*\n{opp_text}"}},
                {"type": "actions", "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "Open in Salesforce"},
                        "url": account_record_url(account["Id"]),
                    }
                ]},
                {"type": "divider"},
            ])
        respond(response_type="ephemeral", blocks=blocks)
    except SalesforceConfigError as exc:
        respond(response_type="ephemeral", text=str(exc))
    except requests.HTTPError as exc:
        logger.exception("Salesforce API returned an HTTP error")
        respond(response_type="ephemeral", text=f"Salesforce API error: {exc.response.status_code}. Check API access and permissions.")
    except requests.RequestException:
        logger.exception("Salesforce request failed")
        respond(response_type="ephemeral", text="Could not reach Salesforce. Check the connection and try again.")
    except Exception:
        logger.exception("Unexpected /account error")
        respond(response_type="ephemeral", text="Unexpected error while searching Salesforce. Check the app logs.")


# ---------------- Lab 7.3: /order <order-id> ----------------
@slack.command("/order")
def order_command(ack, command, respond, logger):
    ack()
    order_id = (command.get("text") or "").strip()
    if not order_id:
        respond(response_type="ephemeral", text="Usage: `/order <order-id>`")
        return
    try:
        order = get_order(order_id)
        blocks = [
            {"type": "header", "text": {"type": "plain_text", "text": f"Order {order.get('order_id', order_id)}"}},
            {"type": "section", "fields": [
                {"type": "mrkdwn", "text": f"*Status*\n{order.get('status', 'Unknown')}"},
                {"type": "mrkdwn", "text": f"*Dealer*\n{order.get('dealer', 'Not provided')}"},
                {"type": "mrkdwn", "text": f"*Total*\n{money(order.get('total'))}"},
                {"type": "mrkdwn", "text": f"*Last updated*\n{order.get('updated_at', 'Not provided')}"},
            ]},
        ]
        respond(response_type="ephemeral", blocks=blocks)
    except requests.HTTPError as exc:
        logger.exception("Order API HTTP error")
        respond(response_type="ephemeral", text=f"Order service returned HTTP {exc.response.status_code}.")
    except requests.RequestException:
        logger.exception("Order API connection/timeout error")
        respond(response_type="ephemeral", text="Order service could not be reached after retries. Check logs and try again.")
    except Exception:
        logger.exception("Unexpected order lookup error")
        respond(response_type="ephemeral", text="Unexpected order lookup error. Check app logs.")


# ---------------- Slack event endpoint ----------------
@web.route("/slack/events", methods=["POST"])
def slack_events():
    return handler.handle(request)


@web.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "day7-slack-integration-lab"})


# ---------------- Lab 7.1: Deal-won incoming webhook ----------------
@web.route("/webhooks/deal-won", methods=["POST"])
def deal_won_webhook():
    expected = os.getenv("WEBHOOK_SHARED_SECRET", "")
    supplied = request.headers.get("X-Webhook-Secret", "")
    if not expected or not hmac.compare_digest(expected, supplied):
        return jsonify({"error": "unauthorized"}), 401

    payload = request.get_json(silent=True) or {}
    required = ("opportunity_name", "account_name", "amount")
    missing = [field for field in required if payload.get(field) in (None, "")]
    if missing:
        return jsonify({"error": "missing fields", "fields": missing}), 400

    try:
        amount = money(payload["amount"])
    except Exception:
        amount = str(payload["amount"])

    won_at = payload.get("closed_at") or datetime.now(timezone.utc).isoformat()
    blocks = [
        {"type": "header", "text": {"type": "plain_text", "text": "🎉 Deal won!"}},
        {"type": "section", "fields": [
            {"type": "mrkdwn", "text": f"*Opportunity*\n{payload['opportunity_name']}"},
            {"type": "mrkdwn", "text": f"*Account*\n{payload['account_name']}"},
            {"type": "mrkdwn", "text": f"*Amount*\n{amount}"},
            {"type": "mrkdwn", "text": f"*Closed at*\n{won_at}"},
        ]},
    ]
    if payload.get("owner"):
        blocks.append({"type": "context", "elements": [
            {"type": "mrkdwn", "text": f"Owner: {payload['owner']}"}
        ]})

    webhook_url = os.getenv("SLACK_INCOMING_WEBHOOK_URL", "")
    if not webhook_url:
        return jsonify({"error": "SLACK_INCOMING_WEBHOOK_URL is not configured"}), 500
    try:
        result = requests.post(webhook_url, json={"blocks": blocks}, timeout=(3.05, 10))
        result.raise_for_status()
        return jsonify({"status": "posted to Slack"}), 200
    except requests.RequestException:
        logger.exception("Slack incoming webhook failed")
        return jsonify({"error": "Slack webhook delivery failed"}), 502


# ---------------- Lab 7.3: Mock MuleSoft / ERP endpoint ----------------
@web.route("/mock-mulesoft/orders/<order_id>", methods=["GET"])
def mock_mulesoft_order(order_id):
    # Demo data only. Replace this endpoint with a real MuleSoft API in production.
    demo_orders = {
        "ORD-1001": {"order_id": "ORD-1001", "status": "Shipped", "dealer": "Coimbatore Dealer", "total": 12500, "updated_at": "2026-12-06T15:30:00+05:30"},
        "ORD-1002": {"order_id": "ORD-1002", "status": "Processing", "dealer": "Chennai Dealer", "total": 8200, "updated_at": "2026-12-07T09:00:00+05:30"},
        "ORD-1003": {"order_id": "ORD-1003", "status": "Credit Hold", "dealer": "Madurai Dealer", "total": 42000, "updated_at": "2026-12-07T08:15:00+05:30"},
    }
    if order_id not in demo_orders:
        return jsonify({"error": "order not found", "order_id": order_id}), 404
    return jsonify(demo_orders[order_id])

import re

if __name__ == "__main__":
    port = int(os.getenv("PORT", "3000"))
    web.run(host="0.0.0.0", port=port, debug=False)

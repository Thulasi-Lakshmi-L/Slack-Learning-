import os
from slack_bolt import App
from services.order_service import OrderRepository

order_repo = OrderRepository()


def register_commands(app: App) -> None:
    @app.command("/order-status")
    def handle_order_status(ack, respond, command):
        ack()
        raw_id = (command.get("text") or "").strip()

        if not raw_id:
            respond("⚠️ Please provide an order ID. Usage: `/order-status 101`")
            return

        order = order_repo.get_by_id(raw_id)
        if not order:
            respond(f"❌ Order `#{raw_id}` was not found. Valid sample IDs: `101`–`104`.")
            return

        respond(
            blocks=[
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f"*Order #{order.order_id} Details*\n"
                            f"• *Customer:* {order.customer_name}\n"
                            f"• *Item:* {order.item}\n"
                            f"• *Status:* {order.status.value}\n"
                            f"• *ETA:* {order.eta}"
                        ),
                    },
                }
            ],
            text=f"Order #{order.order_id}: {order.status.value}",
        )

    @app.command("/leave-request")
    def handle_leave_request(ack, respond, client, command):
        ack()
        requester_id = command["user_id"]
        details = (command.get("text") or "").strip() or "Annual Leave (Dates not specified)"
        managers_channel = os.environ["MANAGERS_CHANNEL_ID"]

        client.chat_postMessage(
            channel=managers_channel,
            text=f"New leave request from <@{requester_id}>",
            blocks=[
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*New Leave Request*\n*Requester:* <@{requester_id}>\n*Details:* {details}",
                    },
                },
                {
                    "type": "actions",
                    "elements": [
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "Approve"},
                            "style": "primary",
                            "action_id": "leave_approve",
                            "value": f"{requester_id}|{details}",
                        },
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "Reject"},
                            "style": "danger",
                            "action_id": "leave_reject",
                            "value": f"{requester_id}|{details}",
                        },
                    ],
                },
            ],
        )
        respond("✅ Your leave request has been submitted to `#managers` for approval.")
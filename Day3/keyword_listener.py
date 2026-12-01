import os
import re
import time
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk.socket_mode.builtin import SocketModeClient
from slack_sdk.web import WebClient

load_dotenv()

custom_client = WebClient(token=os.environ.get("SLACK_BOT_TOKEN"), timeout=30)

app = App(
    client=custom_client,
    token_verification_enabled=False
)

MOCK_ORDERS = {
    "101": "📦 *Shipped* — Out for delivery via BlueDart (ETA: Today by 6:00 PM)",
    "102": "⏳ *Processing* — Packed at Chennai warehouse, awaiting courier pickup",
    "103": "✅ *Delivered* — Signed for at the front desk yesterday",
    "104": "⚠️ *Delayed* — Weather hold at transit hub; rescheduled for tomorrow"
}

ORDER_PATTERN = re.compile(r"order #(\d+)", re.IGNORECASE)


@app.message(ORDER_PATTERN)
def handle_order_lookup(message, context, say, logger):
    if message.get("bot_id") or message.get("subtype") == "bot_message":
        return

    order_id = context["matches"][0]
    thread_ts = message.get("thread_ts") or message.get("ts")
    user_id = message.get("user")

    status = MOCK_ORDERS.get(order_id)

    if status:
        reply_text = f"Hi <@{user_id}>, here is the status for *Order #{order_id}*:\n> {status}"
    else:
        reply_text = (
            f"Sorry <@{user_id}>, I couldn't find *Order #{order_id}* in our system. "
            "Please double-check the order number or contact support if you need help."
        )

    say(text=reply_text, thread_ts=thread_ts)
    logger.info(f"Replied to order #{order_id} inquiry from user {user_id}")


# Acknowledge all other non-order messages quietly so Bolt doesn't log "Unhandled request" hints
@app.event("message")
def ignore_other_messages(body, logger):
    pass

if __name__ == "__main__":
    print("🔎 Keyword listener is running! Press Ctrl+C to stop.")
    handler = SocketModeHandler(
        app=app,
        app_token=os.environ["SLACK_APP_TOKEN"],
        ping_interval=30,
        concurrency=1
    )
    handler.start()
    handler = SocketModeHandler(app=app, app_token=os.environ["SLACK_APP_TOKEN"])
    handler.client = socket_client

    for attempt in range(1, 4):
        try:
            handler.start()
            break
        except Exception as conn_err:
            print(f"Connection attempt {attempt}/3 timed out ({type(conn_err).__name__}); retrying in 3s...")
            time.sleep(3)
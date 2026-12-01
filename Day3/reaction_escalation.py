import os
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

ESCALATIONS_CHANNEL_NAME = "escalations"
ESCALATIONS_CHANNEL_ID = None
ESCALATED_MESSAGES = set()


def get_channel_id_by_name(client, channel_name):
    cursor = None
    while True:
        response = client.conversations_list(
            types="public_channel,private_channel",
            cursor=cursor
        )
        for ch in response["channels"]:
            if ch["name"] == channel_name:
                return ch["id"]
        cursor = response.get("response_metadata", {}).get("next_cursor")
        if not cursor:
            break
    return None


@app.event("reaction_added")
def handle_reaction_escalation(event, client, context, logger):
    if event.get("reaction") != "rotating_light":
        return

    if context.get("retry_num"):
        logger.info("Ignoring Slack retry event to prevent duplicate escalation.")
        return

    item = event.get("item", {})
    if item.get("type") != "message":
        return

    source_channel = item.get("channel")
    message_ts = item.get("ts")
    reporter_id = event.get("user")
    original_author_id = event.get("item_user")

    escalation_key = (source_channel, message_ts)
    if escalation_key in ESCALATED_MESSAGES:
        logger.info(f"Message {escalation_key} already escalated; skipping duplicate.")
        return
    ESCALATED_MESSAGES.add(escalation_key)

    global ESCALATIONS_CHANNEL_ID
    if not ESCALATIONS_CHANNEL_ID:
        ESCALATIONS_CHANNEL_ID = get_channel_id_by_name(client, ESCALATIONS_CHANNEL_NAME)

    if not ESCALATIONS_CHANNEL_ID:
        ESCALATED_MESSAGES.discard(escalation_key)
        logger.error(f"Could not find #{ESCALATIONS_CHANNEL_NAME} channel.")
        return

    try:
        permalink_resp = client.chat_getPermalink(
            channel=source_channel,
            message_ts=message_ts
        )
        permalink = permalink_resp["permalink"]

        author_mention = f"<@{original_author_id}>" if original_author_id else "Unknown author"

        alert_text = (
            f"🚨 *New Escalation Raised!*\n"
            f"• *Reported by:* <@{reporter_id}>\n"
            f"• *Original author:* {author_mention}\n"
            f"• *Source channel:* <#{source_channel}>\n"
            f"• *Message link:* <{permalink}|View Original Message>"
        )

        client.chat_postMessage(
            channel=ESCALATIONS_CHANNEL_ID,
            text=alert_text
        )
        logger.info(f"Escalated message {message_ts} from {source_channel} to #{ESCALATIONS_CHANNEL_NAME}")

    except Exception as e:
        ESCALATED_MESSAGES.discard(escalation_key)
        logger.error(f"Failed to escalate message {message_ts}: {e}")

if __name__ == "__main__":
    handler = SocketModeHandler(
        app=app,
        app_token=os.environ["SLACK_APP_TOKEN"],
        ping_interval=30,
        concurrency=1
    )
    print("🚨 Reaction escalation listener is running! Press Ctrl+C to stop.")
    handler.start()
    handler = SocketModeHandler(app=app, app_token=os.environ["SLACK_APP_TOKEN"])
    handler.client = socket_client
    print("🚨 Reaction escalation listener is running! Press Ctrl+C to stop.")
    handler.start()
import os
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

load_dotenv()

app = App(token=os.environ.get("SLACK_BOT_TOKEN"))

# Cache the #new-joiners channel ID at startup
TARGET_CHANNEL_NAME = "new-joiners"
TARGET_CHANNEL_ID = None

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

@app.event("member_joined_channel")
def handle_member_joined(event, client, logger):
    global TARGET_CHANNEL_ID
    if not TARGET_CHANNEL_ID:
        TARGET_CHANNEL_ID = get_channel_id_by_name(client, TARGET_CHANNEL_NAME)

    channel_id = event.get("channel")
    user_id = event.get("user")

    # Only trigger for #new-joiners
    if channel_id != TARGET_CHANNEL_ID:
        return

    # Prevent the bot from DMing itself if it joins
    bot_user_id = client.auth_test()["user_id"]
    if user_id == bot_user_id:
        return

    checklist = (
        f"👋 Welcome to *#{TARGET_CHANNEL_NAME}*, <@{user_id}>! Here is your onboarding checklist:\n"
        "• ✅ Set up your Slack profile photo and display name\n"
        "• 📖 Read the pinned workspace guidelines\n"
        "• 💬 Introduce yourself in `#new-joiners`\n"
        "• 🛠️ Join `#escalations` for urgent issue tracking"
    )

    try:
        # Open a DM channel with the user and send the checklist
        dm = client.conversations_open(users=[user_id])
        dm_channel_id = dm["channel"]["id"]
        client.chat_postMessage(channel=dm_channel_id, text=checklist)
        logger.info(f"Sent onboarding DM to {user_id}")
    except Exception as e:
        logger.error(f"Failed to send DM to {user_id}: {e}")

if __name__ == "__main__":
    handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
    print("⚡ Welcome bot is running! Press Ctrl+C to stop.")
    handler.start()
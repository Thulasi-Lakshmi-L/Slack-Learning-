
import os
import logging

from dotenv import load_dotenv
from slack_bolt import App, Assistant
from slack_bolt.adapter.socket_mode import SocketModeHandler

from mock_claude import generate_response
from conversation_memory import get_history, add_message
from thread_summarizer import summarize_thread


# ==================================================
# 1. INITIAL SETUP
# ==================================================

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s:%(name)s:%(message)s"
)

logger = logging.getLogger(__name__)

bot_token = os.getenv("SLACK_BOT_TOKEN")
app_token = os.getenv("SLACK_APP_TOKEN")

if not bot_token or not app_token:
    raise ValueError(
        "Slack tokens are missing. Check your .env file."
    )

app = App(token=bot_token)
assistant = Assistant()


# ==================================================
# 2. SUGGESTED PROMPTS
# ==================================================

SUGGESTED_PROMPTS = [
    {
        "title": "Summarise Marketing Campaign",
        "message": (
            "Summarise the marketing campaign "
            "and identify its main objectives."
        )
    },
    {
        "title": "Analyse Customer Engagement",
        "message": (
            "Explain how to analyse customer "
            "engagement and improve conversions."
        )
    },
    {
        "title": "Identify Team Action Items",
        "message": (
            "Identify important decisions, "
            "action items and responsibilities."
        )
    }
]


# ==================================================
# 3. HANDLE ASSISTANT THREAD START
# ==================================================

@assistant.thread_started
def start_assistant(say, set_suggested_prompts, logger):

    logger.info("New Assistant thread started.")

    try:
        say(
            text=(
                "Hello! Welcome to MakeSense AI Assistant.\n"
                "I can now use our conversation history "
                "to provide context-aware responses."
            )
        )

        set_suggested_prompts(
            title="Try these suggested prompts:",
            prompts=SUGGESTED_PROMPTS
        )

        logger.info("Assistant thread initialized.")

    except Exception:
        logger.exception(
            "Failed to initialize Assistant thread."
        )


# ==================================================
# 4. HANDLE CONTEXT CHANGES
# ==================================================

@assistant.thread_context_changed
def handle_context_changed(event, logger):

    logger.info(
        "Assistant context changed: %s",
        event
    )


# ==================================================
# 5. HANDLE USER MESSAGES
# ==================================================

@assistant.user_message
def handle_user_message(
    payload,
    say,
    set_status,
    logger
):

    try:
        user_question = payload.get(
            "text", ""
        ).strip()

        if not user_question:
            say(text="Please enter a question.")
            return

        channel_id = payload.get(
            "channel", "unknown-channel"
        )

        user_id = payload.get(
            "user", "unknown-user"
        )

        thread_id = (
            payload.get("thread_ts")
            or payload.get("ts")
            or user_id
        )

        conversation_id = f"{channel_id}:{thread_id}"

        logger.info(
            "Received message from user: %s",
            user_id
        )

        history = get_history(conversation_id)

        logger.info(
            "Retrieved %d previous messages.",
            len(history)
        )

        set_status(
            status="thinking...",
            loading_messages=[
                "Checking conversation history...",
                "Understanding your question...",
                "Generating a context-aware response..."
            ]
        )

        add_message(
            conversation_id,
            "user",
            user_question
        )

        ai_response = generate_response(
            user_question,
            history
        )

        add_message(
            conversation_id,
            "assistant",
            ai_response
        )

        say(text=ai_response)

        logger.info(
            "Context-aware response sent successfully."
        )

    except Exception:
        logger.exception(
            "Conversation processing failed."
        )

        say(
            text=(
                "Sorry, something went wrong "
                "while processing your conversation."
            )
        )


# ==================================================
# 6. HANDLE APP HOME EVENT
# ==================================================

@app.event("app_home_opened")
def handle_app_home_opened(body, logger):

    logger.info(
        "MakeSense AI Assistant Home opened."
    )


# ==================================================
# 7. HANDLE SUMMARIZE THREAD SHORTCUT
# ==================================================

@app.shortcut("summarize_thread")
def handle_summarize_thread(
    ack,
    body,
    client,
    logger
):

    # Acknowledge the shortcut immediately.
    ack()

    try:
        # Get channel and selected message.
        channel_id = body["channel"]["id"]
        message = body["message"]

        # Find the parent thread timestamp.
        thread_ts = (
            message.get("thread_ts")
            or message.get("ts")
        )

        logger.info(
            "Summarizing Slack thread: %s",
            thread_ts
        )

        # Fetch the first page of messages.
        response = client.conversations_replies(
            channel=channel_id,
            ts=thread_ts,
            limit=100
        )

        messages = list(
            response.get("messages", [])
        )

        # Handle pagination.
        cursor = response.get(
            "response_metadata", {}
        ).get("next_cursor")

        while cursor:

            response = client.conversations_replies(
                channel=channel_id,
                ts=thread_ts,
                limit=100,
                cursor=cursor
            )

            messages.extend(
                response.get("messages", [])
            )

            cursor = response.get(
                "response_metadata", {}
            ).get("next_cursor")

        logger.info(
            "Retrieved %d thread messages.",
            len(messages)
        )

        # --------------------------------------------------
        # Resolve Slack user IDs into display names.
        # --------------------------------------------------

        user_names = {}

        for message in messages:

            user_id = message.get("user")

            if user_id and user_id not in user_names:

                try:
                    user_response = client.users_info(
                        user=user_id
                    )

                    slack_user = user_response["user"]

                    profile = slack_user.get(
                        "profile", {}
                    )

                    display_name = (
                        profile.get("display_name")
                        or profile.get("real_name")
                        or slack_user.get("real_name")
                        or slack_user.get("name")
                        or user_id
                    )

                    user_names[user_id] = display_name

                except Exception:
                    logger.exception(
                        "Could not retrieve name for user %s",
                        user_id
                    )

                    user_names[user_id] = user_id

        # Attach display names to messages.
        for message in messages:

            user_id = message.get("user")

            message["user_name"] = user_names.get(
                user_id, "Unknown user"
            )

        # --------------------------------------------------
        # Generate the thread summary.
        # --------------------------------------------------

        summary = summarize_thread(messages)

        # --------------------------------------------------
        # Post summary in the original Slack thread.
        # --------------------------------------------------

        client.chat_postMessage(
            channel=channel_id,
            thread_ts=thread_ts,
            text=summary
        )

        logger.info(
            "Thread summary posted successfully."
        )

    except Exception:

        logger.exception(
            "Failed to summarize Slack thread."
        )


# ==================================================
# 8. REGISTER ASSISTANT
# ==================================================

app.use(assistant)


# ==================================================
# 9. START APPLICATION
# ==================================================

if __name__ == "__main__":

    logger.info(
        "Starting MakeSense AI Assistant..."
    )

    SocketModeHandler(
        app,
        app_token
    ).start()

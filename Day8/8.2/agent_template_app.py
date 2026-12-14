
import os
import logging

from dotenv import load_dotenv
from slack_bolt import App, Assistant
from slack_bolt.adapter.socket_mode import SocketModeHandler

from mock_claude import generate_response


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
def start_assistant(
    say,
    set_suggested_prompts,
    logger
):

    logger.info("New Assistant thread started.")

    try:
        say(
            text=(
                "Hello! Welcome to MakeSense AI Assistant. "
                "I am ready to help you."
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

        logger.info(
            "Received user question: %s",
            user_question
        )

        # Show processing status
        set_status(
            status="thinking...",
            loading_messages=[
                "Understanding your question...",
                "Generating a response...",
                "Preparing your answer..."
            ]
        )

        # Call our local Mock Claude module
        ai_response = generate_response(
            user_question
        )

        # Send generated response to Slack
        say(text=ai_response)

        logger.info(
            "Mock Claude response sent successfully."
        )

    except Exception:
        logger.exception(
            "AI response generation failed."
        )

        say(
            text=(
                "Sorry, I encountered an error "
                "while processing your question."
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
# 7. REGISTER ASSISTANT
# ==================================================

app.use(assistant)


# ==================================================
# 8. START APPLICATION
# ==================================================

if __name__ == "__main__":

    logger.info(
        "Starting MakeSense Slack AI Assistant..."
    )

    SocketModeHandler(
        app,
        app_token
    ).start()

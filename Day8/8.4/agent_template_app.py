import os
import logging
from pathlib import Path

from dotenv import load_dotenv
from slack_bolt import App, Assistant
from slack_bolt.adapter.socket_mode import SocketModeHandler

from knowledge_retriever import answer_question


# ==========================================
# 1. INITIAL SETUP
# ==========================================

# Load the .env file from the parent Day8 folder
BASE_DIR = Path(__file__).resolve().parent
DAY8_DIR = BASE_DIR.parent

load_dotenv(DAY8_DIR / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

bot_token = os.getenv("SLACK_BOT_TOKEN")
app_token = os.getenv("SLACK_APP_TOKEN")

if not bot_token or not app_token:
    raise ValueError(
        "Slack tokens are missing. Check the Day8 .env file."
    )


# ==========================================
# 2. CREATE SLACK APP
# ==========================================

app = App(token=bot_token)

assistant = Assistant()


# ==========================================
# 3. ASSISTANT THREAD STARTED
# ==========================================

@assistant.thread_started
def handle_thread_started(
    say,
    set_suggested_prompts,
    logger
):
    logger.info("Knowledge Assistant thread started.")

    set_suggested_prompts(
        prompts=[
            {
                "title": "Check eligibility",
                "message": "Who is eligible for the energy rebate?"
            },
            {
                "title": "Required documents",
                "message": "What documents are required to apply?"
            },
            {
                "title": "Rebate amount",
                "message": "What is the maximum rebate amount?"
            }
        ]
    )

    say(
        "Hello! I am the Energy Rebate Navigator. "
        "Ask me questions about eligibility, application steps, "
        "required documents and rebate details."
    )


# ==========================================
# 4. HANDLE USER QUESTIONS
# ==========================================

@assistant.user_message
def handle_user_message(
    payload,
    say,
    set_status,
    logger
):
    question = payload.get("text", "").strip()

    if not question:
        say("Please enter a question.")
        return

    logger.info("Received a knowledge question.")

    try:
        set_status("Searching knowledge documents...")

        # Retrieve grounded answer from Markdown files
        response = answer_question(question)

        # Send the answer to Slack
        say(response)

        logger.info("Knowledge response sent successfully.")

    except Exception:
        logger.exception("Knowledge retrieval failed.")

        say(
            "Sorry, I couldn't retrieve the information. "
            "Please try again."
        )


# ==========================================
# 5. REGISTER ASSISTANT
# ==========================================

app.use(assistant)


# ==========================================
# 6. START SLACK APP
# ==========================================

if __name__ == "__main__":

    logger.info("Starting Energy Rebate Navigator...")

    handler = SocketModeHandler(app, app_token)

    handler.start()
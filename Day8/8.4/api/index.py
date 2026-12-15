
import os
import sys
import logging
from pathlib import Path

from slack_bolt import App, Assistant
from slack_bolt.adapter.wsgi import SlackRequestHandler

# Add the project root to Python's import path
PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from knowledge_retriever import answer_question

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Read credentials from Vercel environment variables
bot_token = os.environ["SLACK_BOT_TOKEN"]
signing_secret = os.environ["SLACK_SIGNING_SECRET"]

# Create Slack Bolt app for HTTP Events API
bolt_app = App(
    token=bot_token,
    signing_secret=signing_secret,
    process_before_response=True
)

assistant = Assistant()


@assistant.thread_started
def handle_thread_started(say, set_suggested_prompts, logger):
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
        "Ask me about eligibility, application steps, "
        "required documents and rebate details."
    )


@assistant.user_message
def handle_user_message(payload, say, set_status, logger):
    question = payload.get("text", "").strip()

    if not question:
        say("Please enter a question.")
        return

    try:
        set_status("Searching knowledge documents...")
        response = answer_question(question)
        say(response)

    except Exception:
        logger.exception("Knowledge retrieval failed.")
        say("Sorry, I couldn't retrieve the information. Please try again.")


bolt_app.use(assistant)

# Expose the WSGI application to Vercel
app = SlackRequestHandler(bolt_app)

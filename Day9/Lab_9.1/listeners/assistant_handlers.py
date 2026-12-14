
import logging

from knowledge_retriever import answer_question

logger = logging.getLogger(__name__)


# ==========================================
# HANDLER 1: ASSISTANT THREAD STARTED
# ==========================================

def handle_thread_started(say, set_suggested_prompts):
    """Welcome the user and display suggested questions."""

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
        "Ask me about eligibility, application steps and rebate details."
    )


# ==========================================
# HANDLER 2: ASSISTANT USER MESSAGE
# ==========================================

def handle_user_message(payload, say, set_status):
    """Process a user's question using the knowledge base."""

    question = payload.get("text", "").strip()

    if not question:
        say("Please enter a question.")
        return

    set_status("Searching knowledge documents...")

    try:
        response = answer_question(question)
        say(response)

    except Exception:
        logger.exception("Knowledge retrieval failed.")
        say("Sorry, I couldn't retrieve the information. Please try again.")


# ==========================================
# HANDLER 3: APP MENTION
# ==========================================

def handle_app_mention(event, client):
    """Respond when someone mentions the Slack bot."""

    channel_id = event.get("channel")
    text = event.get("text", "").strip()

    if not channel_id:
        logger.warning("App mention has no channel ID.")
        return

    if not text:
        text = "Hello"

    client.chat_postMessage(
        channel=channel_id,
        text="Hello! I am the Energy Rebate Navigator. "
             "You can ask me questions about the rebate program."
    )


import logging

logger = logging.getLogger(__name__)

# Stores conversations while the Python application is running.
# Each conversation has its own list of messages.
_conversations = {}

# Keep a maximum of 20 messages per conversation.
MAX_MESSAGES = 20


def get_history(conversation_id):
    """Return the conversation history for one Slack thread."""

    return _conversations.get(conversation_id, []).copy()


def add_message(conversation_id, role, content):
    """Add a user or assistant message to the conversation."""

    if conversation_id not in _conversations:
        _conversations[conversation_id] = []

    _conversations[conversation_id].append({
        "role": role,
        "content": content
    })

    # Remove older messages when the history exceeds the limit.
    _conversations[conversation_id] = (
        _conversations[conversation_id][-MAX_MESSAGES:]
    )

    logger.info(
        "Conversation %s now contains %d messages.",
        conversation_id,
        len(_conversations[conversation_id])
    )


def clear_history(conversation_id):
    """Clear the history of one conversation."""

    _conversations.pop(conversation_id, None)
    logger.info("Conversation history cleared: %s", conversation_id)

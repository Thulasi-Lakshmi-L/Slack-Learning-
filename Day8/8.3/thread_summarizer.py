
import logging

logger = logging.getLogger(__name__)


def summarize_thread(messages):
    """Summarize Slack messages and identify possible action items."""

    if not messages:
        return "There are no messages to summarize."

    message_texts = []

    action_keywords = [
        "i will",
        "we will",
        "please",
        "need to",
        "must",
        "assigned to",
        "follow up",
        "follow-up",
        "deadline",
        "action item",
        "responsible for",
        "i'll",
        "we'll",
        "should"
    ]

    action_items = []

    for message in messages:
        content = message.get("text", "").strip()

        if not content:
            continue

        # Use the display name if available.
        user_name = (
            message.get("user_name")
            or message.get("user", "Unknown user")
        )

        formatted_message = f"{user_name}: {content}"
        message_texts.append(formatted_message)

        lower_content = content.lower()

        # Identify possible tasks.
        if any(keyword in lower_content for keyword in action_keywords):
            action_items.append(formatted_message)

    if not message_texts:
        return "No readable messages were found."

    summary = (
        "*Thread Summary*\n\n"
        f"*Total messages:* {len(message_texts)}\n\n"
        "*Discussion Highlights:*\n"
    )

    for message in message_texts[:5]:
        summary += f"• {message}\n"

    summary += "\n*Possible Action Items:*\n"

    if action_items:
        for item in action_items:
            summary += f"• {item}\n"
    else:
        summary += "• No clear action items identified.\n"

    logger.info(
        "Thread summarized. Messages: %d, Action items: %d",
        len(message_texts),
        len(action_items)
    )

    return summary

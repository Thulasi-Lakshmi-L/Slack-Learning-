
import logging

logger = logging.getLogger(__name__)


def generate_response(user_question):
    """
    Simulates an AI assistant response locally.
    No external API or API key is required.
    """

    question = user_question.strip()
    if not question:
        return "Please enter a question so I can help you."

    logger.info("Mock Claude is processing the question.")

    text = question.lower()

    # Marketing campaign questions
    if any(word in text for word in [
        "campaign", "marketing", "promotion"
    ]):
        return (
            "Here is a marketing campaign analysis:\n\n"
            "1. Objective: Increase brand awareness and attract "
            "potential customers.\n"
            "2. Target audience: Identify customers who are most "
            "likely to be interested in the product or service.\n"
            "3. Channels: Use email, social media and digital "
            "advertising to reach the audience.\n"
            "4. Measurement: Track impressions, engagement, "
            "clicks, leads and conversions.\n"
            "5. Improvement: Compare campaign results and "
            "optimise the channels that perform best.\n\n"
            "Note: This is a simulated analysis, not an analysis "
            "of actual campaign data."
        )

    # Customer engagement questions
    elif any(word in text for word in [
        "customer", "engagement", "conversion", "audience"
    ]):
        return (
            "Here are some ways to analyse customer engagement:\n\n"
            "1. Track customer interactions such as clicks, "
            "website visits and email opens.\n"
            "2. Identify which content receives the most attention.\n"
            "3. Monitor conversion rates to understand how many "
            "customers take the desired action.\n"
            "4. Segment customers based on their behaviour.\n"
            "5. Improve communication using relevant and "
            "personalised content.\n\n"
            "The goal is to understand customer interests and "
            "improve the overall customer experience."
        )

    # Team action items
    elif any(word in text for word in [
        "team", "action item", "responsibility",
        "meeting", "task"
    ]):
        return (
            "Here is a suggested team action-item structure:\n\n"
            "1. Identify the task or decision.\n"
            "2. Assign an owner responsible for completing it.\n"
            "3. Set a clear deadline.\n"
            "4. Define the expected outcome.\n"
            "5. Review progress regularly.\n\n"
            "Example:\n"
            "Task: Prepare the campaign report\n"
            "Owner: Marketing team\n"
            "Deadline: Friday\n"
            "Expected outcome: Completed campaign performance report.\n\n"
            "Note: This is an example, not information extracted "
            "from an actual meeting."
        )

    # Greetings
    elif any(word in text for word in [
        "hello", "hi", "hey"
    ]):
        return (
            "Hello! Welcome to MakeSense AI Assistant.\n\n"
            "I can help you with:\n"
            "• Marketing campaign analysis\n"
            "• Customer engagement ideas\n"
            "• Team action items\n"
            "• General business questions\n\n"
            "What would you like help with today?"
        )

    # General fallback
    else:
        return (
            "I received your question:\n"
            f"{question}\n\n"
            "Here is a suggested approach:\n"
            "1. Identify the main problem or objective.\n"
            "2. Collect the relevant information.\n"
            "3. Evaluate possible solutions.\n"
            "4. Choose an appropriate action.\n"
            "5. Review the result and improve if necessary.\n\n"
            "This is a locally generated mock response. "
            "It is not a response from the actual Claude model."
        )

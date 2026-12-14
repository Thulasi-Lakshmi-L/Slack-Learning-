
import logging

logger = logging.getLogger(__name__)


def generate_response(user_question, conversation_history=None):
    """
    Generate a simulated AI response using the current
    question and previous conversation history.
    """

    question = user_question.strip()
    history = conversation_history or []

    if not question:
        return "Please enter a question so I can help you."

    logger.info(
        "Generating context-aware mock response."
    )

    # Collect previous user messages.
    previous_user_messages = [
        message["content"]
        for message in history
        if message["role"] == "user"
    ]

    # Collect previous assistant messages.
    previous_assistant_messages = [
        message["content"]
        for message in history
        if message["role"] == "assistant"
    ]

    previous_context = " ".join(
        previous_user_messages
    ).lower()

    text = question.lower()

    # --------------------------------------------------
    # 1. GREETINGS
    # --------------------------------------------------

    if text in ["hi", "hello", "hey", "good morning", "good afternoon"]:
        return (
            "Hello! Welcome back to MakeSense AI Assistant.\n\n"
            f"We have exchanged {len(history)} previous messages "
            "in this conversation.\n"
            "How can I help you?"
        )

    # --------------------------------------------------
    # 2. QUESTIONS ABOUT PREVIOUS CONVERSATION
    # --------------------------------------------------

    if any(phrase in text for phrase in [
        "what did i tell you",
        "what did i say",
        "what was my first message",
        "what business did i mention"
    ]):
        if previous_user_messages:
            return (
                "Here is what you previously told me:\n\n"
                + "\n".join(
                    f"• {message}"
                    for message in previous_user_messages
                )
            )

        return "I don't have any earlier messages in this conversation."

    # --------------------------------------------------
    # 3. FOLLOW-UP QUESTIONS ABOUT TARGET AUDIENCE
    # --------------------------------------------------

    if "target audience" in text or "target customers" in text:

        if "jewellery" in previous_context or "jewelry" in previous_context:
            return (
                "Based on your earlier message about your jewellery "
                "business, your potential target audience could include:\n\n"
                "1. People interested in fashion and accessories.\n"
                "2. Customers shopping for wedding jewellery.\n"
                "3. People looking for gifts for special occasions.\n"
                "4. Customers interested in traditional jewellery.\n\n"
                "You can refine this audience using age groups, "
                "interests, location and purchasing behaviour."
            )

        if previous_user_messages:
            return (
                "I can help identify your target audience. "
                "Based on our conversation, please tell me more "
                "about the product or business you want to promote."
            )

        return (
            "To identify your target audience, first tell me "
            "what product or business you are promoting."
        )

    # --------------------------------------------------
    # 4. MARKETING CAMPAIGN
    # --------------------------------------------------

    if any(word in text for word in [
    "campaign",
    "marketing",
    "promotion",
    "promote",
    "jewellery",
    "jewelry",
    "business"
]):
        return (
            "Here is a marketing campaign analysis:\n\n"
            "1. Objective: Increase brand awareness and attract "
            "potential customers.\n"
            "2. Target audience: Identify customers most likely "
            "to be interested in your product.\n"
            "3. Channels: Use email, social media and digital ads.\n"
            "4. Measurement: Track impressions, engagement, clicks "
            "and conversions.\n"
            "5. Improvement: Review results and optimise campaigns."
        )

    # --------------------------------------------------
    # 5. CUSTOMER ENGAGEMENT
    # --------------------------------------------------

    if any(word in text for word in [
        "customer", "engagement", "conversion"
    ]):
        return (
            "Here are ways to improve customer engagement:\n\n"
            "1. Understand customer interests.\n"
            "2. Provide relevant and personalised content.\n"
            "3. Track customer interactions.\n"
            "4. Segment customers based on their behaviour.\n"
            "5. Monitor conversions and improve communication."
        )

    # --------------------------------------------------
    # 6. TEAM ACTION ITEMS
    # --------------------------------------------------

    if any(word in text for word in [
        "team", "action item", "responsibility",
        "meeting", "task"
    ]):
        return (
            "Here is a suggested team action-item structure:\n\n"
            "1. Identify the task.\n"
            "2. Assign an owner.\n"
            "3. Set a deadline.\n"
            "4. Define the expected result.\n"
            "5. Review progress."
        )

    # --------------------------------------------------
    # 7. FOLLOW-UP QUESTIONS
    # --------------------------------------------------

    if any(phrase in text for phrase in [
        "tell me more",
        "explain more",
        "explain that",
        "give me more details",
        "why is that",
        "continue"
    ]):
        if previous_assistant_messages:
            last_answer = previous_assistant_messages[-1]

            return (
                "Let's explore the previous answer in more detail.\n\n"
                f"Previously, we discussed:\n{last_answer}\n\n"
                "A useful next step is to break this topic into "
                "smaller actions, identify the information needed, "
                "and measure the results."
            )

        return "Please tell me which topic you would like me to explain."

    # --------------------------------------------------
    # 8. GENERAL RESPONSE WITH CONTEXT
    # --------------------------------------------------

    if previous_user_messages:
        return (
            "I can use our earlier conversation as context.\n\n"
            f"Your current question: {question}\n\n"
            f"Earlier, you mentioned: "
            f"{previous_user_messages[-1]}\n\n"
            "Let's use that information to work through your "
            "question step by step."
        )

    return (
        f"I received your question: {question}\n\n"
        "Here is a suggested approach:\n"
        "1. Identify the objective.\n"
        "2. Collect relevant information.\n"
        "3. Evaluate possible solutions.\n"
        "4. Choose an appropriate action.\n"
        "5. Review the results.\n\n"
        "This is a locally generated mock response, "
        "not a response from the actual Claude model."
    )

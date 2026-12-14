
from unittest.mock import Mock, patch

from listeners.assistant_handlers import (
    handle_app_mention,
    handle_thread_started,
    handle_user_message,
)

# ==========================================
# TEST 1: THREAD STARTED
# ==========================================

def test_handle_thread_started():

    say = Mock()
    set_suggested_prompts = Mock()

    handle_thread_started(
        say,
        set_suggested_prompts
    )

    say.assert_called_once()

    set_suggested_prompts.assert_called_once()

    prompts = set_suggested_prompts.call_args.kwargs["prompts"]

    assert len(prompts) == 3
    assert prompts[0]["title"] == "Check eligibility"


# ==========================================
# TEST 2: USER MESSAGE
# ==========================================

@patch("listeners.assistant_handlers.answer_question")
def test_handle_user_message(mock_answer_question):

    mock_answer_question.return_value = (
        "The maximum rebate is Rs. 50,000."
    )

    payload = {
        "text": "What is the maximum rebate?"
    }

    say = Mock()
    set_status = Mock()

    handle_user_message(
        payload,
        say,
        set_status
    )

    mock_answer_question.assert_called_once_with(
        "What is the maximum rebate?"
    )

    set_status.assert_called_once_with(
        "Searching knowledge documents..."
    )

    say.assert_called_once_with(
        "The maximum rebate is Rs. 50,000."
    )


# ==========================================
# TEST 3: EMPTY USER MESSAGE
# ==========================================

def test_handle_empty_user_message():

    payload = {"text": ""}

    say = Mock()
    set_status = Mock()

    handle_user_message(
        payload,
        say,
        set_status
    )

    say.assert_called_once_with(
        "Please enter a question."
    )

    set_status.assert_not_called()


# ==========================================
# TEST 4: KNOWLEDGE RETRIEVAL ERROR
# ==========================================

@patch("listeners.assistant_handlers.answer_question")
def test_handle_user_message_error(mock_answer_question):

    mock_answer_question.side_effect = Exception(
        "Knowledge base unavailable"
    )

    payload = {"text": "Tell me about eligibility"}

    say = Mock()
    set_status = Mock()

    handle_user_message(
        payload,
        say,
        set_status
    )

    say.assert_called_once_with(
        "Sorry, I couldn't retrieve the information. Please try again."
    )


# ==========================================
# TEST 5: APP MENTION
# ==========================================

def test_handle_app_mention():

    client = Mock()

    event = {
        "channel": "C123456",
        "text": "<@BOT123> Hello"
    }

    handle_app_mention(event, client)

    client.chat_postMessage.assert_called_once()

    call_args = client.chat_postMessage.call_args.kwargs

    assert call_args["channel"] == "C123456"
    assert "Energy Rebate Navigator" in call_args["text"]


# ==========================================
# TEST 6: APP MENTION WITHOUT CHANNEL
# ==========================================

def test_handle_app_mention_without_channel():

    client = Mock()

    event = {"text": "Hello"}

    handle_app_mention(event, client)

    client.chat_postMessage.assert_not_called()

def test_handle_app_mention_without_text():

    client = Mock()

    event = {
        "channel": "C123456",
        "text": ""
    }

    handle_app_mention(event, client)

    client.chat_postMessage.assert_called_once()

    call_args = client.chat_postMessage.call_args.kwargs

    assert call_args["channel"] == "C123456"
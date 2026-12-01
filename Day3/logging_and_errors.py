import json
import logging
import os
import re
import time
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk.socket_mode.builtin import SocketModeClient
from slack_sdk.web import WebClient

load_dotenv()


# 1. Redaction filter to scrub any Slack tokens (xoxb-, xapp-, xoxp-) from logs
class TokenRedactionFilter(logging.Filter):
    TOKEN_PATTERN = re.compile(r"xox[a-zA-Z]-[A-Za-z0-9-]+")

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self.TOKEN_PATTERN.sub("[REDACTED_TOKEN]", record.msg)
        if record.args:
            record.args = tuple(
                self.TOKEN_PATTERN.sub("[REDACTED_TOKEN]", arg) if isinstance(arg, str) else arg
                for arg in record.args
            )
        return True


# 2. Structured JSON formatter (logs metadata only—never raw message text)
class StructuredJsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
        }
        if record.exc_info:
            log_entry["exception_type"] = record.exc_info[0].__name__
            log_entry["exception_detail"] = self.formatException(record.exc_info).splitlines()[-1]
        return json.dumps(log_entry)


def setup_logger() -> logging.Logger:
    logger = logging.getLogger("academybot.day3")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        console_handler = logging.StreamHandler()
        file_handler = logging.FileHandler("app.log", encoding="utf-8")

        formatter = StructuredJsonFormatter()
        redactor = TokenRedactionFilter()

        for handler in (console_handler, file_handler):
            handler.setFormatter(formatter)
            handler.addFilter(redactor)
            logger.addHandler(handler)

    return logger


app_logger = setup_logger()

custom_client = WebClient(token=os.environ.get("SLACK_BOT_TOKEN"), timeout=30)

app = App(
    client=custom_client,
    logger=app_logger,
    token_verification_enabled=False
)


# 3. Deliberate error trigger for Lab 3.4 verification
@app.message(re.compile(r"^!trigger-error$", re.IGNORECASE))
def trigger_deliberate_error(message, logger):
    # Log only safe metadata (channel ID, user ID, message ts) — NEVER message["text"] or tokens
    logger.info(
        f"Received error-test command | channel={message.get('channel')} "
        f"user={message.get('user')} ts={message.get('ts')}"
    )
    # Deliberately raise an exception to invoke @app.error
    raise ValueError("Simulated processing failure during order lookup (no sensitive payload)")


# 4. Global Bolt error handler
@app.error
def global_error_handler(error, body, logger):
    event = body.get("event", {})
    # Log safe metadata only — explicitly omit event["text"] and any headers/tokens
    logger.error(
        f"Unhandled Bolt error | type={type(error).__name__} "
        f"event_type={event.get('type')} channel={event.get('channel')} "
        f"user={event.get('user')}",
        exc_info=error
    )


if __name__ == "__main__":
    app_logger.info("Starting academybot with structured logging and global error handler")
    handler = SocketModeHandler(
        app=app,
        app_token=os.environ["SLACK_APP_TOKEN"],
        ping_interval=30,
        concurrency=1
    )
    handler.start()
    handler = SocketModeHandler(app=app, app_token=os.environ["SLACK_APP_TOKEN"])
    handler.client = socket_client

    for attempt in range(1, 4):
        try:
            handler.start()
            break
        except Exception as conn_err:
            app_logger.warning(
                f"Connection attempt {attempt}/3 timed out ({type(conn_err).__name__}); retrying in 3s..."
            )
            time.sleep(3)
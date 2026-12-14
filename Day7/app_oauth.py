"""Stretch lab 7.4: multi-workspace Slack OAuth installation example.

Run this as a separate process from app.py. Configure the Slack OAuth redirect URL
as https://YOUR_PUBLIC_HOST/slack/oauth_redirect.
"""
import os
from dotenv import load_dotenv
from flask import Flask, request
from slack_bolt import App
from slack_bolt.adapter.flask import SlackRequestHandler
from slack_bolt.oauth.oauth_settings import OAuthSettings
from slack_sdk.oauth.installation_store import FileInstallationStore
from slack_sdk.oauth.state_store import FileOAuthStateStore

load_dotenv()

oauth_settings = OAuthSettings(
    client_id=os.environ["SLACK_CLIENT_ID"],
    client_secret=os.environ["SLACK_CLIENT_SECRET"],
    scopes=["commands", "chat:write"],
    installation_store=FileInstallationStore(base_dir="./data/installations"),
    state_store=FileOAuthStateStore(expiration_seconds=600, base_dir="./data/states"),
)

slack = App(
    signing_secret=os.environ["SLACK_SIGNING_SECRET"],
    installation_store=oauth_settings.installation_store,
    oauth_settings=oauth_settings,
)
handler = SlackRequestHandler(slack)
web = Flask(__name__)


@slack.command("/hello-install")
def hello(ack, respond, command):
    ack()
    respond(f"Installed successfully in workspace `{command.get('team_id', 'unknown')}`.")


@web.route("/slack/<path:path>", methods=["GET", "POST"])
@web.route("/slack", methods=["GET", "POST"])
def slack_routes(path=""):
    return handler.handle(request)


if __name__ == "__main__":
    web.run(host="0.0.0.0", port=int(os.getenv("PORT", "3000")), debug=False)

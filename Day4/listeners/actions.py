import os
import re
from slack_bolt import App


def _is_authorized_manager(user_id: str) -> bool:
    allowed = os.getenv("MANAGER_USER_IDS", "")
    manager_ids = {uid.strip() for uid in allowed.split(",") if uid.strip()}
    return user_id in manager_ids


def register_actions(app: App) -> None:
    @app.action(re.compile(r"^leave_(approve|reject)$"))
    def handle_leave_decision(ack, body, client, action):
        ack()
        actor_id = body["user"]["id"]

        if not _is_authorized_manager(actor_id):
            client.chat_postEphemeral(
                channel=body["channel"]["id"],
                user=actor_id,
                text="⛔ Authorization failed: Only designated managers can approve or reject leave requests.",
            )
            return

        decision = "Approved ✅" if action["action_id"] == "leave_approve" else "Rejected ❌"
        requester_id, details = action["value"].split("|", 1)

        # Update original card in #managers (removes buttons)
        client.chat_update(
            channel=body["channel"]["id"],
            ts=body["message"]["ts"],
            text=f"Leave request {decision}",
            blocks=[
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f"*Leave Request — {decision}*\n"
                            f"• *Requester:* <@{requester_id}>\n"
                            f"• *Details:* {details}\n"
                            f"• *Reviewed by:* <@{actor_id}>"
                        ),
                    },
                }
            ],
        )

        # DM the requester
        client.chat_postMessage(
            channel=requester_id,
            text=f"Your leave request (*{details}*) was *{decision}* by <@{actor_id}>.",
        )
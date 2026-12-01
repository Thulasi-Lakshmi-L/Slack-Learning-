from datetime import datetime, timezone
from slack_bolt import App
from services.task_service import TaskItem, TaskRepository

task_repo = TaskRepository("tasks.json")


def register_shortcuts(app: App) -> None:
    @app.shortcut("create_task_shortcut")
    def handle_create_task(ack, shortcut, client, respond):
        ack()
        channel_id = shortcut["channel"]["id"]
        message = shortcut["message"]
        message_ts = message["ts"]
        author_id = message.get("user", "unknown")
        text = message.get("text", "")

        permalink_res = client.chat_getPermalink(channel=channel_id, message_ts=message_ts)
        permalink = permalink_res.get("permalink", "")

        task = TaskItem(
            text=text,
            author_id=author_id,
            channel_id=channel_id,
            permalink=permalink,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        task_repo.add_task(task)

        respond(f"📌 Task saved to `tasks.json`! (<{permalink}|View original message>)")
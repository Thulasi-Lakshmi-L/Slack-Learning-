import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List


@dataclass
class TaskItem:
    text: str
    author_id: str
    channel_id: str
    permalink: str
    created_at: str


class TaskRepository:
    def __init__(self, filepath: str = "tasks.json") -> None:
        self.path = Path(filepath)
        if not self.path.exists():
            self.path.write_text("[]", encoding="utf-8")

    def add_task(self, task: TaskItem) -> None:
        raw = self.path.read_text(encoding="utf-8-sig").strip()
        tasks: List[dict] = json.loads(raw) if raw else []
        tasks.append(asdict(task))
        self.path.write_text(json.dumps(tasks, indent=2), encoding="utf-8")
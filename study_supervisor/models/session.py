from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

@dataclass
class StudySession:
    id: Optional[int] = None
    task_name: str = ""
    planned_seconds: int = 0
    actual_seconds: int = 0
    started_at: str = field(default_factory=lambda: datetime.now().isoformat())
    ended_at: Optional[str] = None
    status: str = "COMPLETED"  # COMPLETED, CANCELLED
    notes: str = ""

@dataclass
class DailySummary:
    date_str: str  # YYYY-MM-DD
    total_seconds: int = 0
    total_sessions: int = 0
    completed_sessions: int = 0
    sessions: list = field(default_factory=list)

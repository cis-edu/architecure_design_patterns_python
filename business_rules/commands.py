from dataclasses import dataclass, asdict
from datetime import datetime

from factories.records import create_log_row
from models.enums import Period


@dataclass
class LoggedSession:
    entry: dict
    calories: int
    week_total: int
    logs: list
    notices: list


@dataclass
class UndoneLog:
    removed: dict
    logs: list


class LogSessionCommand:

    def __init__(self, service, activity_type, minutes):
        self.service = service
        self.activity_type = activity_type
        self.minutes = minutes
        self.entry = None

    def execute(self, activities, logs, notices):
        calories = self.service.calculate_calories(
            self.activity_type,
            self.minutes,
            activities
        )

        if calories is None:
            return None

        now = datetime.now()

        self.entry = create_log_row(
            self.activity_type,
            self.minutes,
            now.strftime("%Y-%m-%dT%H:%M:%S")
        )

        entry_data = asdict(self.entry)
        logs.append(entry_data)

        window = self.service.resolve_period_window(Period.WEEK, now)

        week_total, matched = self.service.sum_burned_calories(
            activities,
            logs,
            window.start,
            window.end,
            announce_unknown=False
        )

        new_notices = self.service.build_notices(
            self.activity_type,
            self.minutes,
            calories,
            self.entry.logged_at,
            week_total
        )

        notices.extend(new_notices)

        return LoggedSession(
            entry=entry_data,
            calories=calories,
            week_total=week_total,
            logs=logs,
            notices=notices
        )


class UndoLogCommand:

    def __init__(self):
        self.removed = None

    def execute(self, logs):
        if len(logs) == 0:
            return None

        self.removed = logs.pop()

        return UndoneLog(
            removed=self.removed,
            logs=logs
        )
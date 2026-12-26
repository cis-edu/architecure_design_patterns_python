from datetime import datetime
from dataclasses import asdict

from models.enums import Period
from models.const import LIFESTYLE_ACTIVITY

from business_rules.strategies import (
    DayPeriodStrategy,
    WeekPeriodStrategy,
    MonthPeriodStrategy
)

from business_rules.commands import (
    LogSessionCommand,
    UndoLogCommand
)

from factories.records import (
    create_activity_logged,
    create_weekly_goal_reached
)


class BusinessRulesService:

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls):
        return cls()

    def __init__(self):
        if hasattr(self, "_period_strategies"):
            return

        self._period_strategies = {
            Period.DAY: DayPeriodStrategy(),
            Period.WEEK: WeekPeriodStrategy(),
            Period.MONTH: MonthPeriodStrategy()
        }

    def resolve_period_window(self, period, now=None):
        strategy = self._period_strategies.get(period)

        if strategy is None:
            return None

        moment = datetime.now() if now is None else now
        return strategy.window(moment)

    def scale_weekly_calories(self, period, total):
        strategy = self._period_strategies.get(period)

        if strategy is None:
            return None

        return strategy.weekly(total)

    def _per_hour(self, activity_type, activities):
        for activity in activities:
            if isinstance(activity, dict):
                name = activity["name"]
                calories = activity["calories_per_60_min"]
            else:
                name = activity.name
                calories = activity.calories_per_60_min

            if name == activity_type:
                return calories

        return None

    def sum_burned_calories(
        self,
        activities,
        logs,
        start,
        end,
        announce_unknown=True
    ):
        total = 0
        matched = []

        for log in logs:
            if isinstance(log, dict):
                logged_at = log["logged_at"]
                activity_type = log["type"]
                minutes = log["minutes"]
            else:
                logged_at = log.logged_at
                activity_type = log.type
                minutes = log.minutes

            when = datetime.strptime(
                logged_at,
                "%Y-%m-%dT%H:%M:%S"
            )

            if when < start or when > end:
                continue

            per_hour = self._per_hour(activity_type, activities)

            if per_hour is None:
                if announce_unknown:
                    print("skipping unknown activity", activity_type)
                continue

            burned = int(round(per_hour * float(minutes) / 60))
            total += burned

            matched.append({
                "type": activity_type,
                "minutes": minutes,
                "logged_at": logged_at,
                "calories": burned
            })

        return total, matched

    def choose_lifestyle(self, weekly, gender):
        level = "not active"

        for name in (
            "not active",
            "little activity",
            "moderate",
            "active",
            "very active"
        ):
            band = LIFESTYLE_ACTIVITY[name][gender]

            if weekly >= band["min_calories_per_week"]:
                level = name

        return level

    def calculate_calories(self, activity_type, minutes, activities):
        per_hour = self._per_hour(activity_type, activities)

        if per_hour is None:
            return None

        return int(round(per_hour * float(minutes) / 60))

    def build_notices(self, activity_type, minutes, calories, at, week_total):
        notices = []

        activity_notice = create_activity_logged(
            activity_type,
            minutes,
            calories,
            at
        )

        notices.append(asdict(activity_notice))

        if week_total >= 500:
            weekly_notice = create_weekly_goal_reached(
                week_total,
                500,
                at
            )

            notices.append(asdict(weekly_notice))

            print("weekly goal reached", week_total)

        return notices

    def log_session(self, activities, logs, notices, activity_type, minutes):
        command = LogSessionCommand(self, activity_type, minutes)
        return command.execute(activities, logs, notices)

    def undo_last(self, logs):
        command = UndoLogCommand()
        return command.execute(logs)

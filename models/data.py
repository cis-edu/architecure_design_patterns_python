from dataclasses import dataclass, asdict
from typing import Any
from models.enums import ActivityLevel, Gender, Period


# Request models

@dataclass
class LogRequest:
    type: str
    minutes: int | float


@dataclass
class ActivityRequest:
    name: str
    calories_per_60_min: int | float


@dataclass
class PeriodRequest:
    period: Period


@dataclass
class UserRequest:
    age: int | float
    gender: Gender
    weight_kg: int | float
    height_cm: int | float
    goal: str




@dataclass
class ActivityRecord:
    name: str
    calories_per_60_min: int | float


@dataclass
class LogRow:
    type: str
    minutes: int | float
    logged_at: str


@dataclass
class ActivityLogged:
    event: str
    type: str
    minutes: int | float
    calories: int
    at: str


@dataclass
class WeeklyGoalReached:
    event: str
    calories: int
    goal: int
    at: str


@dataclass
class UserRecord:
    age: int | float
    gender: Gender
    weight_kg: int | float
    height_cm: int | float
    goal: str



@dataclass
class LogResponse:
    type: str
    minutes: int | float
    calories: int
    logged_at: str
    weekly_calories: int
    weekly_goal: int
    goal_reached: bool


@dataclass
class ActivityResponse:
    name: str
    calories_per_60_min: int | float


@dataclass
class CaloriesLog:
    type: str
    minutes: int | float
    logged_at: str
    calories: int


@dataclass
class CaloriesResponse:
    period: Period
    window_from: str
    to: str
    total_calories: int
    count: int
    logs: list[CaloriesLog]

    def to_dict(self):
        result = asdict(self)
        result["from"] = result.pop("window_from")
        return result


@dataclass
class UserProfileResponse:
    age: int | float
    gender: Gender
    weight_kg: int | float
    height_cm: int | float
    goal: str


@dataclass
class TargetsResponse:
    period: Period
    calories_burned: int
    weekly_calories: int
    activity_level: ActivityLevel
    activity: str
    daily_targets: Any
    bmr: Any
    tdee: Any


@dataclass
class RequestStatsResponse:
    count: int
    last_path: str
    last_seconds: float


@dataclass
class ErrorResponse:
    error: str


@dataclass
class MacrosQuery:
    age: int | float
    gender: Gender
    weight_kg: int | float
    height_cm: int | float
    activity: str
    goal: str
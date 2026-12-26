from dataclasses import dataclass
from models.enums import Period


@dataclass
class LogRequest:
    type: str
    minutes: int


@dataclass
class LogRow:
    type: str
    minutes: int
    logged_at: str


@dataclass
class PeriodRequest:
    period: str


@dataclass
class UserRequest:
    gender: str
    weight: float
    height: float
    age: int
    activity_level: str


@dataclass
class ActivityRequest:
    name: str
    calories_per_60_min: float


@dataclass
class ActivityRecord:
    name: str
    calories_per_60_min: float


@dataclass
class ActivityLogged:
    event: str
    type: str
    minutes: object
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
    age: object
    gender: object
    weight_kg: object
    height_cm: object
    goal: object
from dataclasses import dataclass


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
    type: str
    minutes: int
    calories: int
    at: str


@dataclass
class WeeklyGoalReached:
    calories: int
    goal: int
    at: str
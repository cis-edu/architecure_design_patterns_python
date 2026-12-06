from models.data import (
    LogRequest, ActivityRequest, PeriodRequest, UserRequest,
    LogRow, ActivityRecord, ActivityLogged, WeeklyGoalReached
)
def create_log_request(activity_type, minutes):
    return LogRequest(
        type=activity_type,
        minutes=minutes
    )

def create_activity_request(name, calories_per_60_min):
    return ActivityRequest(
        name=name,
        calories_per_60_min=calories_per_60_min
    )

def create_period_request(period):
    return PeriodRequest(
        period=period
    )

def create_user_request(gender, weight, height, age, activity_level):
    return UserRequest(
        gender=gender,
        weight=weight,
        height=height,
        age=age,
        activity_level=activity_level
    )

def create_log_row(activity_type, minutes, logged_at):
    return LogRow(
        type=activity_type,
        minutes=minutes,
        logged_at=logged_at
    )

def create_log_records(rows):
    return [
        create_log_row(
            row["type"],
            row["minutes"],
            row["logged_at"]
        )
        for row in rows
    ]

def create_activity_record(name, calories_per_60_min):
    return ActivityRecord(
        name=name,
        calories_per_60_min=calories_per_60_min
    )

def create_activity_records(rows):
    return [
        create_activity_record(
            row["name"],
            row["calories_per_60_min"]
        )
        for row in rows
    ]

def create_activity_logged(activity_type, minutes, calories, at):
    return ActivityLogged(
        type=activity_type,
        minutes=minutes,
        calories=calories,
        at=at
    )

def create_weekly_goal_reached(calories, goal, at):
    return WeeklyGoalReached(
        calories=calories,
        goal=goal,
        at=at
    )

def create_weekly_goal_records(rows):
    return [
        create_weekly_goal_reached(
            row["calories"],
            row["goal"],
            row["at"]
        )
        for row in rows
    ]
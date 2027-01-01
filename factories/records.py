
from models.data import (
    LogRequest,
    ActivityRequest,
    PeriodRequest,
    UserRequest,
    LogRow,
    ActivityRecord,
    ActivityLogged,
    WeeklyGoalReached,
    UserRecord,
    LogResponse,
    ActivityResponse,
    CaloriesLog,
    UserProfileResponse,
    TargetsResponse,
    RequestStatsResponse,
    ErrorResponse,
    MacrosQuery,
)


# Request factories

def create_log_request(body):
    return LogRequest(
        type=body.get("type"),
        minutes=body.get("minutes"),
    )


def create_activity_request(body):
    return ActivityRequest(
        name=body.get("name"),
        calories_per_60_min=body.get("calories_per_60_min"),
    )


def create_period_request(args):
    return PeriodRequest(period=args.get("period"))


def create_user_request(args):
    return UserRequest(
        age=args.get("age"),
        gender=args.get("gender"),
        weight_kg=args.get("weight_kg"),
        height_cm=args.get("height_cm"),
        goal=args.get("goal"),
    )


# Record factories

def create_log_row(activity_type, minutes, logged_at):
    return LogRow(
        type=activity_type,
        minutes=minutes,
        logged_at=logged_at,
    )


def create_log_records(rows):
    return [LogRow(**row) for row in rows]


def create_activity_record(name, calories_per_60_min):
    return ActivityRecord(
        name=name,
        calories_per_60_min=calories_per_60_min,
    )


def create_activity_records(rows):
    return [ActivityRecord(**row) for row in rows]


def create_notice_records(rows):
    records = []

    for row in rows:
        if row["event"] == "weekly_goal_reached":
            records.append(WeeklyGoalReached(**row))
        else:
            records.append(ActivityLogged(**row))

    return records


def create_user_records(row):
    return [UserRecord(**row)]


# Calorie calculation

def burned_calories(calories_per_60_min, minutes):
    return int(round(calories_per_60_min * float(minutes) / 60))


# Notice factories

def create_activity_logged(entry, calories):
    return ActivityLogged(
        event="activity_logged",
        type=entry.type,
        minutes=entry.minutes,
        calories=calories,
        at=entry.logged_at,
    )


def create_weekly_goal_reached(calories, at):
    return WeeklyGoalReached(
        event="weekly_goal_reached",
        calories=calories,
        goal=500,
        at=at,
    )


# Response factories

def create_log_response(entry, calories, week_total):
    return LogResponse(
        type=entry.type,
        minutes=entry.minutes,
        calories=calories,
        logged_at=entry.logged_at,
        weekly_calories=week_total,
        weekly_goal=500,
        goal_reached=week_total >= 500,
    )


def create_activity_response(record):
    return ActivityResponse(
        name=record.name,
        calories_per_60_min=record.calories_per_60_min,
    )


def create_calories_log(entry, calories):
    return CaloriesLog(
        type=entry.type,
        minutes=entry.minutes,
        logged_at=entry.logged_at,
        calories=calories,
    )


def create_user_profile_response(
    age, gender, weight_kg, height_cm, goal
):
    return UserProfileResponse(
        age=age,
        gender=gender,
        weight_kg=weight_kg,
        height_cm=height_cm,
        goal=goal,
    )


def create_targets_response(
    period, total, weekly_calories,
    level, api_activity, payload
):
    return TargetsResponse(
        period=period,
        calories_burned=total,
        weekly_calories=weekly_calories,
        activity_level=level,
        activity=api_activity,
        daily_targets=payload.get("daily_targets"),
        bmr=payload.get("bmr"),
        tdee=payload.get("tdee"),
    )


def create_request_stats_response(requests):
    return RequestStatsResponse(
        count=requests.count,
        last_path=requests.last_path,
        last_seconds=requests.last_seconds,
    )


def create_error(message):
    return ErrorResponse(error=message)


def create_macros_query(user, api_activity):
    return MacrosQuery(
        age=user.age,
        gender=user.gender,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        activity=api_activity,
        goal=user.goal,
    )

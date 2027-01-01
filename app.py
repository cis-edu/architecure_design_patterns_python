
import json
import urllib.parse
import urllib.request

from dataclasses import asdict
from datetime import datetime, timedelta

from flask import Flask, jsonify, request
from decorators.request_log import request_log
from singleton.requests import Requests

from models.enums import ActivityLevel, Gender, Period
from models.const import (
    CAL_PER_HOUR,
    MIN_CAL_PER_WEEK,
    LIFESTYLE_ACTIVITY,
    ACTIVITY_FOR_API,
)

from factories.records import (
    create_log_request,
    create_activity_request,
    create_period_request,
    create_user_request,
    create_log_row,
    create_log_records,
    create_activity_record,
    create_activity_records,
    create_notice_records,
    create_user_records,
    burned_calories,
    create_activity_logged,
    create_weekly_goal_reached,
    create_log_response,
    create_activity_response,
    create_calories_log,
    create_user_profile_response,
    create_targets_response,
    create_request_stats_response,
    create_error,
    create_macros_query,
)

app = Flask(__name__)


@app.route("/log", methods=["POST"])
@request_log
def log_activity():
    body = request.get_json(silent=True)

    if not isinstance(body, dict):
        return jsonify(asdict(create_error(
            "body must be a json object"
        ))), 400

    incoming = create_log_request(body)

    if incoming.type is None or incoming.minutes is None:
        return jsonify(asdict(create_error(
            "type and minutes are required"
        ))), 400

    try:
        minutes = float(incoming.minutes)
    except (TypeError, ValueError):
        return jsonify(asdict(create_error(
            "minutes must be a number"
        ))), 400

    if minutes <= 0:
        return jsonify(asdict(create_error(
            "minutes must be greater than 0"
        ))), 400

    if minutes == int(minutes):
        minutes = int(minutes)

    with open("data/activities.json", "r") as file:
        activity_records = create_activity_records(
            json.load(file)
        )

    found = None

    for row in activity_records:
        if row.name == incoming.type:
            found = row
            break

    if found is None:
        return jsonify(asdict(create_error(
            "unknown activity"
        ))), 400

    calories = burned_calories(
        found.calories_per_60_min, minutes
    )

    try:
        with open("data/logs.json", "r") as file:
            log_records = create_log_records(
                json.load(file)
            )
    except Exception:
        log_records = []

    entry = create_log_row(
        incoming.type,
        minutes,
        datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
    )

    log_records.append(entry)

    with open("data/logs.json", "w") as file:
        json.dump(
            [asdict(row) for row in log_records],
            file,
            indent=2,
        )

    week_start = datetime.now() - timedelta(days=7)
    week_total = 0

    for item in log_records:
        when = datetime.strptime(
            item.logged_at, "%Y-%m-%dT%H:%M:%S"
        )

        if when < week_start or when > datetime.now():
            continue

        for row in activity_records:
            if row.name == item.type:
                week_total += burned_calories(
                    row.calories_per_60_min,
                    item.minutes,
                )
                break

    try:
        with open("data/notices.json", "r") as file:
            notice_records = create_notice_records(
                json.load(file)
            )
    except Exception:
        notice_records = []

    notice_records.append(
        create_activity_logged(entry, calories)
    )

    if week_total >= 500:
        notice_records.append(
            create_weekly_goal_reached(
                week_total, entry.logged_at
            )
        )

    with open("data/notices.json", "w") as file:
        json.dump(
            [asdict(row) for row in notice_records],
            file,
            indent=2,
        )

    response = create_log_response(
        entry, calories, week_total
    )

    return jsonify(asdict(response)), 201


@app.route("/log/undo", methods=["POST"])
@request_log
def undo_log():
    try:
        with open("data/logs.json", "r") as file:
            log_records = create_log_records(
                json.load(file)
            )
    except Exception:
        log_records = []

    if not log_records:
        return jsonify(asdict(create_error(
            "nothing to undo"
        ))), 400

    removed = log_records.pop()

    with open("data/logs.json", "w") as file:
        json.dump(
            [asdict(row) for row in log_records],
            file,
            indent=2,
        )

    return jsonify(asdict(removed)), 200


@app.route("/notices", methods=["GET"])
@request_log
def list_notices():
    try:
        with open("data/notices.json", "r") as file:
            notice_records = create_notice_records(
                json.load(file)
            )
    except Exception:
        notice_records = []

    return jsonify([
        asdict(row) for row in notice_records
    ])


@app.route("/stats", methods=["GET"])
@request_log
def stats():
    requests = Requests.get_instance()

    response = create_request_stats_response(
        requests
    )

    return jsonify(asdict(response))


@app.route("/activities", methods=["GET"])
@request_log
def list_activities():
    with open("data/activities.json", "r") as file:
        activity_records = create_activity_records(
            json.load(file)
        )

    return jsonify([
        asdict(create_activity_response(row))
        for row in activity_records
    ])


@app.route("/activities", methods=["POST"])
@request_log
def add_activity():
    body = request.get_json(silent=True)

    if not isinstance(body, dict):
        return jsonify(asdict(create_error(
            "body must be a json object"
        ))), 400

    incoming = create_activity_request(body)

    name = incoming.name
    calories_per_60_min = incoming.calories_per_60_min

    if name is None or calories_per_60_min is None:
        return jsonify(asdict(create_error(
            f"name and {CAL_PER_HOUR} are required"
        ))), 400

    if not isinstance(name, str) or name.strip() == "":
        return jsonify(asdict(create_error(
            "name must be a non-empty string"
        ))), 400

    name = name.strip()

    try:
        calories_per_60_min = float(calories_per_60_min)
    except (TypeError, ValueError):
        return jsonify(asdict(create_error(
            f"{CAL_PER_HOUR} must be a number"
        ))), 400

    if calories_per_60_min <= 0:
        return jsonify(asdict(create_error(
            f"{CAL_PER_HOUR} must be greater than 0"
        ))), 400

    if calories_per_60_min == int(calories_per_60_min):
        calories_per_60_min = int(calories_per_60_min)

    with open("data/activities.json", "r") as file:
        activity_records = create_activity_records(
            json.load(file)
        )

    for row in activity_records:
        if row.name == name:
            return jsonify(asdict(create_error(
                "activity already exists"
            ))), 400

    entry = create_activity_record(
        name, calories_per_60_min
    )

    activity_records.append(entry)

    with open("data/activities.json", "w") as file:
        json.dump(
            [asdict(row) for row in activity_records],
            file,
            indent=2,
        )

    response = create_activity_response(entry)

    return jsonify(asdict(response)), 201


@app.route("/calories", methods=["GET"])
@request_log
def calories():
    incoming = create_period_request(request.args)

    try:
        period = Period(incoming.period)
    except (TypeError, ValueError):
        return jsonify(asdict(create_error(
            "period must be day, week or month"
        ))), 400

    now = datetime.now()

    if period == Period.DAY:
        start = now - timedelta(days=1)
    elif period == Period.WEEK:
        start = now - timedelta(days=7)
    else:
        start = now - timedelta(days=30)

    try:
        with open("data/logs.json", "r") as file:
            log_records = create_log_records(
                json.load(file)
            )
    except Exception:
        log_records = []

    total = 0
    matched = []

    for item in log_records:
        when = datetime.strptime(
            item.logged_at, "%Y-%m-%dT%H:%M:%S"
        )

        if when < start or when > now:
            continue

        with open("data/activities.json", "r") as file:
            activity_records = create_activity_records(
                json.load(file)
            )

        per_hour = None

        for row in activity_records:
            if row.name == item.type:
                per_hour = row.calories_per_60_min
                break

        if per_hour is None:
            continue

        burned = burned_calories(
            per_hour, item.minutes
        )

        total += burned

        matched.append(
            create_calories_log(item, burned)
        )

    # The Builder pattern will replace this response
    # construction in Commit 3.
    return jsonify({
        "period": period.value,
        "from": start.strftime("%Y-%m-%dT%H:%M:%S"),
        "to": now.strftime("%Y-%m-%dT%H:%M:%S"),
        "total_calories": total,
        "count": len(matched),
        "logs": [asdict(row) for row in matched],
    })


@app.route("/user", methods=["POST"])
@request_log
def save_user():
    incoming = create_user_request(request.args)

    age = incoming.age
    gender = incoming.gender
    weight_kg = incoming.weight_kg
    height_cm = incoming.height_cm
    goal = incoming.goal

    if any(value is None for value in (
        age, gender, weight_kg, height_cm, goal
    )):
        return jsonify(asdict(create_error(
            "age, gender, weight_kg, height_cm and goal are required"
        ))), 400

    try:
        age = float(age)
        weight_kg = float(weight_kg)
        height_cm = float(height_cm)
    except (TypeError, ValueError):
        return jsonify(asdict(create_error(
            "age, weight_kg and height_cm must be numbers"
        ))), 400

    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return jsonify(asdict(create_error(
            "age, weight_kg and height_cm must be greater than 0"
        ))), 400

    if age == int(age):
        age = int(age)

    if weight_kg == int(weight_kg):
        weight_kg = int(weight_kg)

    if height_cm == int(height_cm):
        height_cm = int(height_cm)

    gender = gender.strip().lower()

    if gender not in (Gender.MALE, Gender.FEMALE):
        return jsonify(asdict(create_error(
            "gender must be male or female"
        ))), 400

    goal = goal.strip().lower()

    if goal not in ("lose", "maintain", "gain"):
        return jsonify(asdict(create_error(
            "goal must be lose, maintain or gain"
        ))), 400

    response = create_user_profile_response(
        age,
        gender,
        weight_kg,
        height_cm,
        goal,
    )

    user_records = create_user_records(
        asdict(response)
    )

    with open("data/user.json", "w") as file:
        json.dump(
            asdict(user_records[0]),
            file,
            indent=2,
        )

    return jsonify(asdict(response)), 200


@app.route("/targets", methods=["GET"])
@request_log
def daily_targets():
    incoming = create_period_request(request.args)

    try:
        period = Period(incoming.period)
    except (TypeError, ValueError):
        return jsonify(asdict(create_error(
            "period must be day, week or month"
        ))), 400

    now = datetime.now()

    if period == Period.DAY:
        start = now - timedelta(days=1)
    elif period == Period.WEEK:
        start = now - timedelta(days=7)
    else:
        start = now - timedelta(days=30)

    try:
        with open("data/user.json", "r") as file:
            saved_user = json.load(file)
    except Exception:
        return jsonify(asdict(create_error(
            "user is not saved"
        ))), 400

    if not isinstance(saved_user, dict) or any(
        key not in saved_user for key in (
            "age",
            "gender",
            "weight_kg",
            "height_cm",
            "goal",
        )
    ):
        return jsonify(asdict(create_error(
            "saved user is missing details"
        ))), 400

    user_records = create_user_records(saved_user)
    user = user_records[0]

    try:
        gender = Gender(user.gender)
    except (TypeError, ValueError):
        return jsonify(asdict(create_error(
            "saved user gender is not supported"
        ))), 400

    try:
        with open("data/logs.json", "r") as file:
            log_records = create_log_records(
                json.load(file)
            )
    except Exception:
        log_records = []

    total = 0

    for item in log_records:
        when = datetime.strptime(
            item.logged_at, "%Y-%m-%dT%H:%M:%S"
        )

        if when < start or when > now:
            continue

        with open("data/activities.json", "r") as file:
            activity_records = create_activity_records(
                json.load(file)
            )

        for row in activity_records:
            if row.name == item.type:
                total += burned_calories(
                    row.calories_per_60_min,
                    item.minutes,
                )
                break

    if period == Period.DAY:
        weekly_calories = total * 7
    elif period == Period.WEEK:
        weekly_calories = total
    else:
        weekly_calories = int(round(total * 7 / 30))

    level = ActivityLevel.NOT_ACTIVE

    for name in ActivityLevel:
        band = LIFESTYLE_ACTIVITY[name][gender]

        if weekly_calories >= band[MIN_CAL_PER_WEEK]:
            level = name

    api_activity = ACTIVITY_FOR_API[level]

    macros_query = create_macros_query(
        user, api_activity
    )

    query = urllib.parse.urlencode(
        asdict(macros_query)
    )

    url = (
        "https://calorieapiadmin.com/api/v1/public/calc/macros?"
        + query
    )

    try:
        outgoing = urllib.request.Request(
            url,
            headers={"User-Agent": "calorie-lab/1.0"},
        )

        remote = urllib.request.urlopen(
            outgoing,
            timeout=10,
        )

        payload = json.loads(
            remote.read().decode()
        )

        remote.close()

    except Exception:
        return jsonify(asdict(create_error(
            "could not load daily targets"
        ))), 502

    response = create_targets_response(
        period,
        total,
        weekly_calories,
        level,
        api_activity,
        payload,
    )

    return jsonify(asdict(response))


if __name__ == "__main__":
    app.run(debug=True, port=5000)

import json
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

from flask import Flask, jsonify, request
from decorators.request_log import request_log
from dataclasses import asdict
from singleton.requests import Requests
from models.const import ACTIVITY_FOR_API, LIFESTYLE_ACTIVITY
from adapters.macros import MacrosAdapter, MacrosAPIError
from adapters.database import DatabaseAdapter
from facades.data_targets import DataTargetFacade
from business_rules.service import BusinessRulesService

from factories.records import (
    create_log_request,
    create_period_request,
    create_user_request,
    create_activity_request,
    create_log_row,
    create_log_records,
    create_activity_record,
    create_activity_records,
    create_activity_logged,
    create_weekly_goal_reached,
    create_weekly_goal_records
)
app = Flask(__name__)
database = DatabaseAdapter()
business_rules = BusinessRulesService.get_instance()

# Weekly calories burned while keeping the same body weight, adults age 19+.
# min is the oldest age group, max is ages 19-30, daily figure times 7.
# not active, little activity, active, very active: normal-weight U.S. adults,
# National Academies of Sciences, Engineering, and Medicine, Dietary Reference
# Intakes for Energy (2023), Appendix M, Tables M-3 and M-4.
# moderate: Dietary Guidelines for Americans, 2020-2025, Table A2-2.

@app.route("/log", methods=["POST"])
@request_log
def log_activity():
    return _log_activity()


def _log_activity():
    print("got a log request")
    body = request.get_json(silent=True)

    if not isinstance(body, dict):
        return jsonify({"error": "body must be a json object"}), 400

    activity_type = body.get("type")
    minutes = body.get("minutes")

    if activity_type is None or minutes is None:
        return jsonify({"error": "type and minutes are required"}), 400

    try:
        minutes = float(minutes)
    except (TypeError, ValueError):
        return jsonify({"error": "minutes must be a number"}), 400

    if minutes <= 0:
        return jsonify({"error": "minutes must be greater than 0"}), 400

    if minutes == int(minutes):
        minutes = int(minutes)

    facade = DataTargetFacade()

    logged = business_rules.log_session(
        facade.get_activities(),
        facade.get_logs(),
        facade.get_notices(),
        activity_type,
        minutes
    )

    if logged is None:
        return jsonify({"error": "unknown activity"}), 400

    facade.update_logs(logged.logs)
    print("saved", logged.entry, "burned", logged.calories)
    facade.update_notices(logged.notices)

    return jsonify({
        "type": logged.entry["type"],
        "minutes": logged.entry["minutes"],
        "calories": logged.calories,
        "logged_at": logged.entry["logged_at"],
        "weekly_calories": logged.week_total,
        "weekly_goal": 500,
        "goal_reached": logged.week_total >= 500
    }), 201

@app.route("/log/undo", methods=["POST"])
@request_log
def undo_log():
    print("undo last log")

    facade = DataTargetFacade()
    undone = business_rules.undo_last(facade.get_logs())

    if undone is None:
        return jsonify({"error": "nothing to undo"}), 400

    facade.update_logs(undone.logs)

    print("undid", undone.removed)

    return jsonify(undone.removed), 200


@app.route("/notices", methods=["GET"])
@request_log

def list_notices():
    print("got a notices request")
    try:
        notices_file = open("data/notices.json", "r")
        notices = json.loads(notices_file.read())
        notices_file.close()
    except Exception as err:
        print("could not read notices", err)
        notices = []

    return jsonify(notices)


@app.route("/stats", methods=["GET"])
@request_log
def stats():
    requests = Requests.get_instance()

    print("got a stats request")
    return jsonify(
        {
            "count": requests.count,
            "last_path": requests.last_path,
            "last_seconds": requests.last_seconds,
        }
    )

@app.route("/activities", methods=["GET"])
@request_log
def list_activities():
    print("got an activities list request")
    activities_file = open("data/activities.json", "r")
    activities = json.loads(activities_file.read())
    activities_file.close()
    return jsonify(activities)


@app.route("/activities", methods=["POST"])
@request_log
def add_activity():
    return _add_activity()


def _add_activity():
    print("got an add activity request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "body must be a json object"}), 400

    name = body.get("name")
    calories_per_60_min = body.get("calories_per_60_min")
    if name is None or calories_per_60_min is None:
        return jsonify({"error": "name and calories_per_60_min are required"}), 400

    if not isinstance(name, str) or name.strip() == "":
        return jsonify({"error": "name must be a non-empty string"}), 400

    name = name.strip()

    try:
        calories_per_60_min = float(calories_per_60_min)
    except (TypeError, ValueError):
        return jsonify({"error": "calories_per_60_min must be a number"}), 400

    if calories_per_60_min <= 0:
        return jsonify({"error": "calories_per_60_min must be greater than 0"}), 400

    if calories_per_60_min == int(calories_per_60_min):
        calories_per_60_min = int(calories_per_60_min)


    activities = database.read("data/activities.json")

    for row in activities:
        if row["name"] == name:
            return jsonify({"error": "activity already exists"}), 400

    entry = {"name": name, "calories_per_60_min": calories_per_60_min}
    activities.append(entry)

    database.write("data/activities.json", activities)

    print("saved activity", entry)
    return jsonify(entry), 201


@app.route("/calories", methods=["GET"])
@request_log
def calories():
    return _calories()


def _calories():
    print("got a calories request", request.args)
    period = request.args.get("period")

    window = business_rules.resolve_period_window(period)

    if window is None:
        return jsonify({"error": "period must be day, week or month"}), 400

    try:
        logs = database.read("data/logs.json")
    except Exception as err:
        print("could not read logs", err)
        logs = []

    activities = database.read("data/activities.json")

    total, matched = business_rules.sum_burned_calories(
        activities,
        logs,
        window.start,
        window.end,
        announce_unknown=True
    )

    return jsonify(
        {
            "period": period,
            "from": window.start.strftime("%Y-%m-%dT%H:%M:%S"),
            "to": window.end.strftime("%Y-%m-%dT%H:%M:%S"),
            "total_calories": total,
            "count": len(matched),
            "logs": matched,
        }
    )


@app.route("/user", methods=["POST"])
@request_log
def save_user():
    return _save_user()


def _save_user():
    print("got a save user request", request.args)
    age = request.args.get("age")
    gender = request.args.get("gender")
    weight_kg = request.args.get("weight_kg")
    height_cm = request.args.get("height_cm")
    goal = request.args.get("goal")

    if (
        age is None
        or gender is None
        or weight_kg is None
        or height_cm is None
        or goal is None
    ):
        return jsonify(
            {"error": "age, gender, weight_kg, height_cm and goal are required"}
        ), 400

    try:
        age = float(age)
        weight_kg = float(weight_kg)
        height_cm = float(height_cm)
    except (TypeError, ValueError):
        return jsonify({"error": "age, weight_kg and height_cm must be numbers"}), 400

    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return jsonify(
            {"error": "age, weight_kg and height_cm must be greater than 0"}
        ), 400

    if age == int(age):
        age = int(age)
    if weight_kg == int(weight_kg):
        weight_kg = int(weight_kg)
    if height_cm == int(height_cm):
        height_cm = int(height_cm)

    gender = gender.strip().lower()
    if gender not in ("male", "female"):
        return jsonify({"error": "gender must be male or female"}), 400

    goal = goal.strip().lower()
    if goal not in ("lose", "maintain", "gain"):
        return jsonify({"error": "goal must be lose, maintain or gain"}), 400

    saved = {
        "age": age,
        "gender": gender,
        "weight_kg": weight_kg,
        "height_cm": height_cm,
        "goal": goal,
    }

    database.write("data/user.json", saved)

    print("saved user", saved)
    return jsonify(saved), 200


@app.route("/targets", methods=["GET"])
@request_log
def daily_targets():
    facade = DataTargetFacade()
    period = request.args.get("period")

    window = business_rules.resolve_period_window(period)

    if window is None:
        return jsonify({"error": "period must be day, week or month"}), 400

    try:
        user = database.read("data/user.json")
    except Exception:
        return jsonify({"error": "user is not saved"}), 400

    if user is None:
        return jsonify({"error": "user is not saved"}), 400

    if (
        "age" not in user
        or "gender" not in user
        or "weight_kg" not in user
        or "height_cm" not in user
        or "goal" not in user
    ):
        return jsonify({"error": "saved user is missing details"}), 400

    gender = user["gender"]

    if gender not in ("male", "female"):
        return jsonify({"error": "saved user gender is not supported"}), 400

    try:
        logs = database.read("data/logs.json")
    except Exception:
        logs = []

    activities = database.read("data/activities.json")

    total, matched = business_rules.sum_burned_calories(
        activities,
        logs,
        window.start,
        window.end,
        announce_unknown=True
    )

    weekly_calories = business_rules.scale_weekly_calories(
        window.period,
        total
    )

    level = business_rules.choose_lifestyle(weekly_calories, gender)

    result, status = facade.get_daily_targets(user, level)

    if status != 200:
        return jsonify(result), status

    return jsonify({
        "period": period,
        "calories_burned": total,
        "weekly_calories": weekly_calories,
        "activity_level": level,
        "activity": ACTIVITY_FOR_API[level],
        "daily_targets": result.get("daily_targets"),
        "bmr": result.get("bmr"),
        "tdee": result.get("tdee")
    }), 200

def _daily_targets():
    print("got a targets request", request.args)
    period = request.args.get("period")
    now = datetime.now()

    if period == "day":
        start = now - timedelta(days=1)
    elif period == "week":
        start = now - timedelta(days=7)
    elif period == "month":
        start = now - timedelta(days=30)
    else:
        return jsonify({"error": "period must be day, week or month"}), 400

    try:
        user = database.read("data/user.json")

    except Exception as err:
        print("could not read user", err)
        return jsonify({"error": "user is not saved"}), 400

    if (
        "age" not in user
        or "gender" not in user
        or "weight_kg" not in user
        or "height_cm" not in user
        or "goal" not in user
    ):
        return jsonify({"error": "saved user is missing details"}), 400

    gender = user["gender"]
    if gender not in ("male", "female"):
        return jsonify({"error": "saved user gender is not supported"}), 400

    try:
        logs = database.read("data/logs.json")

    except Exception as err:
        print("could not read logs", err)
        logs = []

    total = 0
    for item in logs:
        when = datetime.strptime(item["logged_at"], "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue

        activities = database.read("data/activities.json")

        per_hour = None
        for row in activities:
            if row["name"] == item["type"]:
                per_hour = row["calories_per_60_min"]
                break

        if per_hour is None:
            print("skipping unknown activity", item["type"])
            continue

        burned = int(round(per_hour * float(item["minutes"]) / 60))
        total = total + burned

    if period == "day":
        weekly_calories = total * 7
    elif period == "week":
        weekly_calories = total
    else:
        weekly_calories = int(round(total * 7 / 30))

    level = "not active"
    for name in ("not active", "little activity", "moderate", "active", "very active"):
        band = LIFESTYLE_ACTIVITY[name][gender]
        if weekly_calories >= band["min_calories_per_week"]:
            level = name

    try:
        payload = MacrosAdapter().get_daily_targets(user, level)
    except MacrosAPIError:
        return jsonify({"error": "could not load daily targets"}), 502

    return jsonify(
        {
            "period": period,
            "calories_burned": total,
            "weekly_calories": weekly_calories,
            "activity_level": level,
            "activity": ACTIVITY_FOR_API[level],
            "daily_targets": payload.get("daily_targets"),
            "bmr": payload.get("bmr"),
            "tdee": payload.get("tdee"),
        }
    )
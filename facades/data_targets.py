from datetime import datetime, timedelta

from adapters.database import DatabaseAdapter
from adapters.macros import MacrosAdapter, MacrosAPIError
from models.const import LIFESTYLE_ACTIVITY, ACTIVITY_FOR_API


class DataTargetFacade:

    def __init__(self):
        self.database = DatabaseAdapter()
        self.macros = MacrosAdapter()

    def get_activities(self):
        return self.database.get_activities()

    def get_logs(self):
        return self.database.get_logs()

    def get_notices(self):
        return self.database.get_notices()

    def get_user(self):
        return self.database.get_user()

    def update_logs(self, logs):
        self.database.save_logs(logs)

    def update_notices(self, notices):
        self.database.save_notices(notices)

    def update_activities(self, activities):
        self.database.save_activities(activities)

    def update_user(self, user):
        self.database.save_user(user)

    def get_daily_targets(self, user, level):
        try:
            payload = self.macros.get_daily_targets(user, level)
            return payload, 200
        except MacrosAPIError:
            return {"error": "could not load daily targets"}, 502
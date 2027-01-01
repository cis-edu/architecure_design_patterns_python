
from models.data import CaloriesResponse
from factories.records import create_calories_log


class CaloriesResponseBuilder:

    def __init__(self):
        self._period = None
        self._window_from = ""
        self._to = ""
        self._total_calories = 0
        self._count = 0
        self._logs = []

    def set_window(self, period, start, now):
        self._period = period

        self._window_from = start.strftime(
            "%Y-%m-%dT%H:%M:%S"
        )

        self._to = now.strftime(
            "%Y-%m-%dT%H:%M:%S"
        )

        return self

    def add_totals(self, total, count):
        self._total_calories = total
        self._count = count

        return self

    def add_logs(self, matched):
        self._logs = [
            create_calories_log(entry, calories)
            for entry, calories in matched
        ]

        return self

    def get_result(self):
        return CaloriesResponse(
            period=self._period,
            window_from=self._window_from,
            to=self._to,
            total_calories=self._total_calories,
            count=self._count,
            logs=list(self._logs),
        )

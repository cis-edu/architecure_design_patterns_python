import json
import urllib.parse
import urllib.request

from models.const import ACTIVITY_FOR_API


class MacrosAPIError(Exception):
    pass


class MacrosAdapter:

    def get_daily_targets(self, user, lifestyle):
        api_activity = ACTIVITY_FOR_API[lifestyle]

        query = urllib.parse.urlencode(
            {
                "age": user["age"],
                "gender": user["gender"],
                "weight_kg": user["weight_kg"],
                "height_cm": user["height_cm"],
                "activity": api_activity,
                "goal": user["goal"],
            }
        )

        url = "https://calorieapiadmin.com/api/v1/public/calc/macros?" + query

        try:
            outgoing = urllib.request.Request(
                url, headers={"User-Agent": "calorie-lab/1.0"}
            )
            remote = urllib.request.urlopen(outgoing, timeout=10)
            payload = json.loads(remote.read().decode())
            remote.close()

            return payload

        except Exception as err:
            print("macros api failed", err)
            raise MacrosAPIError("could not load daily targets") from err

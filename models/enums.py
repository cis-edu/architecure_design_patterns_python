from enum import StrEnum

class ActivityLevel(StrEnum):
    SEDENTARY = "sedentary"
    LIGHTLY_ACTIVE = "lightly_active"
    MODERATELY_ACTIVE = "moderately_active"
    VERY_ACTIVE = "very_active"
    EXTRA_ACTIVE = "extra_active"


class Gender(StrEnum):
    MALE = "male"
    FEMALE = "female"


class Period(StrEnum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"

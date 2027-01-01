
# architecure_design_patterns_python

A small calorie app for the architecture and design-patterns labs. The application stores activities, workout logs, and a user profile in local JSON files, then asks a public macros service for daily diet targets. It uses the Decorator, Singleton, Factory Method and Builder design patterns, together with dataclasses, enums and shared constants.


## What you can achieve

The app calculates calories from an activity and how long you do it. A session of running, walking, or any other saved activity becomes a number of calories burned, and those sessions can be added up for the last day, week, or month.

That is enough for a few real uses:

- Check how many calories a workout burns before or after you do it.
- Keep a log of sessions, drop the last one if it was entered by mistake, and see whether the week has passed a 500 kcal exercise notice.
- Add a sport that is not in the starter list, with its own calories per hour.
- Save age, gender, weight, height, and a goal to lose, maintain, or gain weight.
- Turn that profile and the recent workouts into daily targets for calories, protein, carbohydrates, and fat.

Together, this is a small activity log that connects what you did with what you might eat.


## Current architecture

The application uses the Decorator, Singleton, Factory Method and Builder design patterns. Dataclasses define structured data, enums represent supported values, and shared constants store reusable configuration.

```mermaid
graph TB
    client[HTTP client]
    decorator["Decorator - decorators/request_log.py"]
    requests["Requests Singleton - singleton/requests.py"]
    factory["Factory Method - factories/records.py"]
    builder["Builder - builders/calories_response.py"]
    models["Dataclasses - models/data.py"]
    enums["Enums - models/enums.py"]
    constants["Constants - models/const.py"]

    subgraph Handlers
        getAct[GET activities]
        postAct[POST activities]
        postLog[POST log]
        undo[POST log/undo]
        getNotes[GET notices]
        getCal[GET calories - Director]
        postUser[POST user]
        stats[GET stats]
        targets[GET targets]
    end

    client --> decorator
    decorator --> Handlers
    decorator -->|updates| requests

    getAct ~~~ postAct
    postAct ~~~ postLog
    postLog ~~~ undo
    undo ~~~ getNotes
    getNotes ~~~ getCal
    getCal ~~~ postUser
    postUser ~~~ stats
    stats ~~~ targets

    Handlers -->|creates objects| factory
    factory --> models
    models --> enums

    getCal -->|directs| builder
    builder -->|creates calorie logs| factory
    builder -->|builds response| models

    getAct -->|reads| a1[activities.json]
    postAct -->|writes| a2[activities.json]
    postLog -->|reads| a3[activities.json]
    postLog -->|writes| logs1[logs.json]
    postLog -->|writes| notes1[notices.json]
    undo -->|writes| logs2[logs.json]
    getNotes -->|reads| notes2[notices.json]
    getCal -->|reads| logs3[logs.json]
    getCal -->|reads| a4[activities.json]
    postUser -->|writes| user1[user.json]
    stats -->|reads| requests
    targets -->|reads| user2[user.json]
    targets -->|reads| logs4[logs.json]
    targets -->|reads| a5[activities.json]

    targets --> constants
    constants --> bands[LIFESTYLE_ACTIVITY]
    constants --> names[ACTIVITY_FOR_API]
    constants --> enums
    targets -->|calls| macros[Macros API]
```


### Design patterns

**Decorator:** The `request_log` decorator records the request count, request path, and execution time. It keeps request tracking separate from the application business logic.

**Singleton:** The `Requests` class provides one shared instance for storing request statistics. Both the decorator and the GET /stats endpoint access the same instance through `get_instance()`.

**Factory Method:** The functions in `factories/records.py` create request objects, data records, notices and response objects. This separates object creation from the route handlers and reduces repeated dictionary construction.

**Builder:** The `CaloriesResponseBuilder` class in `builders/calories_response.py` constructs the calorie response step by step. The GET /calories handler acts as the Director by validating the request, filtering activity logs, calculating total calories and calling the Builder methods.

The Builder uses the following methods:

- `set_window()` sets the requested period and date range.
- `add_totals()` sets the total calories and number of matching logs.
- `add_logs()` creates calorie log objects using the factory.
- `get_result()` returns the completed CaloriesResponse object.

A new Builder instance is created for every GET /calories request.


### Data models

**Dataclasses:** The `models/data.py` module defines structured request objects, records and responses. Objects are converted into dictionaries at the JSON storage and HTTP response boundaries.

**Enums:** The `models/enums.py` module defines supported periods, genders and activity levels.

**Constants:** The `models/const.py` module stores reusable constants, lifestyle activity thresholds and mappings for the external macros API.


### Handler and Builder responsibilities

The route handler is responsible for validating incoming requests, reading stored records, filtering activity logs and calculating calories.

The Builder is responsible for constructing the final calorie response. It does not read JSON files, filter activity logs or calculate the total calories.

The Factory Method creates individual objects used by both the route handlers and the Builder.

This separation makes the application easier to maintain and reduces the amount of object construction inside the route handlers.


## Project structure

```text
architecure_design_patterns_python/
|
|-- builders/
|   |-- calories_response.py
|
|-- factories/
|   |-- records.py
|
|-- models/
|   |-- data.py
|   |-- enums.py
|   |-- const.py
|
|-- decorators/
|   |-- request_log.py
|
|-- singleton/
|   |-- requests.py
|
|-- data/
|   |-- activities.json
|   |-- logs.json
|   |-- notices.json
|   |-- user.json
|
|-- app.py
|-- README.md
|-- requirements.txt
|-- pyproject.toml
|-- test_e2e.py
|-- LICENSE
```

Some JSON files are created when the application receives the relevant requests.


## What it does

Ten activities in `data/activities.json` each have calories burned per 60 minutes. A logged session stores the activity name, the minutes, and the time in `data/logs.json`. Burned calories are `round(calories_per_60_min * minutes / 60)` and are calculated when needed, not stored on the log.

`data/user.json` holds one profile: age, gender, weight, height, and a goal of `lose`, `maintain`, or `gain`. Saving again replaces that profile.

GET /targets sums the calories burned in the requested period and scales that total to a week (a day is multiplied by 7, a month by 7/30). It compares the weekly total with `LIFESTYLE_ACTIVITY` in `models/const.py` and picks the highest lifestyle whose minimum the user has reached. That level is sent to the public macros calculator, which returns daily calories, protein, carbohydrates, and fat.

| Lifestyle in this app | Value sent to the calculator |
|---|---|
| not active | sedentary |
| little activity | lightly_active |
| moderate | moderately_active |
| active | very_active |
| very active | extra_active |

The sample sessions in `data/logs.json` are dated around 10 October 2026. A short workout week stays under every lifestyle minimum, so the diet call uses `not active`.


## Setup

Use Python 3.10 or newer. Run these commands from the project root. The JSON paths are relative to that directory.

### macOS and Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

`requirements.txt` installs Flask, which runs the app, and Ruff, which checks and formats the Python files. The app listens on `http://127.0.0.1:5000`. On macOS, port 5000 is sometimes taken by AirPlay. If startup fails, change the port at the bottom of `app.py`.

In Cursor or VS Code, saving a Python file formats it and applies Ruff fixes. That behavior comes from `.vscode/settings.json`. Install the Ruff extension (`charliermarsh.ruff`) if the editor does not format on save. The rules are in `pyproject.toml`: line length 88, and the `E`, `F`, and `I` checks. `test_e2e.py` is allowed to import `app` after it changes directory.

From the activated virtual environment you can run the same checks by hand:

```bash
ruff check .
ruff format .
```


## Requests

On macOS and Linux, use the commands in each first block. On Windows, open PowerShell and use the second block. The Windows commands call `curl.exe` to avoid conflicts with the PowerShell curl alias.


### Save a profile

macOS and Linux:

```bash
curl -X POST 'http://127.0.0.1:5000/user?age=28&gender=male&weight_kg=80&height_cm=178&goal=maintain'
```

Windows (PowerShell):

```powershell
curl.exe -X POST "http://127.0.0.1:5000/user?age=28&gender=male&weight_kg=80&height_cm=178&goal=maintain"
```


### List activities

macOS and Linux:

```bash
curl http://127.0.0.1:5000/activities
```

Windows (PowerShell):

```powershell
curl.exe http://127.0.0.1:5000/activities
```


### Add an activity

macOS and Linux:

```bash
curl -X POST http://127.0.0.1:5000/activities \
  -H 'Content-Type: application/json' \
  -d '{"name": "boxing", "calories_per_60_min": 540}'
```

Windows (PowerShell):

```powershell
curl.exe -X POST http://127.0.0.1:5000/activities `
  -H "Content-Type: application/json" `
  -d '{"name": "boxing", "calories_per_60_min": 540}'
```


### Log a session

macOS and Linux:

```bash
curl -X POST http://127.0.0.1:5000/log \
  -H 'Content-Type: application/json' \
  -d '{"type": "running", "minutes": 30}'
```

Windows (PowerShell):

```powershell
curl.exe -X POST http://127.0.0.1:5000/log `
  -H "Content-Type: application/json" `
  -d '{"type": "running", "minutes": 30}'
```


### Read notices

macOS and Linux:

```bash
curl http://127.0.0.1:5000/notices
```

Windows (PowerShell):

```powershell
curl.exe http://127.0.0.1:5000/notices
```


### Undo the last log

macOS and Linux:

```bash
curl -X POST http://127.0.0.1:5000/log/undo
```

Windows (PowerShell):

```powershell
curl.exe -X POST http://127.0.0.1:5000/log/undo
```


### Calories burned in the last day, week, or month

#### Day

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/calories?period=day'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/calories?period=day"
```

#### Week

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/calories?period=week'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/calories?period=week"
```

#### Month

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/calories?period=month'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/calories?period=month"
```


### Daily diet targets

A profile must already be saved.

#### Day

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/targets?period=day'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/targets?period=day"
```

#### Week

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/targets?period=week'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/targets?period=week"
```

#### Month

macOS and Linux:

```bash
curl 'http://127.0.0.1:5000/targets?period=month'
```

Windows (PowerShell):

```powershell
curl.exe "http://127.0.0.1:5000/targets?period=month"
```


### Request counter

macOS and Linux:

```bash
curl http://127.0.0.1:5000/stats
```

Windows (PowerShell):

```powershell
curl.exe http://127.0.0.1:5000/stats
```


## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /activities | List available activities |
| POST | /activities | Add a new activity |
| POST | /log | Record a workout session |
| POST | /log/undo | Remove the last workout |
| GET | /notices | Retrieve activity and goal notices |
| GET | /calories | Calculate calories for a selected period |
| POST | /user | Save or replace the user profile |
| GET | /targets | Retrieve daily diet targets |
| GET | /stats | Retrieve shared request statistics |


## Test

The end-to-end test calls every endpoint, including invalid input, calorie windows, notices, undo, and diet targets. It restores the sample JSON files afterward.

### macOS and Linux

```bash
source .venv/bin/activate
python -m unittest test_e2e.py -v
```

### Windows (PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
python -m unittest test_e2e.py -v
```


### Class 3 test results

The tests were executed after each implementation stage to verify that the existing application functionality was preserved.

| Implementation | Tests passed | Execution time |
|---|---|---|
| Dataclasses, Enums and Constants | 8/8 | 0.546 seconds |
| Factory Method | 8/8 | 0.499 seconds |
| Builder Pattern | 8/8 | 0.234 seconds |

Final test result:

```text
----------------------------------------------------------------------
Ran 8 tests in 0.234s

OK
```

All eight end-to-end tests passed successfully after implementing the Builder pattern.


## Class 3 implementation

Branch: `03-data-builder-factory`

The implementation was divided into three stages:

### Commit 1 - Dataclasses, Enums and Constants

- Created models/data.py.
- Created models/enums.py.
- Created models/const.py.
- Defined structured requests, records and responses.
- Introduced enums for supported values.
- Defined shared constants.

### Commit 2 - Factory Method

- Created factories/records.py.
- Implemented factory functions.
- Refactored route handlers to use factories.
- Used dataclasses for structured records and responses.
- Preserved the JSON storage format.
- Preserved the existing Decorator and Singleton patterns.

### Commit 3 - Builder Pattern

- Created builders/calories_response.py.
- Implemented CaloriesResponseBuilder.
- Refactored GET /calories to act as the Director.
- Separated calorie calculations from response construction.
- Updated the architecture diagram.
- Verified the implementation using all eight end-to-end tests.

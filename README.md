Combined project: CCCS 106 + CS 319 (IAS Track A)

# LOOPLY

Team 2's CCS recycling and academic-incentive application. Checkers verify
bottles, students earn EcoPoints, and instructors approve academic incentives
and record when they apply them in the classroom.

## Run the foundation build

Use Python 3.12. On Linux or macOS, create a virtual environment with
`python3.12 -m venv .venv` and activate it with `source .venv/bin/activate`.
On Windows use `py -3.12 -m venv .venv` and `.venv\Scripts\activate`.
Then run:

```sh
python -m pip install -r requirements.txt
flet run src/main.py
ruff check .
python -m pytest -q
```

The About screen displays the app version and team members. The first package
target is Linux; Android is also required by the team.

## Workflow

Create a feature branch, commit changes using Conventional Commits, open a PR,
and have another member review it. A feature is done when its acceptance test,
lint and CI pass, its two layouts work, and the reviewer has verified the change.
This scaffold and its tests were drafted with OpenAI Codex under the project
owner's account. Team members verify the work and write the course-reserved
security code and IAS documents themselves.

## Credits

Built with the Flet app scaffold and Flet (Apache-2.0) and HTTPX (BSD-3-Clause).
See LICENSE for the team's academic evaluation terms.

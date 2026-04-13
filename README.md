# Workflow System – Installation & Commissioning Tracker

This is a web-based project I built as part of my SWE6013 module. The idea came from my work managing Tetra Pak installation and commissioning projects across multiple sites, where keeping track of task sequences manually was always a problem. The system enforces the correct order of commissioning steps so that nothing gets skipped.

## What it does

- Login with a username and password
- Create projects with customer name, site location, and planned dates
- Add tasks to each project, assign them to engineers, and set due dates
- The system enforces a fixed commissioning sequence: Mechanical → Utilities → Electrical → Test Run. You cannot mark a step as In Progress or Completed until the previous one is done
- A dashboard gives a quick overview of task counts, completion percentage, and any overdue items across all projects

## How to run it

Install Flask first:

    pip install flask

Then run:

    python app.py

Open your browser and go to http://localhost:5000

Default login: admin / admin

The database (SQLite) is created automatically the first time you run the app. No setup needed.

## Files

    workflow_app/
    ├── app.py              main application (routes, database logic)
    ├── database.db         created automatically on first run
    ├── requirements.txt    just Flask
    └── templates/
        ├── base.html       shared layout and styling used by all pages
        ├── login.html      login screen
        ├── projects.html   create and list projects
        ├── tasks.html      add tasks and update their status
        └── dashboard.html  summary view of all projects

## Notes

- The workflow enforcement logic is in the update_task route in app.py. It checks whether the previous step in the same project is Completed before allowing a status change
- The app uses SQLite so there is no database server to configure. Everything is stored in a single file
- Tested on Python 3.10+

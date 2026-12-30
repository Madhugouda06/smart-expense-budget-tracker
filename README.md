# PocketPlan | Smart Expense & Budget Management System
JB Arrowstar Solutions • Internship project • Team 2

## Run locally
Extract the entire ZIP to a writable folder. Use Python 3.11–3.13 with pip and internet for the initial Flask installation. On Windows double-click Start.bat. Leave the terminal open and visit http://127.0.0.1:8000 in Chrome or Edge. Stop the server with Ctrl+C.

Manual setup from this folder (macOS/Linux):
    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python app.py

On Windows use py -3 instead of python3 and .venv\\Scripts\\activate.bat in Command Prompt instead of source. If port 8000 is occupied, change the port at the bottom of app.py and use that port in your browser.

## Five-minute demonstration
1. Click Explore demo (demo / Team2Demo!). The first launch seeds the current month. Select that month if presenting later.
2. Verify ₹48,000 income, ₹23,490 expenses and ₹24,510 net savings. Food is near its limit and Shopping is over by ₹100.
3. Add a ₹660 Food expense for that month. Food reaches ₹5,000. Edit it to ₹700 to see the over-budget alert.
4. Set a new Food limit of ₹6,000. Enter zero to remove a limit. Overall and category caps are independent.
5. Search for the note, filter by Expense and export CSV. Only visible rows are exported. Delete your test entry.
6. Sign out and create a separate account with 3–30 letters, digits or underscores and an 8–128 character password. Verify that the new ledger is empty.

## How it works
The browser loads static/index.html, style.css, app.js and logic.js. Flask in app.py authenticates requests via a one-day HTTP-only cookie and scopes every record to the current user. SQLite creates ledger.db alongside app.py. Users have many entries, sessions and monthly budgets. A budget is unique per user, month and category. Amounts are integer paise. Net savings = selected month income minus expenses, without a starting balance. Alerts use 80%, 100% and above 100%. The chart ranks categories by expense share. No machine learning or banking integration is required.

API routes: POST /api/auth/register and /api/auth/login (name, password), POST /api/logout, GET /api/month?month=YYYY-MM, POST /api/entries (day, kind, category, amount, note), POST /api/entries?id=N to edit, DELETE /api/entries/N, POST /api/budget (month, category, amount). Send JSON and X-Pocket: 1 for writes.

## Verification and handling data
Run python test_app.py in the activated environment for isolated API checks. Optional Node.js users can run node test_logic.js to test totals and thresholds. No Node.js installation is needed for the app.

Local classroom use only. Use fictional data. The demo is shared by anyone using that installation. Do not publish the development server or redistribute ledger.db, temporary databases or .venv. To start fresh, stop the server and move ledger.db to a safe backup folder before restarting.

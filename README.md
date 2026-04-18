# Intent vs Reality
#### Video Demo:  https://youtu.be/bCpXaq38J3U

#### Description:
**Intent vs Reality** is a productivity app that helps you compare what you *plan* to do with what you *actually* do.

Most to-do lists just track tasks. This app tracks your **mindset**. By asking you to estimate time before you start and reflect on how it went after you finish, it helps you build better work habits and self-awareness.

### Files and Functionality

*   **`app.py`**
    The main backend file using Python and Flask. It handles all the website routes (like the home page, timer, and login), manages the database connections, and creates the API for the dashboard charts.

*   **`intent_reality.db`**
    A simple SQLite database that stores your User account details and all your saved Sessions (dates, times, and notes).

*   **`templates/`**
    *   `base.html`: The main layout that every other page uses (includes the navbar and footer).
    *   `new.html`: The form where you set your goal (Intent) and time estimate.
    *   `timer.html`: The focus page with a live timer.
    *   `dashboard.html`: Shows your personal stats and graphs using Chart.js.

*   **`static/`**
    *   `css/style.css`: Custom styling that gives the app its clean, modern look.
    *   `js/main.js`: Handles the live timer countdown and specific page interactions.

*   **`run_app.bat`**
    A simple script I made to automatically install requirements and start the server on Windows.

### Design Choices
I chose **Flask** so I could easily handle user sessions and database routes in Python. I used **JavaScript** for the timer so it updates instantly in the browser without needing to refresh the page.

### How to Run
1.  Double-click `run_app.bat`.
2.  Open your browser to `http://127.0.0.1:5000`.

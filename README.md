# Canvas Assignment Tracker

A Python command-line tool that connects to the Canvas LMS REST API and lists upcoming assignments across all of a student's courses. It helps quickly see 
what is due soon without the need to click through each course manually.

![Demo](assets/demo.gif)

## Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/thomas9058/CanvasAssignmentTracker
   cd canvas-assignment-tracker
   ```

2. Create and activate a virtual environment:
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

3. Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

4. Create and add token to .env file:
    ```bash
    CANVAS_API_TOKEN=your_token_here
    CANVAS_BASE_URL=https://boisestatecanvas.instructure.com
    ```

5. Run the program:
    ```bash
    python app.py
    ```

## Command Line Flags

- Filter by Course Name
    ```bash
    python app.py --course "Course Name"
    ```

- Show assignments due in x days (default 14)
    ```bash
    python app.py --days 7
    ```

- Show all upcoming assignments
    ```bash
    python app.py --all
    ```

- Include overdue assignments
    ```bash
    python app.py --include-past
    ```

## API Endpoints Used

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/v1/courses` | Retrieves the user's active Canvas courses |
| GET | `/api/v1/courses/:id/assignments` | Retrieves assignments for each course |
import os
import sys
import argparse
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import requests
from dotenv import load_dotenv


def color_text(text, color_code):
    return f"\033[{color_code}m{text}\033[0m"


def red(text):
    return color_text(text, "31")


def yellow(text):
    return color_text(text, "33")


def green(text):
    return color_text(text, "32")


def cyan(text):
    return color_text(text, "36")


def load_config():
    load_dotenv()
    token = os.getenv("CANVAS_API_TOKEN")
    base_url = os.getenv("CANVAS_BASE_URL", "https://boisestatecanvas.instructure.com")

    if not token:
        print(red("Error: CANVAS_API_TOKEN is missing. Add it to your .env file."))
        sys.exit(1)

    return base_url.rstrip("/"), token


def canvas_get_all(url, headers, params=None):
    """
    Fetch all pages from a Canvas paginated endpoint using the Link header.
    """
    results = []
    next_url = url
    next_params = params or {}

    while next_url:
        try:
            response = requests.get(next_url, headers=headers, params=next_params, timeout=15)
        except requests.RequestException as e:
            print(red(f"Network error while calling Canvas: {e}"))
            sys.exit(1)

        if response.status_code == 401:
            print(red("Canvas returned 401 Unauthorized. Your token may be invalid or expired."))
            sys.exit(1)
        elif response.status_code >= 400:
            print(red(f"Canvas API error {response.status_code}: {response.text}"))
            sys.exit(1)

        data = response.json()
        if isinstance(data, list):
            results.extend(data)
        else:
            results.append(data)

        next_params = None
        next_url = response.links.get("next", {}).get("url")

    return results


def get_courses(base_url, headers):
    url = f"{base_url}/api/v1/courses"
    params = {
        "enrollment_state": "active",
        "per_page": 100
    }

    courses = canvas_get_all(url, headers, params=params)

    filtered = []
    for course in courses:
        if "id" in course and "name" in course:
            filtered.append(course)

    return filtered


def get_assignments_for_course(base_url, headers, course_id):
    url = f"{base_url}/api/v1/courses/{course_id}/assignments"
    params = {
        "per_page": 100,
        "order_by": "due_at"
    }
    return canvas_get_all(url, headers, params=params)


def parse_canvas_datetime(dt_str):
    if not dt_str:
        return None
    try:
        return datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    except ValueError:
        return None


def build_assignment_list(base_url, headers, courses, days=None, course_filter=None, include_past=False):
    now = datetime.now(timezone.utc)
    deadline = now + timedelta(days=days) if days is not None else None

    assignments_out = []

    for course in courses:
        course_name = course.get("name", "Unknown Course")

        if course_filter and course_filter.lower() not in course_name.lower():
            continue

        try:
            assignments = get_assignments_for_course(base_url, headers, course["id"])
        except Exception as e:
            print(yellow(f"Warning: Could not load assignments for {course_name}: {e}"))
            continue

        for assignment in assignments:
            due_at = parse_canvas_datetime(assignment.get("due_at"))
            if due_at is None:
                continue

            if not include_past and due_at < now:
                continue

            if deadline is not None and due_at > deadline:
                continue

            assignments_out.append({
                "course": course_name,
                "assignment": assignment.get("name", "Untitled Assignment"),
                "due_at": due_at,
                "points": assignment.get("points_possible")
            })

    assignments_out.sort(key=lambda x: x["due_at"])
    return assignments_out


def get_urgency_label(due_at, now):
    delta = due_at - now

    if delta.total_seconds() < 0:
        return red("OVERDUE")
    elif delta <= timedelta(hours=24):
        return red("DUE TODAY")
    elif delta <= timedelta(days=3):
        return yellow("SOON")
    else:
        return green("UPCOMING")


def print_assignments(assignments):
    if not assignments:
        print(cyan("No assignments matched your filters."))
        return

    now = datetime.now(timezone.utc)

    print(cyan("\nUpcoming Assignments"))
    print("=" * 95)
    print(f"{'Due Date':<22} {'Urgency':<12} {'Course':<30} {'Assignment':<25}")
    print("-" * 95)

    for item in assignments:
        due_local = item["due_at"].astimezone()
        due_str = due_local.strftime("%Y-%m-%d %I:%M %p")
        urgency = get_urgency_label(item["due_at"], now)

        course = item["course"][:28]
        assignment = item["assignment"][:23]

        print(f"{due_str:<22} {urgency:<12} {course:<30} {assignment:<25}")

    print("=" * 95)
    print(f"Total assignments: {len(assignments)}\n")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Canvas Assignment Tracker - list upcoming assignments across your Canvas courses."
    )
    parser.add_argument(
        "--days",
        type=int,
        default=14,
        help="Show assignments due within the next N days (default: 14)"
    )
    parser.add_argument(
        "--course",
        type=str,
        help="Filter assignments by course name substring"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Show all future assignments instead of limiting by --days"
    )
    parser.add_argument(
        "--include-past",
        action="store_true",
        help="Include overdue assignments too"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    base_url, token = load_config()

    headers = {
        "Authorization": f"Bearer {token}"
    }

    print(cyan("Loading courses from Canvas..."))
    courses = get_courses(base_url, headers)

    if not courses:
        print(yellow("No courses were returned by Canvas."))
        sys.exit(0)

    print(cyan(f"Found {len(courses)} courses. Loading assignments..."))

    days = None if args.all else args.days

    assignments = build_assignment_list(
        base_url=base_url,
        headers=headers,
        courses=courses,
        days=days,
        course_filter=args.course,
        include_past=args.include_past
    )

    print_assignments(assignments)


if __name__ == "__main__":
    main()
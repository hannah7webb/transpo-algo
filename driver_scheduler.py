# driver_scheduler.py
import gspread
from google.oauth2.service_account import Credentials
import random

def run_driver_schedule():
    # ---------------------
    # 1️⃣ Authenticate & Open Sheet
    # ---------------------
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]

    creds = Credentials.from_service_account_file("credentials.json", scopes=scopes)
    client = gspread.authorize(creds)
    sheet = client.open("NU Crew Transportation").sheet1

    # ---------------------
    # 2️⃣ Read Availability Data
    # ---------------------
    data = sheet.get_all_values()
    for i, row in enumerate(data):
        if "Drivers" in row:
            header_row_index = i
            break

    headers = data[header_row_index][:7]
    rows = [row for row in data[header_row_index + 1:] if row[:7] and row[0]]
    drivers = [dict(zip(headers, row[:7])) for row in rows]

    days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"]

    # ---------------------
    # 3️⃣ Build Availability
    # ---------------------
    availability = {day: [] for day in days}
    for driver in drivers:
        for day in days:
            if driver.get(day, "").upper() == "TRUE":
                availability[day].append(driver["Drivers"])

    # ---------------------
    # 4️⃣ Generate Weekly Schedule
    # ---------------------
    weekly_schedule = {day: [] for day in days}
    driver_assignments = {d["Drivers"]: [] for d in drivers}

    for day_index, day in enumerate(days):
        candidates = availability[day].copy()
        random.shuffle(candidates)
        assigned_today = []

        # First pass: avoid consecutive days if possible
        for driver in candidates:
            if len(assigned_today) >= 7:
                break
            if day_index > 0 and driver in weekly_schedule[days[day_index - 1]]:
                continue
            assigned_today.append(driver)
            driver_assignments[driver].append(day)

        # Second pass: fill remaining slots ignoring consecutive rule
        for driver in candidates:
            if len(assigned_today) >= 7:
                break
            if driver not in assigned_today:
                assigned_today.append(driver)
                driver_assignments[driver].append(day)

        # Fill with "⚠️ Driver Needed!" if fewer than 7 drivers
        while len(assigned_today) < 7:
            assigned_today.append("⚠️ Driver Needed!")

        weekly_schedule[day] = assigned_today

    # ---------------------
    # 5️⃣ Ensure Every Driver Drives At Least Once
    # ---------------------
    unassigned_drivers = [d for d, days_assigned in driver_assignments.items() if len(days_assigned) == 0]
    for driver in unassigned_drivers:
        for day_index, day in enumerate(days):
            if driver in availability[day] and "⚠️ Driver Needed!" in weekly_schedule[day]:
                empty_index = weekly_schedule[day].index("⚠️ Driver Needed!")
                weekly_schedule[day][empty_index] = driver
                driver_assignments[driver].append(day)
                break

    # ---------------------
    # 6️⃣ Write Schedule Vertically (Batch Update)
    # ---------------------
    start_row = header_row_index + 2
    start_col = 8

    max_drivers = max(len(weekly_schedule[day]) for day in days)
    schedule_block = []
    for row_index in range(max_drivers):
        row = []
        for day in days:
            row.append(weekly_schedule[day][row_index])
        schedule_block.append(row)

    cell_range = gspread.utils.rowcol_to_a1(start_row, start_col) + ":" + \
                 gspread.utils.rowcol_to_a1(start_row + max_drivers - 1, start_col + len(days) - 1)
    sheet.update(cell_range, schedule_block)

    return weekly_schedule
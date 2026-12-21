from telegram import Update

import psycopg
from dotenv import load_dotenv
import os
from datetime import datetime
from pprint import pprint

load_dotenv()

conn = psycopg.connect(
    host = os.getenv("DB_HOST"),
    port = os.getenv("DB_PORT"),
    dbname = os.getenv("DB_NAME"),
    user = os.getenv("DB_USER"),
    password = os.getenv("DB_PASSWORD"),
    autocommit = True
)
if conn:
    print("Connected!")

cur = conn.cursor()
def select(user_tg_id):
    cur.execute("SELECT id, title, description, start_time, end_time, remind_before, recurrence "
              "FROM events WHERE user_id = %s "
              "ORDER BY start_time", (user_tg_id,))
    list = cur.fetchall()
    if not list:
        return "You have no events yet"

    recurrence_text = {"day": "Every day", "week": "Every week", "month": "Every month"}

    result = ""

    for event_id, title, description, start, end, remind, recurrence in list:
        when = start.strftime('%d.%m.%Y %H:%M')
        if end:
            when+= "-" + end.strftime('%H:%M')
        result += f"📌{title} (id {event_id})\n"
        result += f"📅 {when} \n"
        if description:
            result += f"📝 {description}\n"
        if recurrence:
            result += f"🔁 {recurrence_text.get(recurrence,recurrence)}\n"
        if remind:
            result += f"⏰ {remind} min before \n"
        result += "\n"
    return result

def event_exists(user_id, title, exlude_event_id = None):
    cur.execute("SELECT 1 FROM events WHERE user_id = %s AND title = %s AND id IS DISTINCT FROM %s",(user_id,title, exlude_event_id,))
    return cur.fetchone() is not None


def get_event_data(user_tg_id, event_id):
    cur.execute("SELECT id, title, description, start_time, end_time, remind_before, recurrence "
                "FROM events WHERE user_id = %s AND id = %s", (user_tg_id, event_id,))
    event = cur.fetchone()
    return event

def format_event(event):
    recurrence_text = {"day": "Every day", "week": "Every week", "month": "Every month"}

    result = ""

    event_id, title, description, start, end, remind, recurrence = event
    when = start.strftime('%d.%m.%Y %H:%M')
    if end:
        when += "-" + end.strftime('%H:%M')
    result += f"📌{title} (id {event_id})\n"
    result += f"📅 {when} \n"
    if description:
        result += f"📝 {description}\n"
    if recurrence:
        result += f"🔁 {recurrence_text.get(recurrence, recurrence)}\n"
    if remind:
        result += f"⏰ {remind} min before \n"
    result += "\n"
    return result

def get_event(user_tg_id, event_id):
    event = get_event_data(user_tg_id, event_id)
    if event is None:
        return None
    return format_event(event)

def add_event(user_id, title, start_time, description = None, end_time=None, remind_before=None,
              is_recurring=False, recurrence=None):
    cur.execute("INSERT INTO events(user_id, title, start_time, description, end_time, remind_before,"
              "is_recurring, recurrence) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (user_id, title, start_time,description, end_time, remind_before,is_recurring, recurrence))

def delete_event(id, user_tg_id):
    cur.execute("DELETE FROM events WHERE id = %s AND user_id = %s", (id,user_tg_id, ))

def edit_event(user_id, event_id, parameter_to_edit, new_value):
    allowed_parameters = {"title", "description", "start_time", "end_time",
                          "remind_before", "is_recurring", "recurrence"}
    if parameter_to_edit not in allowed_parameters:
        return False
    cur.execute(f"UPDATE events SET {parameter_to_edit} =%s WHERE user_id = %s AND id = %s", (new_value, user_id, event_id,))

def get_due_reminders():
    cur.execute("SELECT id, user_id, title, start_time FROM events "
    "WHERE remind_before IS NOT NULL AND reminded = False AND "
    "(start_time - remind_before * interval '1 minute')< now() AND start_time > now()")
    events = cur.fetchall()
    return events

def get_events_to_reschedule():
    cur.execute("SELECT id FROM events "
    "WHERE recurrence IS NOT NULL AND "
    "start_time <= now()")
    events = cur.fetchall()
    return events

def mark_reminded(event_id):
    cur.execute("UPDATE events SET reminded = True WHERE id = %s", (event_id, ))
def mark_not_reminded(event_id):
    cur.execute("UPDATE events SET reminded = False WHERE id = %s", (event_id, ))
def get_recurrence(event_id):
    cur.execute("SELECT recurrence FROM events WHERE id = %s", (event_id, ))
    row = cur.fetchone()
    return row[0]
def reschedule_event(event_id):
    recurrence = get_recurrence(event_id)
    if recurrence is None:
        return
    interval = f"1 {recurrence}"
    cur.execute("UPDATE events SET start_time = start_time + %s::interval, end_time = end_time + %s::interval WHERE id = %s", (interval, interval, event_id, ))
    mark_not_reminded(event_id)

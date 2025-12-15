from flask import Flask, render_template, redirect, request, flash, url_for
from database import init_db, db
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key=os.getenv("SECRET_KEY")

init_db(app)

def get_events():
    rows = db.session.execute(db.text("SELECT * FROM event"))
    events = []

    for row in rows:
        r = dict(row._mapping)
        start = r["start_time"]
        end = r["end_time"]
        r["hours"] = (end - start).total_seconds() / 3600
        events.append(r)

    return events

def get_upcoming_events(limit=6):
    events = get_events()
    now = datetime.now()

    upcoming_events = [
        e for e in events
    ]

    upcoming_events.sort(key=lambda e: e["start_time"])
    return upcoming_events[:limit]

def get_resources():
    items_resources = db.session.execute(db.text("SELECT * FROM resource"))
    return list(items_resources)

def get_allocations(from_date=None, to_date=None):
    sql = """
        SELECT
            r.resource_id,
            r.resource_name,
            r.resource_type,
            e.title,
            e.start_time,
            e.end_time
        FROM resource r
        LEFT JOIN eventresourceallocation era
            ON r.resource_id = era.resource_id
        LEFT JOIN event e
            ON era.event_id = e.event_id
    """

    params = {}

    if from_date and to_date:
        sql += """
            WHERE e.start_time < :to_date
              AND e.end_time > :from_date
        """
        params = {
            "from_date": from_date,
            "to_date": to_date
        }

    rows = db.session.execute(db.text(sql), params)

    allocations = {}
    for row in rows:
        r = dict(row._mapping)
        rid = r["resource_id"]

        if rid not in allocations:
            allocations[rid] = {
                "resource_id": rid,
                "resource_name": r["resource_name"],
                "resource_type": r["resource_type"].capitalize(),
                "allocations": [],
                "total_hours": 0
            }

        if r["title"]:
            allocations[rid]["allocations"].append({
                "title": r["title"],
                "start_time": r["start_time"],
                "end_time": r["end_time"]
            })

            if from_date and to_date:
                start = max(r["start_time"], from_date)
                end = min(r["end_time"], to_date)
                hours = (end - start).total_seconds() / 3600
                allocations[rid]["total_hours"] += hours

    return list(allocations.values())


def is_resource_available(resource_id, event_start, event_end):
    
    rows = db.session.execute(
        db.text("""
            SELECT
            r.resource_name,
            e.title,
            e.start_time,
            e.end_time
        FROM eventresourceallocation era
        JOIN event e
            ON era.event_id = e.event_id
        JOIN resource r
            ON era.resource_id = r.resource_id
        WHERE era.resource_id = :resource_id
          AND e.start_time < :new_end
          AND e.end_time > :new_start
        LIMIT 1
        """),
        {
            "resource_id": resource_id,
            "new_start": event_start,
            "new_end": event_end
        }
    ).fetchone()

    if rows:
        return dict(rows._mapping)

    return None



@app.route("/")
def dashbord():
    events = get_upcoming_events()
    events_count = len(events)
    resources = get_resources()
    resources_count = len(resources)
    return render_template("dashboard.html",events_count=events_count,resources_count=resources_count,events=events)


#events
@app.route("/events")
def events():
    events = get_events()
    return render_template("events.html",events=events)

@app.route("/events/add", methods=["GET", "POST"])
def add_event():
    
    if request.method == "POST":
        title = request.form.get("title")
        start_time = request.form.get("start-time")
        end_time = request.form.get("end-time")
        description = request.form.get("description")

        if not title or not start_time or not end_time:
            flash("All required fields must be filled.", "danger")
            return redirect(url_for("add_event"))
        
        start_dt = datetime.fromisoformat(start_time)
        end_dt = datetime.fromisoformat(end_time)
        
        if start_dt >= end_dt:
            flash("Start time must be before end time.","danger")
            return redirect(url_for("add_event"))
        
        db.session.execute(
            db.text("""
                INSERT INTO event (title, start_time, end_time, description)
                VALUES (:title, :start_time, :end_time, :description)
            """),
            {
                "title": title,
                "start_time": start_dt,
                "end_time": end_dt,
                "description": description
            }
        )

        db.session.commit()
        flash("Event created. Now allocate resources (optional).", "success")
        return redirect(url_for("allocate"))

    return render_template("add_event.html")

@app.route("/events/edit/<int:event_id>", methods=["GET", "POST"])
def edit_event(event_id):

    event = db.session.execute(
        db.text("SELECT * FROM event WHERE event_id=:id"),
        {"id": event_id}
    ).fetchone()

    if not event:
        flash("Event not found", "danger")
        return redirect(url_for("events"))

    if request.method == "POST":
        title = request.form.get("title")
        start = datetime.fromisoformat(request.form.get("start-time"))
        end = datetime.fromisoformat(request.form.get("end-time"))
        description = request.form.get("description")

        if start >= end:
            flash("Invalid time range", "danger")
            return redirect(request.url)

        db.session.execute(
            db.text("""
                UPDATE event
                SET title=:title, start_time=:start, end_time=:end, description=:desc
                WHERE event_id=:id
            """),
            {
                "title": title,
                "start": start,
                "end": end,
                "desc": description,
                "id": event_id
            }
        )
        db.session.commit()
        flash("Event updated.", "event_success")
        return redirect(url_for("events"))

    return render_template("edit_event.html", event=event)

@app.route("/events/delete/<int:eid>", methods=["POST"])
def delete_event(eid):

    db.session.execute(
        db.text("DELETE FROM event WHERE event_id = :event_id"), 
        {"event_id": eid}
    )

    db.session.commit()
    flash("Event deleted.", "event_delete")
    return redirect(url_for("events"))


#resources
@app.route("/resources")
def resources():
    resources = get_allocations()
    return render_template("resources.html", resources=resources)

@app.route("/resources/add", methods=["GET","POST"])
def add_resource():

    if request.method == "POST":
        resource_name = request.form.get("resource-name")
        resource_type = request.form.get("resource-type")

        if not resource_name or not resource_type:
            flash("All required fields must be filled.", "resource-danger")
            return redirect(url_for("add_resources"))
        
        db.session.execute(
            db.text("""
                INSERT INTO resource (resource_name, resource_type)
                VALUES (:resource_name, :resource_type)
            """),
            {
                "resource_name": resource_name,
                "resource_type": resource_type
            }
        )

        db.session.commit()
        flash("Resource added.", "resource-success")
        return redirect(url_for("resources"))

    return render_template("add_resource.html")

@app.route("/resources/edit/<int:rid>", methods=["GET", "POST"])
def edit_resource(rid):

    resource = db.session.execute(
        db.text("SELECT * FROM resource WHERE resource_id=:id"),
        {"id": rid}
    ).fetchone()

    if not resource:
        flash("Resource not found", "resource-danger")
        return redirect(url_for("resources"))

    if request.method == "POST":
        name = request.form.get("resource-name")
        rtype = request.form.get("resource-type")

        db.session.execute(
            db.text("""
                UPDATE resource
                SET resource_name=:name, resource_type=:type
                WHERE resource_id=:id
            """),
            {
                "name": name,
                "type": rtype,
                "id": rid
            }
        )
        db.session.commit()
        flash("Resource updated.", "resource-success")
        return redirect(url_for("resources"))

    return render_template("edit_resource.html", resource=resource)


@app.route("/resources/delete/<int:rid>", methods=["POST"])
def delete_resource(rid):

    db.session.execute(
        db.text("DELETE FROM resource WHERE resource_id = :resource_id"),
        {
            "resource_id": rid
        }
    )

    db.session.commit()
    flash("Resource deleted.", "resource-info")
    return redirect(url_for("resources"))

@app.route("/allocate", methods=["GET", "POST"])
def allocate():
    events = get_events()
    resources = get_resources()
    if request.method == "POST":
        resource_ids = request.form.getlist("resource-ids[]")
        resource_ids = list(map(int, resource_ids))
        event_id = request.form.get("event-id")
        
        event_row = db.session.execute(
            db.text("""
                SELECT start_time, end_time 
                FROM event
                WHERE event_id = :event_id
            """),
            {"event_id": event_id}
        ).fetchone()
        
        event_start = event_row.start_time
        event_end = event_row.end_time

        for rid in resource_ids:
            conflict = is_resource_available(rid, event_start, event_end)

            if conflict:
                flash(f"Resource conflict: {conflict['resource_name']} already allocated to "
                    f"{conflict['title']} "
                    f"({conflict['start_time']} – {conflict['end_time']})","danger"
                )
                return redirect(url_for("allocate"))
            
        for rid in resource_ids:
            db.session.execute(
                db.text("""
                    INSERT INTO eventresourceallocation (event_id, resource_id)
                    VALUES (:event_id, :resource_id)
                """),
                {
                    "event_id": event_id,
                    "resource_id": rid
                }
            )
        
        db.session.commit()
        flash("Resources allocated.", "success")
        return redirect(url_for("resources"))
    return render_template("allocate.html", events=events, resources=resources)

@app.route("/report", methods=["GET", "POST"])
def report():
    report_data = []
    from_date = to_date = None

    if request.method == "POST":
        from_date = datetime.fromisoformat(request.form.get("from"))
        to_date = datetime.fromisoformat(request.form.get("to"))
        if from_date >= to_date:
            flash("From date must be before To date", "danger")
            return redirect(url_for("report"))
        report_data = get_allocations(from_date, to_date)

    return render_template("report.html", report=report_data)


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)
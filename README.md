# Event Scheduling & Resource Allocation System

## Overview
This is a Flask-based web application that allows organizations to schedule events and manage shared resources such as rooms, instructors, and equipment. The system ensures that resources are not double-booked during overlapping time periods and provides a resource utilization report based on a selected date range.

---

## Features
- Create, edit, and delete events
- Create, edit, and delete resources
- Allocate multiple resources to events
- Automatic conflict detection for overlapping schedules
- Resource utilization report with total usage hours
- Admin-style dashboard for quick overview

---

## Tech Stack
- Python
- Flask
- SQLAlchemy (Core / Raw SQL)
- MySQL
- HTML, CSS, Bootstrap
- dotenv for environment variable management

---

## Project Structure

```text
event-scheduling-resource-allocation-system/
│
├── app.py
├── database.py
├── .env
├── requirements.txt
├── README.md
│
├── screenshots/
│   ├── dashboard.png
│   ├── events.png
│   ├── resources.png
│   ├── allocate.png
│   ├── conflict.png
│   └── report.png
│
├── templates/
│   ├── dashboard.html
│   ├── events.html
│   ├── add_event.html
│   ├── edit_event.html
│   ├── resources.html
│   ├── add_resource.html
│   ├── edit_resource.html
│   ├── allocate.html
│   └── report.html
│
└── static/
```

---

## Database Design

### Event Table
| Column | Description |
|------|------------|
| event_id | Primary key |
| title | Event title |
| start_time | Event start datetime |
| end_time | Event end datetime |
| description | Event details |

### Resource Table
| Column | Description |
|------|------------|
| resource_id | Primary key |
| resource_name | Resource name |
| resource_type | Room, Instructor, or Equipment |

### EventResourceAllocation Table
| Column | Description |
|------|------------|
| allocation_id | Primary key |
| event_id | Foreign key to Event |
| resource_id | Foreign key to Resource |

---

## Conflict Detection Logic
Before allocating a resource to an event, the system checks whether the resource is already allocated to another event whose time range overlaps.

Overlap condition used:
```
existing_event.start_time < new_event.end_time
AND
existing_event.end_time > new_event.start_time
```


If a conflict is detected, allocation is blocked and a detailed message is shown to the user.

---

## Resource Utilization Report
Users can select a start date and end date to generate the report.  
The report shows:
- Total hours each resource is utilized within the selected date range
- Events allocated to each resource

Partial overlaps are handled by calculating only the overlapping duration.

---

## Dashboard
The dashboard provides:
- Total number of events
- Total number of resources
- List of upcoming events

---

## Screenshots

### Dashboard
![Dashboard](screenshots/dashboard.png)

### Events Management
![Events](screenshots/events.png)

### Resources Management
![Resources](screenshots/resources.png)

### Resource Allocation
![Allocation](screenshots/allocate.png)

### Conflict Detection
![Conflict](screenshots/conflict.png)

### Resource Utilization Report
![Report](screenshots/report.png)

---

## Demo Video

https://drive.google.com/file/d/1B1STo3ZN-rAxB4ST7m19JEj4nc5HOd1D/view?usp=sharing

---

## How to Run Locally

#### 1. Clone the repository
```bash
git clone https://github.com/Kousigaraj/event-scheduling-resource-allocation-system.git
cd event-scheduling-resource-allocation-system
```

#### 2. Create Virtual Environment
```bash
python -m venv .venv
.venv\Scripts\activate    # Windows
source .venv/bin/activate # Linux / Mac
```

#### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

#### 4. Configure Environment Variables

Create a .env file:
```bash
DATABASE_URI=your_database_uri
SECRET_KEY=your_secret_key
```

Update database credentials in database.py if required.

#### 5. Run the Application
```bash
python app.py
```

Open browser:
```bash
http://127.0.0.1:5000
```

## Author
Kousigaraj
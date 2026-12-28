# Employee Leave Management System

A modular backend API built with **Python**, **FastAPI**, **Pydantic**, **MongoDB (PyMongo)**, and **JWT** to manage employee records, authentication, leave applications, manager approval workflows, leave balance tracking, and role-based access control.

## Tech Stack
* **Framework:** FastAPI
* **Validation:** Pydantic
* **Server:** Uvicorn
* **Database:** MongoDB (PyMongo)
* **Authentication & Security:** JWT (`PyJWT`) & `Passlib` (`bcrypt`)
* **Architecture:** Modular Routers, FastAPI Dependency Injection (`Depends`), & Role-Based Access Control (RBAC)

## Project Structure
```text
├── src/
│   ├── __init__.py
│   ├── database.py              # MongoDB connection & reusable DB/collection dependencies
│   ├── main.py                  # FastAPI application entry point & lifespan management
│   ├── auth/
│   │   ├── dependencies.py      # Current-user & role-based authorization dependencies
│   │   └── security.py          # Password hashing & JWT token generation/validation
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py              # Registration (with balance init), login, & current-user routes
│   │   ├── employees.py         # Role-protected Employee CRUD routes
│   │   ├── health.py            # API & database health check route
│   │   ├── leaves.py            # Leave application, overlap checks, cancellation, & balance routes
│   │   └── managers.py          # Manager team approval & rejection routes
│   └── schemas/
│       ├── __init__.py
│       ├── auth.py              # Auth request/response & token Pydantic models
│       ├── employee.py          # Employee CRUD Pydantic data models
│       └── leaves.py            # Leave request, duration, rejection, & leave balance models
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup & Installation

1. **Create and activate the Anaconda environment:**
   ```bash
   conda create -n leave_mgmt python=3.10 -y
   conda activate leave_mgmt
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Start MongoDB:**
   * Ensure **MongoDB Community Server** is running locally on `mongodb://localhost:27017/` (or update `MONGO_URI` in `src/database.py` with your MongoDB Atlas URI).
   * The `leave_management` database and `employees`, `leave_requests`, and `leave_balances` collections are configured automatically.

4. **Run the development server:**
   ```bash
   uvicorn src.main:app --reload --host 127.0.0.1
   ```
   *(If port 8000 is restricted on Windows, append `--port 8080`.)*

5. **Access Interactive API Docs:**
   * Swagger UI: `http://127.0.0`
   * ReDoc: `http://127.0.0`

## Key Features & Business Rules
* **Role-Based Access Control (RBAC):** Supports `employee`, `manager`, and `admin` roles with strict endpoint-level permission checks.
* **Leave Types & Durations:** Supports `casual`, `sick`, and `earned` leaves across `full_day` (`1.0` day/day), `first_half` (`0.5` day), and `second_half` (`0.5` day) durations.
* **Smart Overlap Detection:** Blocks conflicting `pending` or `approved` leave requests while allowing a `first_half` and `second_half` leave on the same date.
* **Leave Balance Lifecycle:** Initializes `5.0` sick, `7.0` casual, and `12.0` earned days upon registration. Submitting a request reserves the days against pending requests without deducting the stored balance; cancelling or rejecting releases the reservation, and manager approval atomically deducts the days from `leave_balances`.
* **Self-Approval Prevention:** Managers cannot approve or reject their own leave requests.

## API Endpoints

### Health & Authentication

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Public | Check API server and MongoDB connection status |
| `POST` | `/auth/register` | Public | Register a user (`employee`, `manager`, or `admin`), optionally assign `manager_id`, and initialize leave balances |
| `POST` | `/auth/login` | Public | Authenticate credentials and receive a Bearer JWT access token |
| `GET` | `/auth/me` | Any Active User | Retrieve the currently logged-in user's profile |

### Employee Management (Role-Protected)

| Method | Endpoint | Allowed Role(s) | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/employees/` | `admin` | Create a new employee record in MongoDB |
| `GET` | `/employees/` | `admin`, `manager` | Admins view all employees; managers view their direct reports |
| `GET` | `/employees/{employee_id}` | Owner, Direct Manager, `admin` | Retrieve a single employee profile by MongoDB `ObjectId` |
| `PUT` | `/employees/{employee_id}` | `admin` | Update an existing employee by MongoDB `ObjectId` |
| `DELETE` | `/employees/{employee_id}` | `admin` | Delete an employee by MongoDB `ObjectId` |

### Leave Management & Balances (Role-Protected)

| Method | Endpoint | Allowed Role(s) | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/leaves` | Any Active User | Submit a leave request (`full_day`, `first_half`, `second_half`), validate overlaps, and reserve against available balance |
| `GET` | `/leaves/balances/me` | Any Active User | Retrieve the current user's `sick`, `casual`, and `earned` leave balances |
| `GET` | `/leaves/my-requests` | Any Active User | Retrieve all leave requests submitted by the current user |
| `GET` | `/leaves/team` | `manager` | View all leave requests submitted by the manager's direct reports |
| `GET` | `/leaves` | `admin` | View all leave requests across the organization |
| `GET` | `/leaves/{leave_id}` | Owner, Direct Manager, `admin` | View details of a specific leave request |
| `PATCH` | `/leaves/{leave_id}/cancel` | Request Owner | Cancel a `pending` leave request |

### Manager Approvals (Role-Protected)

| Method | Endpoint | Allowed Role(s) | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/manager/leaves/pending` | `manager` | View all `pending` leave requests from direct reports |
| `PATCH` | `/manager/leaves/{leave_id}/approve` | Direct Manager | Approve a direct report's `pending` leave request and atomically deduct leave balance |
| `PATCH` | `/manager/leaves/{leave_id}/reject` | Direct Manager | Reject a direct report's `pending` leave request with a mandatory `rejection_reason` |

## Testing Workflow in Swagger UI
1. Open **`http://127.0.0`**.
2. Register a `manager`, an `employee` (passing the manager's `id` as `manager_id`), and an `admin` via **`POST /auth/register`**.
3. Click the **Authorize** button at the top right, log in with an email as **`username`** and password, and test leave submission, cancellation, and manager approval/rejection workflows across accounts.

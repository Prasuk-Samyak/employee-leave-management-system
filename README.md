# Employee Leave Management System

A backend API built with **Python**, **FastAPI**, **Pydantic**, **MongoDB (PyMongo)**, and **JWT** to manage employee records and leave requests.

## Tech Stack
* **Framework:** FastAPI
* **Validation:** Pydantic
* **Server:** Uvicorn
* **Database:** MongoDB (PyMongo) *(Upcoming)*
* **Authentication:** JWT *(Upcoming)*

## Project Structure
```text
├── src/
│   ├── __init__.py
│   ├── database.py          # MongoDB connection & collections setup
│   ├── main.py              # FastAPI application entry point & lifespan management
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── employees.py     # Employee CRUD routes (MongoDB-backed)
│   │   └── health.py        # API & database health check route
│   └── schemas/
│       ├── __init__.py
│       └── employee.py      # Pydantic data models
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

 **Start MongoDB:**
   * Ensure **MongoDB Community Server** is running locally on `mongodb://localhost:27017` (or update `MONGO_URI` in `src/database.py` with your MongoDB Atlas URI).
   * The `leave_management` database and `employees`, `leave_requests`, and `leave_balances` collections are configured automatically.

3. **Run the development server:**
   ```bash
   uvicorn src.main:app --reload --host 127.0.0.1
   ```
   *(If port 8000 is restricted on Windows, append `--port 8080`.)*

4. **Access Interactive API Docs:**
   * Swagger UI: `http://127.0.0`
   * ReDoc: `http://127.0.0`

## Task 1 Endpoints (Employee CRUD)

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Check API server and MongoDB connection status |
| `POST` | `/employees/` | Create a new employee in MongoDB |
| `GET` | `/employees/` | Retrieve all employees from MongoDB |
| `GET` | `/employees/{employee_id}` | Retrieve a single employee by MongoDB `ObjectId` |
| `PUT` | `/employees/{employee_id}` | Update an existing employee by MongoDB `ObjectId` |
| `DELETE` | `/employees/{employee_id}` | Delete an employee by MongoDB `ObjectId` |

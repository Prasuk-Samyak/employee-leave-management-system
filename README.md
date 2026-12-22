# Employee Leave Management System

A modular backend API built with **Python**, **FastAPI**, **Pydantic**, **MongoDB (PyMongo)**, and **JWT** to manage employee records, authentication, and role-based access control.

## Tech Stack
* **Framework:** FastAPI
* **Validation:** Pydantic
* **Server:** Uvicorn
* **Database:** MongoDB (PyMongo)
* **Authentication & Security:** JWT (`PyJWT`) & `Passlib` (`bcrypt`)
* **Architecture:** Modular Routers & FastAPI Dependency Injection (`Depends`)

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
│   │   ├── auth.py              # Registration, login, and current-user endpoints
│   │   ├── employees.py         # Role-protected Employee CRUD routes
│   │   └── health.py            # API & database health check route
│   └── schemas/
│       ├── __init__.py
│       ├── auth.py              # Auth request/response & token Pydantic models
│       └── employee.py          # Employee CRUD Pydantic data models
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

## API Endpoints

### Health & Authentication

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Public | Check API server and MongoDB connection status |
| `POST` | `/auth/register` | Public | Register a new user (`employee`, `hr`, or `admin`) with hashed password |
| `POST` | `/auth/login` | Public | Authenticate credentials and receive a Bearer JWT access token |
| `GET` | `/auth/me` | Authenticated | Retrieve the currently logged-in user's profile |

### Employee Management (Protected)

| Method | Endpoint | Required Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/employees/` | `admin`, `hr` | Create a new employee record in MongoDB |
| `GET` | `/employees/` | Any Active User | Retrieve all employees from MongoDB |
| `GET` | `/employees/{employee_id}` | Any Active User | Retrieve a single employee by MongoDB `ObjectId` |
| `PUT` | `/employees/{employee_id}` | `admin`, `hr` | Update an existing employee by MongoDB `ObjectId` |
| `DELETE` | `/employees/{employee_id}` | `admin` | Delete an employee by MongoDB `ObjectId` |

## Testing Authentication in Swagger UI
1. Open **`http://127.0.0`**.
2. Call **`POST /auth/register`** to create an account (choose `"admin"` if testing restricted endpoints).
3. Click the **Authorize** button at the top right, enter your registered email as **`username`** and your password, and click **Authorize**.
4. Test protected endpoints like **`GET /auth/me`**, **`GET /employees/`**, and **`DELETE /employees/{employee_id}`**.

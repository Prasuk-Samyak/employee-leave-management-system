from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

MONGO_URI = "mongodb://localhost:27017/"

client = MongoClient(MONGO_URI)
db = client["leave_management"]

# Reusable Database Dependency
def get_db() -> Database:
    return db

# Reusable Collection Dependencies
def get_employees_collection() -> Collection:
    return db["employees"]

def get_leave_requests_collection() -> Collection:
    return db["leave_requests"]

def get_leave_balances_collection() -> Collection:
    return db["leave_balances"]

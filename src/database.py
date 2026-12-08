from pymongo import MongoClient

MONGO_URI = "mongodb://localhost:27017/"

client = MongoClient(MONGO_URI)

db = client["leave_management"]

# collections
employees_collection = db["employees"]
leave_requests_collection = db["leave_requests"]
leave_balances_collection = db["leave_balances"]

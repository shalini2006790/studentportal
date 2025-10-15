from builtins import Exception
from database import users_collection

def register_user(user):
    existing = users_collection.find_one({"username": user.username})
    if existing:
        return {"message": "Username already exists"}
    users_collection.insert_one({"username": user.username, "password": user.password, "role": user.role})
    return {"message": "User registered successfully"}

def login_user(data):
    user = users_collection.find_one({"username": data.username, "password": data.password})
    if not user:
        raise Exception("Invalid username or password")
    return {"username": user["username"], "role": user["role"]}

def get_current_user(username):
    user = users_collection.find_one({"username": username})
    if not user:
        raise Exception("User not found")
    return user
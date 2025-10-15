from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["student_record_manager"]

users_collection = db["users"]
students_collection = db["students"]
complaints_collection = db["complaints"]

def student_serializer(student) -> dict:
    return {
        "id": student.get("id"),
        "name": student.get("name"),
        "age": student.get("age"),
        "grade": student.get("grade"),
        "phone_number": student.get("phone_number"),
        "class_name": student.get("class_name"),
        "username": student.get("username", None),
        "_id": str(student.get("_id")),
        "created_at": student.get("created_at").isoformat() if student.get("created_at") else None,
        "updated_at": student.get("updated_at").isoformat() if student.get("updated_at") else None
    }
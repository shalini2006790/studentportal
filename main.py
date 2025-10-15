from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from datetime import datetime
from database import students_collection, student_serializer, users_collection, complaints_collection
from models import StudentWithUser, UserLogin, User, StudentUpdate, Complaint, ComplaintUpdate
from auth import register_user, login_user, get_current_user
from sms_service import send_sms  # <-- import the SMS function

app = FastAPI(title="Student Record Manager")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/")
def landing():
    return RedirectResponse(url="/docs")

@app.post("/register")
def register(user: User):
    return register_user(user)

@app.post("/login")
def login(data: UserLogin):
    try:
        user = login_user(data)
        return {
            "message": "Login successful",
            "username": user["username"],
            "role": user["role"]
        }
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

@app.post("/students")
def add_student(data: StudentWithUser):
    try:
        user = get_current_user(data.username)
        if user["role"] != "admin":
            raise HTTPException(status_code=403, detail="Only admin can add students")

        student_doc = {
            "id": str(data.id),
            "name": data.name,
            "age": data.age,
            "grade": data.grade,
            "class_name": data.class_name,
            "phone": data.phone or "",  # <-- phone number field (default empty string)
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        students_collection.insert_one(student_doc)
        return {"message": "Student added", "id": data.id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/students")
def get_all_students(skip: int = 0, limit: int = 10):
    students = (
        students_collection.find()
        .sort("created_at", -1)
        .skip(skip)
        .limit(limit)
    )
    
    results = []
    for student in students:
        student_data = student_serializer(student)
        complaint = complaints_collection.find_one({"student_id": student.get("id")})
        student_data["complaints"] = complaint.get("complaint_text", "No") if complaint else "No"
        results.append(student_data)
    
    return results

@app.get("/students/{student_id}")
def get_student(student_id: str):
    student = students_collection.find_one({"id": student_id})
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return student_serializer(student)

@app.put("/students/{student_id}")
def update_student(student_id: str, data: StudentUpdate):
    update_fields = {}

    if data.name is not None:
        update_fields["name"] = data.name
    if data.age is not None:
        update_fields["age"] = data.age
    if data.grade is not None:
        update_fields["grade"] = data.grade
    if data.class_name is not None:
        update_fields["class_name"] = data.class_name
    if getattr(data, "phone", None):
        update_fields["phone"] = data.phone

    update_fields["updated_at"] = datetime.utcnow()

    result = students_collection.update_one(
        {"id": student_id},
        {"$set": update_fields}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Student not found")

    return {"message": "Student updated"}

@app.delete("/students/{student_id}")
def delete_student(student_id: str, username: str = Query(...)):
    user = users_collection.find_one({"username": username})
    if not user or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Unauthorized")

    result = students_collection.delete_one({"id": student_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Student not found")

    return {"message": f"Student with ID {student_id} deleted successfully"}

@app.get("/students/search/{query}")
def search_students(query: str):
    try:
        students = students_collection.find({
            "$or": [{"id": query}, {"name": query}]
        })
        results = []
        for student in students:
            student_data = student_serializer(student)
            complaint = complaints_collection.find_one({"student_id": student.get("id")})
            student_data["complaints"] = complaint.get("complaint_text", "No") if complaint else "No"
            results.append(student_data)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/complaints")
def add_complaint(data: Complaint):
    try:
        user = get_current_user(data.username)
        if user["role"] != "admin":
            raise HTTPException(status_code=403, detail="Only admin can add complaints")
        
        student = students_collection.find_one({"id": data.student_id})
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")
        
        existing_complaint = complaints_collection.find_one({"student_id": data.student_id})
        if existing_complaint:
            raise HTTPException(status_code=400, detail="Complaint already exists for this student")
        
        complaint_doc = {
            "student_id": data.student_id,
            "complaint_text": data.complaint_text,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        complaints_collection.insert_one(complaint_doc)

        # Send SMS automatically after complaint is added
        if student.get("phone"):
            try:
                send_sms(student["phone"], student["name"], student["grade"], data.complaint_text)
            except Exception as e:
                print(f"SMS failed: {e}")

        return {"message": "Complaint added successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/complaints/{student_id}")
def update_complaint(student_id: str, data: ComplaintUpdate):
    try:
        user = get_current_user(data.username)
        if user["role"] != "admin":
            raise HTTPException(status_code=403, detail="Only admin can update complaints")
        
        result = complaints_collection.update_one(
            {"student_id": student_id},
            {"$set": {"complaint_text": data.complaint_text, "updated_at": datetime.utcnow()}}
        )
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Complaint not found for this student")
        
        # Send SMS after complaint is updated
        student = students_collection.find_one({"id": student_id})
        if student and student.get("phone"):
            try:
                send_sms(student["phone"], student["name"], student["grade"], data.complaint_text)
            except Exception as e:
                print(f"SMS failed: {e}")

        return {"message": "Complaint updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Optional: standalone endpoint for sending SMS manually from frontend
@app.post("/send_sms")
def send_sms_endpoint(payload: dict):
    phone_number = payload.get("phone_number")
    student_name = payload.get("student_name")
    grade = payload.get("grade")
    complaint_text = payload.get("complaint_text")
    if not all([phone_number, student_name, grade, complaint_text]):
        raise HTTPException(status_code=400, detail="Missing fields for SMS")
    try:
        send_sms(phone_number, student_name, grade, complaint_text)
        return {"message": "SMS sent"}
    except Exception:
        return {"message": "SMS failed"}

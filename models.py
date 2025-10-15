from pydantic import BaseModel, Field
from typing import Optional

# -------------------------
# User Models
# -------------------------
class User(BaseModel):
    username: str
    password: str
    role: str = Field(default="user")  # default role is "user"

class UserLogin(BaseModel):
    username: str
    password: str

# -------------------------
# Student Models
# -------------------------
class StudentWithUser(BaseModel):
    id: str
    name: str
    age: int
    grade: str
    class_name: str
    phone: Optional[str] = None  # optional phone number
    username: str  # to check admin user

class StudentUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    grade: Optional[str] = None
    class_name: Optional[str] = None
    phone: Optional[str] = None

# -------------------------
# Complaint Models
# -------------------------
class Complaint(BaseModel):
    student_id: str
    complaint_text: str
    username: str  # admin username performing the action

class ComplaintUpdate(BaseModel):
    complaint_text: str
    username: str  # admin username performing the action

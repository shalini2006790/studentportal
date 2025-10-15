import os
import requests
from dotenv import load_dotenv

load_dotenv()

AUTH_KEY = os.getenv("SMS_AUTH_KEY")
SENDER_ID = os.getenv("SENDER_ID", "SCHOOL")
ROUTE = os.getenv("ROUTE", "Transactional")

def send_sms(phone_number: str, student_name: str, grade: str, complaint_text: str):
    """
    Sends SMS via MSG91 with student details and complaint.
    """
    message = f"Hello Parent,\nStudent: {student_name}\nGrade: {grade}\nComplaint: {complaint_text}"

    url = "https://api.msg91.com/api/sendhttp.php"

    params = {
        "authkey": AUTH_KEY,
        "mobiles": phone_number,
        "message": message,
        "sender": SENDER_ID,
        "route": 4,  # transactional
        "country": 91
    }

    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        print("SMS sent:", response.text)
        return True
    except Exception as e:
        print("SMS sending error:", e)
        return False

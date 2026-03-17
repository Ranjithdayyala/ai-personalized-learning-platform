import sys
from db import get_db

db = get_db()
print("Connected to DB.")

try:
    print("Testing user insertion...")
    db.users.insert_one({
        "name": "Test Script",
        "email": "script@example.com",
        "password": "hashed_password",
        "contact": "+919876543210",
        "dob": "2000-01-01",
        "gender": "Male",
        "education": "Test"
    })
    print("User inserted!")
    
    print("Testing profile insertion...")
    user = db.users.find_one({"email": "script@example.com"})
    db.profiles.insert_one({
        "user_id": str(user["_id"]),
        "skills": [],
        "completed_courses": [],
        "learning_interests": []
    })
    print("Profile inserted!")

except Exception as e:
    print(f"ERROR: {e}")
    sys.exit(1)
    
db.users.delete_one({"email": "script@example.com"})
print("Test completed successfully.")

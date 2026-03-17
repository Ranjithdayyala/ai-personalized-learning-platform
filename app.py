from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify # type: ignore
from werkzeug.security import generate_password_hash, check_password_hash # type: ignore
from bson.objectid import ObjectId # type: ignore
from db import get_db # type: ignore
import ai_engine # type: ignore

app = Flask(__name__)
app.secret_key = "super_secret_ai_learning_key_2026"
db = get_db()

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        
        country_code = request.form.get("country_code")
        phone = request.form.get("phone")
        dob = request.form.get("dob")
        gender = request.form.get("gender")
        education = request.form.get("education")
        if education == "Other":
            education = request.form.get("other_education")
        
        if password != confirm_password:
            flash("Passwords do not match", "error")
            return redirect(url_for("register"))
        
        if db.users.find_one({"email": email}):
            flash("Email already registered", "error")
            return redirect(url_for("register"))
            
        # USER REQUESTED INSECURE PLAINTEXT PASSWORDS FOR VISIBILITY IN MONGODB
        db.users.insert_one({
            "name": name,
            "email": email,
            "password": password,
            "contact": f"{country_code}{phone}",
            "dob": dob,
            "gender": gender,
            "education": education
        })
        
        # Initialize an empty profile for the student
        user = db.users.find_one({"email": email})
        db.profiles.insert_one({
            "user_id": str(user["_id"]),
            "skills": [],
            "enrolled_courses": [],
            "learning_interests": []
        })
        
        flash("Registration successful. Please login.", "success")
        return redirect(url_for("index"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identifier = request.form.get("identifier")
        password = request.form.get("password")
        
        user = db.users.find_one({
            "$or": [
                {"email": identifier},
                {"contact": {"$regex": identifier}}
            ]
        })
        # Verifying against raw plaintext password
        if user and user.get("password") == password:
            session["user_id"] = str(user["_id"])
            session["name"] = user["name"]
            # Redirect linearly to Profile setup
            return redirect(url_for("profile"))
            
        flash("Invalid credentials. Please try again.", "error")
        return redirect(url_for("login"))
        
    # GET request handler
    if "user_id" in session:
        return redirect(url_for("profile"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("index"))
    
    # Fetch profile data for the dashboard
    profile_record = db.profiles.find_one({"user_id": session["user_id"]})
    profile: dict = dict(profile_record) if profile_record else {}
    
    if "skills" not in profile: profile["skills"] = [] # type: ignore
    if "enrolled_courses" not in profile: profile["enrolled_courses"] = [] # type: ignore
    if "analyzed_topics" not in profile: profile["analyzed_topics"] = [] # type: ignore
        
    # Inject user demographic data
    user = db.users.find_one({"_id": ObjectId(session["user_id"])})
    profile["education"] = user.get("education", "") if user else "" # type: ignore
        
    path_data = ai_engine.get_learning_path(profile)
    
    return render_template("dashboard.html", 
                           name=session["name"], 
                           profile=profile,
                           analysis=path_data["analysis"],
                           recommendations=path_data["recommendations"],
                           all_courses=path_data["all_courses"])

@app.route("/profile")
def profile():
    if "user_id" not in session:
        return redirect(url_for("index"))
        
    profile = db.profiles.find_one({"user_id": session["user_id"]})
    if not profile:
        profile = {"skills": [], "enrolled_courses": []}
        
    # Get details for enrolled courses
    enrolled_details = [c for c in ai_engine.AVAILABLE_COURSES if c["id"] in profile.get("enrolled_courses", [])]
    
    return render_template("profile.html", 
                           profile=profile, 
                           all_courses=ai_engine.AVAILABLE_COURSES,
                           enrolled_courses_details=enrolled_details)

@app.route("/add_skill", methods=["POST"])
def add_skill():
    if "user_id" not in session:
        return redirect(url_for("index"))
        
    skill_name = request.form.get("skill")
    skill_level = request.form.get("level", "beginner")
    
    if skill_name:
        # Check if skill already exists and update it, or add new
        db.profiles.update_one(
            {"user_id": session["user_id"]},
            {"$pull": {"skills": {"name": skill_name.strip()}}}
        )
        db.profiles.update_one(
            {"user_id": session["user_id"]},
            {"$addToSet": {"skills": {"name": skill_name.strip(), "level": skill_level}}},
            upsert=True
        )
        flash(f"Skill '{skill_name}' added successfully!", "success")
        
    return redirect(url_for("profile"))

@app.route("/update_profile_details", methods=["POST"])
def update_profile_details():
    if "user_id" not in session:
        return redirect(url_for("index"))
    
    user_id = session["user_id"]
    degree = request.form.get("degree")
    branch = request.form.get("branch")
    year = request.form.get("year")
    career_goal = request.form.get("career_goal")
    selected_skills_csv = request.form.get("selected_skills_csv", "")
    
    # Parse skills from CSV
    skill_list = [{"name": s.strip(), "level": "beginner"} for s in selected_skills_csv.split(",") if s.strip()]
    skill_names = [s["name"] for s in skill_list]
    
    # Generate the structured 90-day roadmap based on the career goal and selected skills
    new_roadmap = ai_engine.generate_roadmap(career_goal, skill_names)
    
    db.profiles.update_one(
        {"user_id": user_id},
        {"$set": {
            "degree": degree,
            "branch": branch,
            "year": year,
            "career_goal": career_goal,
            "skills": skill_list,
            "roadmap": new_roadmap
        }},
        upsert=True
    )
    
    flash("Profile updated and your 90-day roadmap has been generated!", "success")
    return redirect(url_for("recommendations"))

@app.route("/api/enroll_course", methods=["POST"])
def api_enroll_course():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    data = request.get_json()
    course_id = data.get("course_id")
    
    if course_id:
        db.profiles.update_one(
            {"user_id": session["user_id"]},
            {"$addToSet": {"enrolled_courses": course_id}},
            upsert=True
        )
        return jsonify({"success": True, "message": "Enrolled successfully"})
    
    return jsonify({"error": "No course ID provided"}), 400

@app.route("/enroll_course", methods=["POST"])
def enroll_course():
    if "user_id" not in session:
        return redirect(url_for("index"))
        
    course_id = request.form.get("course_id")
    if course_id:
        db.profiles.update_one(
            {"user_id": session["user_id"]},
            {"$addToSet": {"enrolled_courses": course_id}},
            upsert=True
        )
    return redirect(url_for("learning"))

@app.route("/api/suggest_skills")
def api_suggest_skills():
    """API endpoint to return suggested skills based on a career goal query."""
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"skills": []})
    skills = ai_engine.get_suggested_skills(query)
    return jsonify({"skills": skills})

@app.route("/api/get_recommendations_by_skills", methods=["POST"])
def api_get_recommendations_by_skills():
    """API endpoint to get courses based on selected skills."""
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    data = request.json
    selected_skills = data.get("skills", [])
    
    if not selected_skills:
        return jsonify({"courses": []})
        
    recommended_courses = ai_engine.get_recommendations_for_skills(selected_skills)
    return jsonify({"courses": recommended_courses})

@app.route("/recommendations")
def recommendations():
    if "user_id" not in session:
        return redirect(url_for("index"))
        
    profile = db.profiles.find_one({"user_id": session["user_id"]})
    if not profile:
        return redirect(url_for("profile"))
    
    career_goal = profile.get("career_goal", "Professional Development")
    skills = [s.get("name") for s in profile.get("skills", [])]
    
    # Generate the full tailored roadmap
    roadmap = ai_engine.generate_roadmap(career_goal, skills)
    
    # Get specific course recommendations based on saved skills using AI
    recommended_courses = ai_engine.get_recommendations_for_skills(career_goal, skills)
    
    enrolled_courses = profile.get("enrolled_courses", [])
        
    return render_template("recommendations.html", 
                           roadmap=roadmap,
                           goal=career_goal,
                           recommended_courses=recommended_courses,
                           enrolled_courses=enrolled_courses)

@app.route("/learning")
def learning():
    if "user_id" not in session:
        return redirect(url_for("index"))
        
    profile = db.profiles.find_one({"user_id": session["user_id"]})
    if not profile:
        return redirect(url_for("profile"))
        
    roadmap = profile.get("roadmap")
    career_goal = profile.get("career_goal", "Professional Development")
    
    # Generate roadmap if it doesn't exist
    if not roadmap:
        roadmap = ai_engine.generate_roadmap(career_goal)
        db.profiles.update_one(
            {"user_id": session["user_id"]},
            {"$set": {"roadmap": roadmap}}
        )
    
    return render_template("learning.html", roadmap=roadmap, goal=career_goal, profile=profile)

@app.route("/api/track_time", methods=["POST"])
def track_time():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    data = request.json
    seconds = data.get("seconds", 0)
    course_id = data.get("course_id")
    module_id = data.get("module_id")
    
    # Store analytics in user profile
    from datetime import datetime
    today = datetime.now().strftime("%Y-%m-%d")
    
    db.profiles.update_one(
        {"user_id": session["user_id"]},
        {
            "$inc": {f"analytics.daily_time.{today}": seconds},
            "$set": {f"analytics.attendance.{today}": "active"}
        },
        upsert=True
    )
    
    return jsonify({"success": True})

@app.route("/api/unenroll_course", methods=["POST"])
def unenroll_course():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    
    course_id = request.json.get("course_id")
    db.profiles.update_one(
        {"user_id": session["user_id"]},
        {"$pull": {"enrolled_courses": course_id}}
    )
    return jsonify({"success": True})

@app.route("/api/analytics_data")
def analytics_data():
    user_profile = db.profiles.find_one({"user_id": session["user_id"]})
    analytics = user_profile.get("analytics", {})
    attendance = analytics.get("attendance", {})
    daily_time = analytics.get("daily_time", {})
    
    # Generate 30-day activity map for attendance boxes
    from datetime import datetime, timedelta
    activity_map = {}
    today = datetime.now()
    for i in range(30):
        date_str = (today - timedelta(days=i)).strftime("%Y-%m-%d")
        # Status: "learned" (Green), "inactive" (White)
        status = "learned" if date_str in attendance else "inactive"
        activity_map[date_str] = status

    # Weekly/Monthly aggregations
    weekly = sum(v for k, v in daily_time.items() if (today - datetime.strptime(k, "%Y-%m-%d")).days < 7)
    monthly = sum(v for k, v in daily_time.items() if (today - datetime.strptime(k, "%Y-%m-%d")).days < 30)
    
    return jsonify({
        "daily": daily_time,
        "activity_map": activity_map,
        "weekly_total": weekly,
        "monthly_total": monthly,
        "total_time": sum(daily_time.values()),
        "learned_count": len(attendance)
    })


@app.route("/quiz", methods=["GET", "POST"])
def quiz():
    if "user_id" not in session:
        return redirect(url_for("index"))
        
    topic = request.form.get("topic") or request.args.get("topic")
    if not topic:
        return redirect(url_for("dashboard"))
        
    quiz_data, proper_topic = ai_engine.generate_quiz(topic)
    return render_template("quiz.html", quiz_data=quiz_data, topic=proper_topic)

@app.route("/api/submit_module_quiz", methods=["POST"])
def submit_module_quiz():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    data = request.json
    week_idx = data.get("week")
    day_idx = data.get("day")
    answers = data.get("answers")
    module_title = data.get("module_title")
    
    quiz_data, _ = ai_engine.generate_quiz(module_title)
    results = ai_engine.evaluate_quiz(quiz_data, answers)
    
    # Store analytics
    from datetime import datetime
    today = datetime.now().strftime("%Y-%m-%d")

    db.profiles.update_one(
        {"user_id": session["user_id"]},
        {
            "$push": {"analyzed_topics": {
                "topic": module_title,
                "percentage": results["percentage"],
                "weak_areas": results["weak_areas"],
                "date": today
            }},
            "$set": {f"analytics.attendance.{today}": "active"},
            "$addToSet": {"analytics.completed_modules": f"{week_idx}-{day_idx}"}
        }
    )
    
    return jsonify(results)

@app.route("/submit_quiz", methods=["POST"])
def submit_quiz():
    if "user_id" not in session:
        return redirect(url_for("index"))
        
    topic_submitted = request.form.get("topic")
    
    # Gather answers from form inputs matching q_{id}
    user_answers = {}
    for key in request.form:
        if key.startswith("q_"):
            user_answers[key[2:]] = request.form.get(key)
            
    quiz_data, proper_topic = ai_engine.generate_quiz(topic_submitted)
    results = ai_engine.evaluate_quiz(quiz_data, user_answers)
    
    # Store analytics in DB
    db.profiles.update_one(
        {"user_id": session["user_id"]},
        {"$push": {
            "analyzed_topics": {
                "topic": proper_topic,
                "score": results["score"],
                "total": results["total"],
                "percentage": results["percentage"],
                "weak_areas": results["weak_areas"]
            }
        }}
    )
    
    flash(f"Quiz Evaluation Complete! You scored {results['percentage']}%. Check your dashboard for insights.", "success")
    return redirect(url_for("dashboard"))


@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        identifier = request.form.get("identifier")
        user = db.users.find_one({
            "$or": [
                {"email": identifier},
                {"contact": {"$regex": identifier}}
            ]
        })
        if user:
            session["reset_email"] = user["email"]
            session["mock_otp"] = "123456" # Fixed dummy OTP for the demo
            flash("OTP generated! (For this demo, your OTP is: 123456)", "info")
            return redirect(url_for("verify_otp"))
            
        flash("Email or Mobile Number not found.", "error")
        return redirect(url_for("forgot_password"))
    return render_template("forgot_password.html")

@app.route("/verify_otp", methods=["GET", "POST"])
def verify_otp():
    if "reset_email" not in session:
        return redirect(url_for("login"))
        
    if request.method == "POST":
        otp = request.form.get("otp")
        if otp == session.get("mock_otp"):
            return redirect(url_for("reset_password"))
        flash("Invalid OTP entered.", "error")
    return render_template("verify_otp.html")

@app.route("/reset_password", methods=["GET", "POST"])
def reset_password():
    if "reset_email" not in session:
        return redirect(url_for("login"))
        
    if request.method == "POST":
        new_password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        
        if new_password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("reset_password"))
            
        # USER REQUESTED INSECURE PLAINTEXT PASSWORDS
        db.users.update_one(
            {"email": session["reset_email"]},
            {"$set": {"password": new_password}}
        )
        session.pop("reset_email", None)
        session.pop("mock_otp", None)
        flash("Password successfully reset! You can now log in.", "success")
        return redirect(url_for("login"))
        
    return render_template("reset_password.html")

@app.route("/api/chat", methods=["POST"])
def api_chat():
    if "user_id" not in session:
        return jsonify({"response": "Please log in to chat with the AI Guide."}), 401
        
    user_message = request.json.get("message", "").lower()
    
    # A simple mock AI logic to reply intelligently based on keywords
    if "recommend" in user_message or "course" in user_message:
        reply = "I recommend checking out your AI recommendations tab! I've analyzed your profile and found matching courses."
    elif "roadmap" in user_message or "learn" in user_message:
        reply = "Once you enroll in a course, I will generate a 4-week roadmap for you in the 'My Learning Roadmap' section."
    elif "profile" in user_message or "skill" in user_message:
        reply = "Make sure your profile is updated with your latest interests and career goals so I can give you the best advice."
    elif "hello" in user_message or "hi" in user_message:
        reply = f"Hello {session.get('name', 'there')}! I am your AI learning assistant. How can I help you grow today?"
    else:
        reply = "That's an interesting question! My core focus is guiding you through your personalized learning journey. Would you like me to help you find a new course or roadmap?"
        
    return jsonify({"response": reply})

@app.route("/learning/module/<int:phase_idx>/<int:day_idx>")
def learning_module(phase_idx, day_idx):
    if "user_id" not in session:
        return redirect(url_for("index"))
        
    profile = db.profiles.find_one({"user_id": session["user_id"]})
    if not profile or "roadmap" not in profile:
        return redirect(url_for("learning"))
        
    try:
        phase = profile["roadmap"][phase_idx]
        module = phase["modules"][day_idx]
        topic = module["topic"]
    except (IndexError, KeyError):
        return redirect(url_for("learning"))
        
    video = ai_engine.get_best_video(topic, "English")
    quiz_data, _ = ai_engine.generate_quiz(topic)
    
    return render_template("learning_module.html", 
                           module={"title": topic},
                           video=video,
                           quiz=quiz_data,
                           week=phase_idx,
                           day=day_idx,
                           profile=profile,
                           phase_title=phase["title"])

if __name__ == "__main__":
    app.run(debug=True, port=5000)

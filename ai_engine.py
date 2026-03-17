import re
import os
import json
import itertools
import requests # type: ignore
from google import genai # type: ignore

# Configure Gemini
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
client = None
if GEMINI_API_KEY:
    client = genai.Client(api_key=GEMINI_API_KEY)

# OpenRouter Configuration
OPENROUTER_API_KEY = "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"

# Mock database of courses
AVAILABLE_COURSES = [
    # Computer Science & Programming
    {"id": "c1", "title": "Introduction to Python", "difficulty": "beginner", "tags": ["python", "programming", "software", "coding"]},
    {"id": "c2", "title": "Advanced Python Patterns", "difficulty": "advanced", "tags": ["python", "programming", "software", "development"]},
    {"id": "c3", "title": "Data Analysis with Python", "difficulty": "intermediate", "tags": ["python", "data science", "pandas", "data analysis"]},
    {"id": "c4", "title": "Machine Learning with Python", "difficulty": "intermediate", "tags": ["machine learning", "ai", "python", "data science"]},
    {"id": "c8", "title": "Java Fundamentals", "difficulty": "beginner", "tags": ["java", "programming", "backend", "software"]},
    
    # Defense & Military (Army/Navy/Air Force)
    {"id": "c43", "title": "Physical Training for Defense Services", "difficulty": "beginner", "tags": ["army", "defense", "fitness", "military", "physical"]},
    {"id": "c44", "title": "Strategic Leadership & Tactics", "difficulty": "advanced", "tags": ["army", "military", "strategy", "leadership", "navy", "police"]},
    {"id": "c45", "title": "Weapon Systems & Ballistics", "difficulty": "intermediate", "tags": ["army", "military", "technology", "weapons"]},
    {"id": "c46", "title": "Map Reading & Field Navigation", "difficulty": "beginner", "tags": ["army", "defense", "military", "geography"]},
    
    # Law Enforcement (Police/Intelligence)
    {"id": "c47", "title": "Criminal Investigation Techniques", "difficulty": "intermediate", "tags": ["police", "criminology", "investigation", "law enforcement"]},
    {"id": "c48", "title": "Indian Penal Code (IPC) Fundamentals", "difficulty": "beginner", "tags": ["police", "law", "legal", "legal studies"]},
    {"id": "c49", "title": "Cyber Crime Prevention", "difficulty": "intermediate", "tags": ["police", "security", "cybersecurity", "cyber"]},
    {"id": "c50", "title": "Crowd Control & Public Safety", "difficulty": "beginner", "tags": ["police", "safety", "management", "law enforcement"]},

    # Healthcare & Medical
    {"id": "c26", "title": "Introduction to Human Anatomy", "difficulty": "beginner", "tags": ["medical", "doctor", "healthcare", "biology"]},
    {"id": "c27", "title": "Medical Ethics & Professionalism", "difficulty": "intermediate", "tags": ["medical", "healthcare", "ethics", "doctor"]},
    {"id": "c28", "title": "Emergency Medicine & First Aid", "difficulty": "beginner", "tags": ["healthcare", "emergency", "medical", "first aid"]},
    {"id": "c51", "title": "Pharmacology Basics", "difficulty": "intermediate", "tags": ["medical", "doctor", "pharmacy", "healthcare"]},

    # Aviation & Aerospace
    {"id": "c52", "title": "Fundamentals of Aviation & Aerodynamics", "difficulty": "beginner", "tags": ["pilot", "aviation", "airplane", "aerospace"]},
    {"id": "c53", "title": "Flight Navigation & Meteorology", "difficulty": "intermediate", "tags": ["pilot", "aviation", "weather", "navigation"]},
    {"id": "c54", "title": "Commercial Pilot License (CPL) Ground School", "difficulty": "advanced", "tags": ["pilot", "aviation", "license", "professional"]},

    # Law & Public Policy
    {"id": "c40", "title": "Constitutional Law & Civil Rights", "difficulty": "beginner", "tags": ["law", "lawyer", "legal", "policy", "government"]},
    {"id": "c41", "title": "Corporate Law & Ethics", "difficulty": "intermediate", "tags": ["law", "lawyer", "business", "legal", "ethics"]},
    {"id": "c55", "title": "Litigation & Court Procedures", "difficulty": "advanced", "tags": ["law", "lawyer", "legal", "court"]},

    # Finance & Accounting
    {"id": "c56", "title": "Financial Accounting & GST", "difficulty": "beginner", "tags": ["accountant", "finance", "tax", "accounting"]},
    {"id": "c57", "title": "Auditing Principles & Practices", "difficulty": "intermediate", "tags": ["accountant", "finance", "audit", "business"]},
    {"id": "c58", "title": "Investment Portfolio Management", "difficulty": "advanced", "tags": ["finance", "banking", "investment", "wealth management"]},

    # Hospitality & Creative
    {"id": "c59", "title": "Professional Culinary Arts", "difficulty": "beginner", "tags": ["chef", "cooking", "hospitality", "creative"]},
    {"id": "c60", "title": "Music Theory & Composition", "difficulty": "beginner", "tags": ["musician", "music", "art", "creative"]},
    {"id": "c21", "title": "Graphic Design Fundamentals", "difficulty": "beginner", "tags": ["design", "graphics", "creative", "art"]},
    {"id": "c61", "title": "Hotel Operations Management", "difficulty": "intermediate", "tags": ["hospitality", "hotel", "management", "business"]}
]

def preprocess_student_data(profile):
    """
    Parses the profile inputs into a standardized set of searchable tokens.
    """
    raw_interests = profile.get("interests", "")
    raw_career = profile.get("career_goal", "")
    raw_branch = profile.get("branch", "")
    raw_education = profile.get("education", "")
    raw_degree = profile.get("degree", "")
    raw_year = profile.get("year", "")
    
    def extract_tokens(text):
        tokens = set()
        for phrase in str(text).lower().split(','):
            clean_phrase = phrase.strip()
            if len(clean_phrase) > 2:
                tokens.add(clean_phrase)
                for word in re.split(r'\W+', clean_phrase):
                    if len(word) > 2:
                        tokens.add(word)
        return tokens

    career_tokens = extract_tokens(raw_career)
    other_tokens = extract_tokens(f"{raw_interests} , {raw_branch} , {raw_degree} , {raw_education} , {raw_year}")
    
    return {
        "career_tokens": list(career_tokens),
        "other_tokens": list(other_tokens),
        "enrolled_course_ids": profile.get("enrolled_courses", [])
    }

def analyze_performance(processed_data):
    """
    In this skill-driven universal approach, analysis simply surfaces the search tokens.
    """
    return {
        "career_tokens": processed_data["career_tokens"],
        "other_tokens": processed_data["other_tokens"],
        "enrolled": processed_data["enrolled_course_ids"]
    }

def generate_recommendations(analysis):
    """
    Generates a personalized ranking of courses.
    The rule-engine assesses how many user tokens overlap with the course's tags and title.
    """
    recommendations = []
    career_tokens = analysis["career_tokens"]
    other_tokens = analysis["other_tokens"]
    enrolled = analysis["enrolled"]
    
    for course in AVAILABLE_COURSES:
        if course["id"] in enrolled:
            continue
            
        score: int = 0
        course_title_lower = str(course.get("title", "")).lower()
        course_tags = [str(t) for t in course.get("tags", [])]
        
        # Scoring Career Goal Tokens (Highest Priority)
        for token in career_tokens:
            token_str = str(token)
            if token_str in course_tags:
                score = score + 15  # type: ignore
            elif any(token_str in str(tag).lower() for tag in course_tags):
                score = score + 10 # type: ignore
            if token_str in course_title_lower:
                score = score + 12 # type: ignore

        # Scoring Other Tokens (Skills, Branch, etc.)
        for token in other_tokens:
            token_str = str(token)
            if token_str in course_tags:
                score = score + 5 # type: ignore
            elif any(token_str in str(tag).lower() for tag in course_tags):
                score = int(score) + 3 # type: ignore
            if token_str in course_title_lower:
                score = score + 4 # type: ignore
                
        # (REMOVED generic bias as requested)
            
        if score > 0: # type: ignore
            recommendations.append({
                "course": course,
                "score": score
            })
            
    # Sort descending by score
    recommendations.sort(key=lambda x: x["score"], reverse=True)
    
    # Return matched courses, or empty if no profile matches
    top_matches = list(itertools.islice(recommendations, 5))
    return [rec["course"] for rec in top_matches]

def get_recommendations_for_skills(career_goal, selected_skills):
    """
    AI-Powered matching using OpenRouter to select the best courses 
    from AVAILABLE_COURSES based on career goal and selected skills.
    """
    if not selected_skills:
        return []

    # Prepare courses for AI context
    course_list_context = []
    for c in AVAILABLE_COURSES:
        course_list_context.append({
            "id": c["id"],
            "title": c["title"],
            "tags": c["tags"]
        })

    prompt = f"""
    User Career Goal: "{career_goal}"
    User Selected Skills: {', '.join(selected_skills)}
    
    Available Courses:
    {json.dumps(course_list_context)}
    
    Task: Select the top 5 most relevant courses from the 'Available Courses' list that help the user achieve their goal and master their selected skills.
    Return ONLY a JSON array of the course IDs. Example: ["c1", "c4", "c8"]
    """

    if OPENROUTER_API_KEY:
        try:
            response = requests.post(
                url="https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json"
                },
                data=json.dumps({
                    "model": "meta-llama/llama-3.1-8b-instruct:free",
                    "messages": [{"role": "user", "content": prompt}]
                })
            )
            res_data = response.json()
            if 'choices' in res_data:
                ai_content = res_data['choices'][0]['message']['content'].strip()
                # Extract IDs if AI wrapped in quotes or markdown
                ids = re.findall(r'c\d+', ai_content)
                if ids:
                    matched_courses = []
                    for cid in ids:
                        course = next((c for c in AVAILABLE_COURSES if c["id"] == cid), None)
                        if course: matched_courses.append(course)
                    if matched_courses:
                        top_courses = list(itertools.islice(matched_courses, 5))
                        return top_courses
        except Exception as e:
            print(f"OpenRouter Recommendation Error: {e}")

    # Fallback to local matching logic if AI fails
    recommendations = []
    # Clean selected skills
    target_skills = [s.lower().strip() for s in selected_skills]
    
    for course in AVAILABLE_COURSES:
        score = 0
        course_title_lower = str(course.get("title", "")).lower()
        course_tags = [str(t).lower() for t in course.get("tags", [])]
        
        match_found = False
        for skill in target_skills:
            # Exact tag match (Tier 1)
            if skill in course_tags:
                score = score + 20
                match_found = True
            # Title match (Tier 1)
            elif skill in course_title_lower:
                score = score + 15
                match_found = True
            # Partial tag match
            elif any(skill in tag for tag in course_tags):
                score = score + 10
                match_found = True
                
        if match_found:
            recommendations.append({
                "course": course,
                "score": score
            })
            
    # Sort by score descending
    recommendations.sort(key=lambda x: x["score"], reverse=True)
    top_recs = list(itertools.islice(recommendations, 5))
    return [rec["course"] for rec in top_recs]

CAREER_MAP = {
    # Defense & Uniformed Services
    "army": ["Physical Fitness", "Drill & Discipline", "Map Reading", "Tactical Strategy", "Leadership", "Weapons Training", "First Aid"],
    "military": ["Strategic Planning", "Defense Tactics", "Logistics", "Leadership", "Physical Endurance", "Weapon Systems"],
    "police": ["IPC/Criminal Law", "Public Safety", "Investigative Skills", "Crowd Control", "Cyber Crime", "Self-Defense", "Ethics"],
    "defense": ["Intelligence Operations", "Field Survival", "Physical Training", "Strategic Leadership", "National Security"],
    "navy": ["Marine Navigation", "Strategic Operations", "Leadership", "Physical Fitness", "Oceanography"],
    "air force": ["Aviation Basics", "Aerodynamics", "Strategic Planning", "Physical Training", "Technical Maintenance"],
    
    # Professional & Legal
    "lawyer": ["Constitutional Law", "Legal Writing", "Litigation", "Corporate Law", "Court Procedures", "Legal Research", "Ethics"],
    "law": ["Judiciary Structure", "IPC", "Legal Analysis", "Case Studies", "Advocacy", "Constitutional Rights"],
    "doctor": ["Anatomy", "Medical Ethics", "First Aid", "Patient Care", "Diagnosis", "Pharmacology", "Surgical Basics"],
    "medical": ["Anatomy", "Healthcare Systems", "Emergency Care", "Pathology", "Clinical Skills"],
    "accountant": ["Financial Accounting", "GST/Taxation", "Auditing", "Tally", "Economics", "Business Law", "Budgeting"],
    "pilot": ["Aerodynamics", "Flight Navigation", "Meteorology", "Aviation Regulations", "CPL Ground School", "Aircraft Systems"],
    "aviation": ["Airport Management", "Safety Protocols", "Aviation Geography", "Customer Service", "Flight Ops"],

    # Education & Others
    "teacher": ["Pedagogy", "Classroom Management", "Lesson Planning", "Educational Psychology", "Curriculum Design", "Student Engagement"],
    "teaching": ["Teaching Methods", "Digital Education", "Classroom Discipline", "Child Development", "Subject Expertise"],
    "sports": ["Coaching", "Fitness Training", "Sports Nutrition", "Exercise Physiology", "Team Management", "Injury Prevention"],
    "coach": ["Leadership", "Motivation", "Nutrition", "Sports Science", "Team Coordination", "Tactics"],
    "chef": ["Culinary Skills", "Food Safety", "Menu Planning", "Nutrition", "Kitchen Management", "Creative Cooking"],
    "musician": ["Music Theory", "Composition", "Instrument Mastery", "Performance", "Sound Engineering", "Rhythm"],
    "artist": ["Fine Arts", "Graphic Design", "Color Theory", "Photography", "Sculpting", "Art Appreciation"],
    "engineer": ["Mathematics", "Physics", "CAD", "Thermodynamics", "Materials Science", "Project Management", "Technical Design"],
    "software": ["Python", "Java", "Web Development", "Data Science", "Databases", "Algorithms", "Software Testing"]
}

def get_suggested_skills(query):
    """
    Returns a list of unique tags or mapped skills based on a career goal query.
    Uses Gemini AI if available for high-accuracy skill mapping.
    """
    query_lower = str(query).lower()
    
    # Try Gemini first for "AI" suggestions if client exists
    if client and hasattr(client, 'models'):
        try:
            prompt = f"List 10 important professional skills or subjects required for a career goal of: '{query}'. Return only a JSON array of strings. No extra text."
            response = client.models.generate_content(
                model='gemini-2.0-flash',
                contents=prompt
            )
            raw_text = response.text.strip()
            if raw_text.startswith("```json"):
                raw_text = raw_text[7:-3].strip()
            elif raw_text.startswith("```"):
                raw_text = raw_text[3:-3].strip()
            
            ai_skills = json.loads(raw_text)
            if isinstance(ai_skills, list) and len(ai_skills) > 0:
                return sorted([s.capitalize() for s in ai_skills if isinstance(s, str)])
        except Exception as e:
            print(f"Gemini Skill Suggestion Error: {e}")
            # Fallback to hardcoded
            pass

    suggested_skills = set()
    
    # Fallback/Supplemental 1: Check explicit career mapping
    for key, skills in CAREER_MAP.items():
        if key in query_lower:
            for s in skills:
                suggested_skills.add(s)
    
    # Fallback/Supplemental 2: Add tags from courses matching the query
    for course in AVAILABLE_COURSES:
        match = False
        course_title = str(course.get("title", "")).lower()
        if query_lower in course_title:
            match = True
        else:
            for tag in course["tags"]:
                if query_lower in tag.lower():
                    match = True
                    break
        
        if match:
            for tag in course["tags"]:
                suggested_skills.add(tag.capitalize())
                
    return sorted(list(suggested_skills))

def get_learning_path(profile):
    """
    Main pipeline integrating Modules 3, 4, and 5.
    """
    processed = preprocess_student_data(profile)
    analysis = analyze_performance(processed)
    recs = generate_recommendations(analysis)
    
    return {
        "analysis": analysis,
        "recommendations": recs,
        "all_courses": AVAILABLE_COURSES
    }

# --- Module 11: Structured 90-Day Weekly Roadmap Generator ---

def generate_roadmap(career_goal, selected_skills=None):
    """
    Generates a structured 13-week (approx 90-day) roadmap.
    If GEMINI_API_KEY is available, uses Gemini AI. Otherwise falls back to hardcoded logic.
    """
    if client:
        try:
            return generate_roadmap_with_gemini(career_goal, selected_skills)
        except Exception as e:
            print(f"Gemini API Error: {e}")
            # Fallback to hardcoded
            pass
            
    return generate_roadmap_hardcoded(career_goal)

def generate_roadmap_with_gemini(career_goal, selected_skills=None):
    """
    Calls Google Gemini to generate a structured 13-week roadmap.
    """
    skills_context = f" particularly focusing on these skills: {', '.join(selected_skills)}" if selected_skills else ""
    
    prompt = f"""
    Generate a highly structured 90-day (13-week) learning roadmap for someone whose career goal is: "{career_goal}"{skills_context}.
    
    The roadmap must follow this EXACT JSON structure:
    [
      {{
        "week": 1,
        "title": "Week 1: [Short Phase Title]",
        "status": "Unlocked",
        "modules": [
          {{"day": 1, "topic": "[Specific Topic Name]"}},
          {{"day": 2, "topic": "[Specific Topic Name]"}},
          {{"day": 3, "topic": "[Specific Topic Name]"}},
          {{"day": 4, "topic": "[Specific Topic Name]"}},
          {{"day": 5, "topic": "[Specific Topic Name]"}},
          {{"day": 6, "topic": "[Specific Topic Name]"}}
        ]
      }},
      ... up to week 13
    ]
    
    Curriculum Guidelines:
    - Weeks 1-2: Core Foundation & Aptitude
    - Weeks 3-4: Essential Programming/Technical Tools (Integrate selected skills if relevant)
    - Weeks 5-7: Core Engineering/Domain Principles
    - Weeks 8-13: Deep Mastery in "{career_goal}" and advanced application of specified skills.
    
    Return ONLY the JSON. No markdown formatting, no preamble.
    """
    
    if not client or not hasattr(client, 'models'):
        return []

    response = client.models.generate_content(
        model='gemini-2.0-flash',
        contents=prompt
    )
    raw_text = response.text.strip()
    
    # Clean up potential markdown marks if Gemini provides them
    if raw_text.startswith("```json"):
        raw_text = raw_text[7:-3].strip()
    elif raw_text.startswith("```"):
        raw_text = raw_text[3:-3].strip()
        
    roadmap = json.loads(raw_text)
    
    # Ensure status is set correctly for all weeks
    for i, week in enumerate(roadmap):
        week["status"] = "Unlocked" if i == 0 else "Locked"
        week["duration"] = "7 Days"
        # Ensure modules are correctly indexed
        for j, module in enumerate(week.get("modules", [])):
            module["day"] = i * 6 + j + 1
            
    return roadmap

def generate_roadmap_hardcoded(career_goal):
    """
    The fallback hardcoded roadmap generator.
    """
    roadmap = []
    aptitude_topics = [
        "Numerical Ability", "Data Interpretation", "Logical Basics", "Percentages", "Ratios", "Time & Work",
        "Profit & Loss", "Arrangements", "Blood Relations", "Syllogisms", "Verbal Logic", "Mock Test 1"
    ]
    prog_topics = [
        "Algorithmic Thinking", "Variables & Types", "Basic I/O", "Conditions", "Loops (While)", "Loops (For)",
        "Functions", "Scope", "Arrays/Lists", "Strings", "Error Handling", "Mini Project"
    ]
    dsa_topics = [
        "Time Complexity", "Space Complexity", "Linked Lists", "Stacks", "Queues", "Hash Tables",
        "Searching", "Sorting Part 1", "Sorting Part 2", "Trees Intro", "BST", "Trees Advanced",
        "Heaps", "Graphs Intro", "BFS & DFS", "Recursion", "Dynamic Programming Intro", "DSA Review"
    ]
    
    goal = str(career_goal).lower()
    if any(x in goal for x in ["army", "police", "defense"]):
        base = ["Fitness Protocol", "Discipline", "Ethics", "Security", "General Knowledge", "Command Chains"]
    elif any(x in goal for x in ["software", "dev", "it", "web"]):
        base = ["Web Basics", "Databases", "APIs", "System Design", "Cloud", "Testing"]
    elif any(x in goal for x in ["teacher", "educator"]):
        base = ["Pedagogy", "Psychology", "Planning", "Management", "Digital Tools", "Ethics"]
    else:
        base = ["Professionalism", "Communication", "Project Mgmt", "Research", "Leadership", "Ethics"]

    career_topics = []
    for t in base:
        career_topics.extend([f"{t} Basics", f"{t} Theory", f"{t} Practical", f"{t} Case Study", f"{t} Advanced", f"{t} Assessment"])

    import itertools
    # Use different names to avoid reassigning or confusing the linter/logic
    wk1_pool = list(itertools.islice(aptitude_topics, 6))
    wk2_pool = list(itertools.islice(aptitude_topics, 6, None)) + list(itertools.islice(prog_topics, 6))
    remain_pool = list(itertools.islice(prog_topics, 6, None)) + list(itertools.islice(dsa_topics, 12)) + list(career_topics)
    
    topic_pool = list(wk1_pool + wk2_pool + remain_pool)
    
    for w in range(1, 14):
        start_idx = (w-1) * 6
        end_idx = w * 6
        week_topics = list(itertools.islice(topic_pool, start_idx, end_idx)) if start_idx < len(topic_pool) else ["Project Review"] * 6
        
        if w <= 2: phase = "Foundation"
        elif w <= 4: phase = "Programming"
        elif w <= 7: phase = "Core Engineering"
        else: phase = "Specialization"
        
        roadmap.append({
            "week": w,
            "title": f"Week {w}: {phase}",
            "duration": "7 Days",
            "status": "Unlocked" if w == 1 else "Locked",
            "modules": [
                {"day": (w-1)*6 + i + 1, "topic": topic}
                for i, topic in enumerate(week_topics)
            ]
        })
        
    return roadmap

# --- Module 10: Topic Analysis & Quiz Logic ---

# language -> subject -> videos
VIDEO_LIBRARIES = {
    "English": {
        "python": [
            {"title": "Python for Beginners", "id": "kqtD5dpn9C8", "duration": 600, "content": "Variables, Data Types, and If Statements"},
            {"title": "Advanced Python Patterns", "id": "f79mQH8_5T8", "duration": 900, "content": "Decorators, Generators, and Context Managers"}
        ],
        "army": [
            {"title": "Military Strategy Essentials", "id": "M_p_Cq_v-XY", "duration": 720, "content": "Basic tactics and strategic positioning"},
            {"title": "Field Navigation", "id": "t_G06j_u8u4", "duration": 480, "content": "Map reading and ground orientation"}
        ],
        "law": [
            {"title": "Introduction to Law", "id": "WP-v58VjO0s", "duration": 800, "content": "Legal systems and civil rights basics"}
        ],
        "medical": [
            {"title": "Basic Human Anatomy", "id": "uBGl2BujkPQ", "duration": 1200, "content": "Overview of bodily systems"}
        ],
        "police": [
            {"title": "Law Enforcement Basics", "id": "T0z7Y0oH84s", "duration": 900, "content": "Criminal investigation and public safety basics"}
        ],
        "data science": [
            {"title": "Mastering Data Science (Full Course)", "id": "X3paOmcrTjQ", "duration": 1800, "content": "Introduction to DS pipeline and statistics"}
        ],
        "javascript": [
            {"title": "JavaScript Tutorial for Beginners", "id": "W6NZfCO5SIk", "duration": 1500, "content": "Variables, Ops, and DOM basics"}
        ],
        "react": [
            {"title": "React JS Crash Course", "id": "w7ejDZ8SWv8", "duration": 1200, "content": "Components, Props, and State"}
        ],
        "finance": [
            {"title": "Stock Market for Beginners", "id": "8Ij7A1VCB7I", "duration": 900, "content": "Trading and investment fundamentals"}
        ],
        "python": [
            {"title": "Python for Beginners - Full Course", "id": "rfscVS0vtbw", "duration": 21600, "content": "Complete Python programming tutorial"}
        ],
        "java": [
            {"title": "Java Tutorial for Beginners", "id": "grEKMHGYyxI", "duration": 7200, "content": "Basic Java syntax and OOP"}
        ],
        "sql": [
            {"title": "SQL Tutorial for Beginners", "id": "HXV3zeQKqGY", "duration": 3600, "content": "Relational database basics"}
        ],
        "career": [
            {"title": "How to Build a Great Resume", "id": "Tt08KmFfIYQ", "duration": 600, "content": "Professional resume writing tips"}
        ]
    },
    "Hindi": {
        "python": [
            {"title": "Python in Hindi (Full Course)", "id": "nwjZ87vAnmU", "duration": 1200, "content": "Basics of coding in Python"},
            {"title": "Python Loops and Lists in Hindi", "id": "vS-k_X75mBw", "duration": 800, "content": "Data structures in Python"}
        ],
        "army": [
            {"title": "Indian Army Training Process", "id": "S1vL_JmGpxs", "duration": 600, "content": "Physical and mental training details"}
        ]
    }
}

def get_best_video(topic, language):
    """
    Returns a video based on topic and language.
    """
    lang_lib = VIDEO_LIBRARIES.get(language, VIDEO_LIBRARIES["English"])
    topic_lower = topic.lower()
    
    for key, videos in lang_lib.items():
        if key in topic_lower:
            return videos[0] # Return the first matching video
            
    # Generic fallback
    return {"title": "General Introduction to " + topic, "id": "dQw4w9WgXcQ", "duration": 300, "content": "Generic overview"}

MOCK_QUIZZES = {
    "python": [
        {"id": "q1", "question": "Which of these is not a core data type in Python?", "options": ["List", "Dictionary", "Class", "Tuple"], "answer": "Class", "topic_area": "Data Structures"},
        {"id": "q2", "question": "What keyword creates a function?", "options": ["function", "def", "create", "func"], "answer": "def", "topic_area": "Syntax Foundations"}
    ],
    "army": [
        {"id": "q1", "question": "What is the primary goal of field navigation?", "options": ["Eating food", "Finding the way using maps", "Running fast", "Building a tent"], "answer": "Finding the way using maps", "topic_area": "Navigation"},
        {"id": "q2", "question": "Strategic leadership involves...", "options": ["Ignoring the team", "Planning for long-term goals", "Checking email", "Single combat"], "answer": "Planning for long-term goals", "topic_area": "Leadership"}
    ],
    "generic": [
        {"id": "q1", "question": "What is the purpose of Git?", "options": ["Coding fast", "Version control", "Gaming", "Networking"], "answer": "Version control", "topic_area": "Tools"}
    ]
}

def generate_quiz(topic_string, context_content=None):
    """
    Returns a dynamic AI-generated quiz based on the topic.
    Falls back to MOCK_QUIZZES only if AI fails.
    """
    topic_lower = str(topic_string).lower()

    if client:
        try:
            prompt = f"""
            Create a professional 3-question quiz for the topic: "{topic_string}".
            Each question must have 4 options and 1 correct answer.
            
            Return ONLY a JSON array like this:
            [
              {{
                "id": "q1",
                "question": "The actual question?",
                "options": ["Op1", "Op2", "Op3", "Op4"],
                "answer": "Correct Op",
                "topic_area": "Sub-topic"
              }}
            ]
            
            No markdown, no talk.
            """
            response = client.models.generate_content(
                model='gemini-2.0-flash',
                contents=prompt
            )
            raw_text = response.text.strip()
            if raw_text.startswith("```json"):
                raw_text = raw_text[7:-3].strip()
            elif raw_text.startswith("```"):
                raw_text = raw_text[3:-3].strip()
            
            quiz_data = json.loads(raw_text)
            if isinstance(quiz_data, list) and len(quiz_data) > 0:
                return quiz_data, topic_string
        except Exception as e:
            print(f"Dynamic Quiz Generation Error: {e}")

    # Fallback to specific mock topics
    for key, quiz_data in MOCK_QUIZZES.items():
        if key in topic_lower:
            return quiz_data, key.capitalize()
            
    return MOCK_QUIZZES["generic"], topic_string

def evaluate_quiz(quiz_data, user_answers_dict):
    total = len(quiz_data)
    score = 0
    weak_areas = set()
    
    for q in quiz_data:
        qid = q["id"]
        correct_answer = q["answer"]
        user_answer = user_answers_dict.get(qid, "")
        
        if str(user_answer).strip() == str(correct_answer).strip():
            score += 1
        else:
            weak_areas.add(q["topic_area"])
            
    percentage = int((score / total) * 100) if total > 0 else 0
    
    return {
        "score": score,
        "total": total,
        "percentage": percentage,
        "weak_areas": list(weak_areas)
    }

def get_career_guidance(degree, branch, year, career_goal, user_selected_skills):
    """
    Analyzes student profile and generates structured career guidance:
    1. Skill suggestions
    2. Course recommendations
    3. Roadmap, Tools, and Project ideas
    """
    if not client:
        return {
            "suggested_skills": ["Please configure GEMINI_API_KEY"],
            "recommendations": {"courses": [], "tools": [], "projects": [], "roadmap": []}
        }

    prompt = f"""
    You are an intelligent career guidance AI for an AI-powered EdTech platform.
    Analyze the following student profile and generate structured career guidance.

    🎓 STUDENT PROFILE:
    - Degree: {degree}
    - Branch: {branch}
    - Current Year: {year}
    - Career Goal: {career_goal}

    🧠 USER SELECTED SKILLS:
    {user_selected_skills}

    🎯 INSTRUCTIONS:
    STEP 1: SKILL SUGGESTIONS
    - Suggest relevant, practical, and industry-based skills for the career goal.
    - Include short, clickable names (e.g., "Python", "Data Structures").

    STEP 2: PERSONALIZED RECOMMENDATIONS
    - Suggest courses (Beginner → Advanced), tools, project ideas, and a learning roadmap.

    📦 OUTPUT FORMAT (STRICT JSON):
    {{
      "suggested_skills": ["Skill1", "Skill2", "Skill3"],
      "recommendations": {{
        "courses": [
          {{"title": "Course Name", "level": "Beginner/Intermediate/Advanced"}}
        ],
        "tools": ["Tool1", "Tool2"],
        "projects": ["Project Idea 1", "Project Idea 2"],
        "roadmap": ["Step 1", "Step 2", "Step 3"]
      }}
    }}

    Return ONLY the raw JSON. No markdown, no preamble.
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.0-flash',
            contents=prompt
        )
        raw_text = response.text.strip()
        
        # Strip markdown formatting if present
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:-3].strip()
        elif raw_text.startswith("```"):
            raw_text = raw_text[3:-3].strip()
            
        return json.loads(raw_text)
    except Exception as e:
        print(f"Career Guidance AI Error: {e}")
        return {
            "error": "Failed to generate AI guidance",
            "suggested_skills": [],
            "recommendations": {"courses": [], "tools": [], "projects": [], "roadmap": []}
        }

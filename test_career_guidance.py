import os
import sys
import json

# Add project dir to path
sys.path.append('c:/Users/naman/Desktop/mini_project')

import ai_engine

def test_guidance():
    print("Testing get_career_guidance...")
    profile = {
        "degree": "B.Tech",
        "branch": "Computer Science",
        "year": "3rd Year",
        "career_goal": "Data Scientist"
    }
    selected_skills = "Python, Machine Learning"
    
    # Check if Gemini is configured
    if not ai_engine.client:
        print("WARNING: GEMINI_API_KEY is not set. Testing fallback/mock behavior.")
    
    result = ai_engine.get_career_guidance(
        profile["degree"],
        profile["branch"],
        profile["year"],
        profile["career_goal"],
        selected_skills
    )
    
    print("\nResulting JSON:")
    print(json.dumps(result, indent=2))
    
    # Basic validation
    keys = ["suggested_skills", "recommendations"]
    for key in keys:
        if key not in result:
            print(f"FAILED: Missing key {key}")
            return
    
    rec_keys = ["courses", "tools", "projects", "roadmap"]
    for key in rec_keys:
        if key not in result["recommendations"]:
            print(f"FAILED: Missing recommendation key {key}")
            return
            
    print("\nSUCCESS: JSON structure is correct.")

if __name__ == "__main__":
    test_guidance()

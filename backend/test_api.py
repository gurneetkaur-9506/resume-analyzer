#!/usr/bin/env python3
"""
Test script for the Synchro backend API.
Tests the /analyze endpoint with a sample resume and job description.
"""

import requests
import os
import sys
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

def test_api():
    """Test the synchro API endpoint."""

    # Sample resume text for testing
    sample_resume = """
    John Doe
    Software Developer

    Professional Summary:
    Experienced software developer with 5+ years in full-stack development.
    Proficient in Python, JavaScript, React, Node.js, and SQL databases.
    Strong background in agile development and team collaboration.

    Skills:
    - Python, Django, Flask
    - JavaScript, React, Node.js
    - SQL, PostgreSQL, MySQL
    - Git, Docker, AWS
    - Agile, Scrum, REST APIs
    - HTML, CSS, TypeScript

    Experience:
    Senior Developer at Tech Corp (2020-Present)
    - Developed web applications using React and Node.js
    - Built REST APIs with Python and Django
    - Managed databases with PostgreSQL and MySQL
    - Deployed applications on AWS using Docker

    Junior Developer at Startup Inc (2018-2020)
    - Worked with JavaScript and React for frontend development
    - Implemented backend services with Node.js
    - Used Git for version control and collaboration
    """

    # Sample job description
    job_description = """
    Senior Software Developer Position

    We are looking for an experienced software developer to join our team.

    Requirements:
    - 3+ years of experience in software development
    - Proficiency in Python and Django
    - Experience with JavaScript and React
    - Knowledge of SQL databases (PostgreSQL preferred)
    - Familiarity with Git and version control
    - Experience with REST API development
    - Agile development methodology
    - AWS cloud services experience
    - Docker containerization skills

    Nice to have:
    - Node.js experience
    - TypeScript knowledge
    - Scrum certification
    """

    # Create a temporary text file for the resume
    resume_file_path = backend_dir / "test_resume.txt"
    with open(resume_file_path, 'w', encoding='utf-8') as f:
        f.write(sample_resume)

    try:
        # Prepare the request
        url = "http://localhost:8000/analyze"
        files = {'file': open(resume_file_path, 'rb')}
        data = {'job_description': job_description}

        print("Testing Synchro API...")
        print(f"URL: {url}")
        print(f"Resume file: {resume_file_path}")
        print(f"Job description length: {len(job_description)} characters")

        # Make the request
        response = requests.post(url, files=files, data=data, timeout=60)

        print(f"Status Code: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print("\n=== ANALYSIS RESULTS ===")
            print(f"Match Score: {result.get('match_score')}%")
            print(f"Strict Match Score: {result.get('strict_match_score')}%")
            print(f"Flexible Match Score: {result.get('flexible_match_score')}%")
            print(f"Sentiment: {result.get('sentiment')}")
            print(f"Professional Tone: {result.get('professional_tone')}")
            print(f"Communication Clarity: {result.get('communication_clarity')}")
            print(f"Matching Skills ({len(result.get('matching_skills', []))}): {result.get('matching_skills')}")
            print(f"Missing Skills ({len(result.get('missing_skills', []))}): {result.get('missing_skills')}")
            print(f"Improvement Suggestions ({len(result.get('improvement_suggestions', []))}):")
            for i, suggestion in enumerate(result.get('improvement_suggestions', []), 1):
                print(f"  {i}. {suggestion}")

            # Validate expected fields
            required_fields = [
                'match_score', 'strict_match_score', 'flexible_match_score',
                'sentiment', 'professional_tone', 'communication_clarity',
                'matching_skills', 'missing_skills', 'improvement_suggestions'
            ]

            missing_fields = [field for field in required_fields if field not in result]
            if missing_fields:
                print(f"\n❌ Missing required fields: {missing_fields}")
                return False
            else:
                print("\n✅ All required fields present")

            # Check score ranges
            scores = [result['match_score'], result['strict_match_score'], result['flexible_match_score']]
            if all(0 <= score <= 100 for score in scores):
                print("✅ All scores are within valid range (0-100)")
            else:
                print(f"❌ Invalid score range: {scores}")
                return False

            print("\n🎉 API test completed successfully!")
            return True

        else:
            print(f"❌ API request failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False

    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    finally:
        # Clean up
        if resume_file_path.exists():
            resume_file_path.unlink()

if __name__ == "__main__":
    success = test_api()
    sys.exit(0 if success else 1)
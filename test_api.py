#!/usr/bin/env python3
"""
Synchro API Test Script

This script tests the Synchro API endpoints.
Make sure to run this with the backend virtual environment activated:

Windows PowerShell:
    cd backend; .\\venv\\Scripts\\Activate.ps1; cd ..; python test_api.py

Or use the provided run_test.ps1 script:
    .\\run_test.ps1

The script requires the 'requests' library which is installed in the backend venv.
"""

import requests

# Test the API
url = "http://127.0.0.1:8004/analyze"
test_resume = """John Doe
Software Engineer

Professional Summary
Experienced software engineer with 5 years in web development.
Skilled in Python, JavaScript, React, and Node.js.

Work Experience:
Senior Developer at Tech Corp (2020-Present)
- Developed web applications using React and Python
- Led a team of 3 developers
- Implemented CI/CD pipelines

Education:
BS Computer Science, University of Tech (2019)"""

job_description = "We are looking for a software engineer with experience in Python, JavaScript, web development, machine learning, AWS, Docker, Kubernetes, and agile methodologies."

# Create a simple text file for testing
with open("test_resume.txt", "w") as f:
    f.write(test_resume)

# Test the API
with open("test_resume.txt", "rb") as f:
    files = {"file": ("test_resume.txt", f, "text/plain")}
    data = {"job_description": job_description}

    try:
        response = requests.post(url, files=files, data=data)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print("Response:")
            print(result)
            if "sentiment_analysis" in result:
                print("\nSentiment Analysis:")
                print(result["sentiment_analysis"])
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Request failed: {e}")
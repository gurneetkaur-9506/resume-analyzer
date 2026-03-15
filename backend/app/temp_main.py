def analyze_resume(resume_text: str, job_description: str) -> dict:
    """Analyze resume against job description with comprehensive logging."""
    # REMOVED: Hard-coded SKILL_SYNONYMS dictionary and related normalization functions
    # CHANGED: Use dynamic skill extraction only, with direct case-insensitive matching
    logs = []
    logs.append("=== Starting Resume Analysis ===")
    
    # Input validation
    if not resume_text or not resume_text.strip():
        logs.append("ERROR: Resume text is empty or invalid")
        return {
            "error": True,
            "stage": "validation",
            "message": "Resume text is empty or invalid.",
            "logs": logs
        }
    
    if not job_description or not job_description.strip():
        logs.append("ERROR: Job description is empty or invalid")
        return {
            "error": True,
            "stage": "validation", 
            "message": "Job description is empty or invalid.",
            "logs": logs
        }
    
    logs.append(f"Resume text length: {len(resume_text)} characters")
    logs.append(f"Resume text preview: {resume_text[:500]}...")
    logs.append(f"Job description length: {len(job_description)} characters")
    logs.append(f"Job description preview: {job_description[:500]}...")
    
    # Extract skills from resume
    logs.append("Extracting skills from resume...")
    resume_skills = extract_skills_with_groq(resume_text, "resume")
    if not resume_skills:
        logs.append("WARNING: No skills extracted from resume")
    else:
        logs.append(f"Resume skills extracted: {len(resume_skills)} items")
        logs.append(f"Resume skills list: {resume_skills}")
    
    # Extract skills from job description
    logs.append("Extracting skills from job description...")
    job_skills = extract_skills_with_groq(job_description, "job description")
    if not job_skills:
        logs.append("WARNING: No skills extracted from job description")
    else:
        logs.append(f"Job skills extracted: {len(job_skills)} items")
        logs.append(f"Job skills list: {job_skills}")
    
    # Analyze sentiment of resume
    logs.append("Analyzing sentiment of resume...")
    sentiment_analysis = analyze_sentiment_with_groq(resume_text)
    logs.append(f"Sentiment analysis result: sentiment={sentiment_analysis.get('sentiment', 'unknown')}, confidence={sentiment_analysis.get('confidence_level', 'unknown')}, tone={sentiment_analysis.get('professional_tone', 'unknown')}, clarity={sentiment_analysis.get('communication_clarity', 'unknown')}")
    logs.append("Sentiment analysis completed")
    
    # Handle empty skill sets
    if not job_skills:
        logs.append("No skills found in job description")
        return {
            "match_score": 0,
            "sentiment": "neutral",
            "professional_tone": "medium",
            "communication_clarity": "moderate",
            "matching_skills": [],
            "missing_skills": [],
            "improvement_suggestions": ["No skills found in job description. Please provide a more detailed job posting."],
            "logs": logs
        }
    
    if not resume_skills:
        missing_skills = sorted(list(set(job_skills)))
        logs.append("No skills detected in resume")
        return {
            "match_score": 0,
            "sentiment": sentiment_analysis.get("sentiment", "neutral"),
            "professional_tone": sentiment_analysis.get("professional_tone", "medium"),
            "communication_clarity": sentiment_analysis.get("communication_clarity", "moderate"),
            "matching_skills": [],
            "missing_skills": missing_skills[:15],
            "improvement_suggestions": ["No skills detected in your resume. Consider adding technical skills and qualifications."],
            "logs": logs
        }
    
    # Direct matching using case-insensitive comparison
    resume_lower = set(skill.lower().strip() for skill in resume_skills)
    job_lower = set(skill.lower().strip() for skill in job_skills)
    
    # Find matches
    matching_lower = resume_lower & job_lower
    missing_lower = job_lower - resume_lower
    
    # Convert back to original skill names for display
    matching_display = [skill for skill in resume_skills if skill.lower().strip() in matching_lower]
    missing_display = [skill for skill in job_skills if skill.lower().strip() in missing_lower]
    
    # Filter and group missing skills to top 10-15 most important
    missing_display = _filter_and_group_skills(missing_display, max_skills=15)
    logs.append(f"Filtered missing skills to {len(missing_display)} top skills: {missing_display}")
    
    # Calculate score
    score = round((len(matching_lower) / len(job_lower)) * 100)
    score = min(100, max(0, score))
    
    logs.append(f"Match score computation: {len(matching_lower)} matching out of {len(job_lower)} job skills = {score}%")
    logs.append(f"Matching skills ({len(matching_display)}): {matching_display}")
    logs.append(f"Missing skills ({len(missing_display)}): {missing_display}")
    logs.append(f"Final match score: {score}%")
    
    # Generate user-friendly suggestions
    suggestions = []
    
    if score >= 80:
        suggestions.append("Excellent match! Your resume strongly aligns with this job.")
        if missing_display:
            suggestions.append(f"To make it perfect, consider adding experience with: {', '.join(missing_display[:2])}")
    elif score >= 60:
        suggestions.append("Good match! Your resume has many relevant skills for this position.")
        if missing_display:
            suggestions.append(f"Add these skills to strengthen your application: {', '.join(missing_display[:3])}")
    elif score >= 40:
        suggestions.append("Fair match. Your resume has some relevant skills but needs improvement.")
        if missing_display:
            suggestions.append(f"Focus on gaining experience in: {', '.join(missing_display[:4])}")
    else:
        suggestions.append("Your resume needs significant updates to match this job.")
        if missing_display:
            suggestions.append(f"Start by learning these essential skills: {', '.join(missing_display[:5])}")
    
    # Add general improvement tips
    suggestions.append("Use keywords from the job description in your resume")
    suggestions.append("Quantify your achievements with specific numbers and results")
    
    # Add sentiment-based suggestions
    if sentiment_analysis.get("sentiment") == "negative":
        suggestions.append("Use more confident and positive language in your resume")
    if sentiment_analysis.get("professional_tone") == "low":
        suggestions.append("Make your resume more professional and formal")
    if sentiment_analysis.get("communication_clarity") == "unclear":
        suggestions.append("Make your experience descriptions clearer and more concise")
    
    logs.append("Analysis completed successfully")
    return {
        "score": score,
        "matchingSkills": sorted(list(set(matching_display))),
        "missingSkills": sorted(list(set(missing_display))),
        "suggestions": suggestions,
        "sentiment_analysis": sentiment_analysis,
        "logs": logs
    }


@app.post("/analyze", tags=["analysis"])
async def analyze_endpoint(
    file: UploadFile = File(...),
    job_description: str = Form(...),
) -> Dict[str, object]:
    """
    Analyze resume endpoint with comprehensive logging and caching.
    Returns match score, matching/missing skills, sentiment analysis, and logs.
    """
    logs = []
    logs.append("=== Processing analysis request ===")
    
    file_size = len(await file.read()) if hasattr(file, 'read') else 0
    logs.append(f"File: {file.filename}, Size: {file_size} bytes")
    logs.append(f"Job description length: {len(job_description)} characters")
    logs.append(f"Job description preview: {job_description[:500]}...")
    
    # Reset file pointer
    await file.seek(0)
    data = await file.read()
    
    # Check cache first
    cache_key = _get_cache_key(data, job_description)
    if cache_key in analysis_cache:
        logs.append("Cache hit: Using previously computed analysis results")
        cached_result = analysis_cache[cache_key].copy()
        cached_result["logs"] = logs + cached_result.get("logs", [])
        logger.info(f"Cache hit for analysis request: {cache_key}")
        return cached_result
    
    logs.append("Cache miss: Performing new analysis")
    
    # Extract text from resume
    try:
        logs.append("Extracting text from resume file...")
        filename = file.filename or "unknown"
        resume_text = extract_resume_text(data, filename, file.content_type)
        logs.append(f"Resume text extracted successfully: {len(resume_text)} characters")
        logs.append(f"Resume text preview: {resume_text[:500]}...")
        if not resume_text.strip():
            logs.append("ERROR: No text extracted from resume")
            return {
                "error": True,
                "stage": "text_extraction",
                "message": "No text could be extracted from the uploaded file. Please ensure it's a valid PDF or DOCX with readable text.",
                "logs": logs
            }
    except ValueError as e:
        logs.append(f"Text extraction failed: {e}")
        return {
            "error": True,
            "stage": "text_extraction", 
            "message": str(e),
            "logs": logs
        }
    except Exception as e:
        logs.append(f"Unexpected error during text extraction: {e}")
        return {
            "error": True,
            "stage": "text_extraction",
            "message": "Failed to process the uploaded file. Please ensure it's a valid PDF or DOCX.",
            "logs": logs
        }
    
    # Analyze the resume
    result = analyze_resume(resume_text, job_description)
    result["logs"] = logs + result.get("logs", [])
    logs.append(f"Analysis complete. Result type: {'error' if 'error' in result else 'success'}")
    
    # Cache the result if successful
    if "error" not in result:
        analysis_cache[cache_key] = result.copy()
        logger.info(f"Cached analysis result for key: {cache_key}")
    
    # Ensure consistent return format with all required fields
    if "error" not in result:
        # Add explicit fields for frontend compatibility
        result["match_score"] = result.get("score", 0)
        result["sentiment"] = result.get("sentiment_analysis", {}).get("sentiment", "neutral")
        result["professional_tone"] = result.get("sentiment_analysis", {}).get("professional_tone", "medium")
        result["communication_clarity"] = result.get("sentiment_analysis", {}).get("communication_clarity", "moderate")
        result["matching_skills"] = result.get("matchingSkills", [])
        result["missing_skills"] = result.get("missingSkills", [])
        result["improvement_suggestions"] = result.get("suggestions", [])
    
    return result


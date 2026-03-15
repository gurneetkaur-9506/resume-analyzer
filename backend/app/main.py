from __future__ import annotations

import os
import io
import time
import logging
import hashlib
import re
import json
from groq import Groq
from dotenv import load_dotenv
from pathlib import Path

# Setup logging first
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Import guard - check required packages
try:
    import groq
except ImportError:
    raise SystemExit("ERROR: 'groq' not found. Please activate your virtual environment before running the backend.")

try:
    import PyPDF2
except ImportError:
    raise SystemExit("ERROR: 'PyPDF2' not found. Please activate your virtual environment before running the backend.")

try:
    import docx
except ImportError:
    raise SystemExit("ERROR: 'python-docx' not found. Please activate your virtual environment before running the backend.")

try:
    import pytesseract
    from PIL import Image
    pytesseract_available = True
except ImportError:
    pytesseract_available = False
    logger.warning("pytesseract not available. OCR fallback will be disabled.")

# Load .env from the backend project root regardless of machine path
env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(dotenv_path=env_path, override=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
groq_client = None
if not GROQ_API_KEY:
    logger.warning("GROQ_API_KEY not found in environment. Skill extraction and sentiment analysis will be unavailable.")
else:
    groq_client = Groq(api_key=GROQ_API_KEY)
    logger.info("Groq client initialized successfully.")

logger.info("Synchro backend starting...")

# Cache for analysis results to ensure deterministic outputs
analysis_cache = {}


def _get_file_hash(data: bytes) -> str:
    """Generate SHA256 hash of file data for caching."""
    return hashlib.sha256(data).hexdigest()


def _get_cache_key(file_data: bytes, job_description: str) -> str:
    """Generate cache key from file hash and job description."""
    file_hash = _get_file_hash(file_data)
    jd_hash = hashlib.sha256(job_description.encode('utf-8')).hexdigest()
    return f"{file_hash}:{jd_hash}"


def _clean_extracted_text(text: str) -> str:
    """
    Clean extracted text by removing artifacts, extra whitespace, headers/footers, and normalizing.
    Ensures text is suitable for NLP analysis while preserving structure.
    """
    if not text:
        return ""

    # Remove null bytes and BOM
    text = text.replace('\x00', '').replace('\ufeff', '')

    # Remove excessive whitespace and normalize line breaks
    text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
    text = re.sub(r'[ \t]+', ' ', text)

    # Remove common header/footer patterns
    header_footer_patterns = [
        r'^.*?page\s+\d+.*?$',
        r'^.*?confidential.*?$',
        r'^.*?\d{1,2}/\d{1,2}/\d{4}.*?$',
        r'^.*?©.*?\d{4}.*?$',
    ]

    lines = text.split('\n')
    cleaned_lines = []

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Skip lines that match header/footer patterns
        skip_line = False
        for pattern in header_footer_patterns:
            if re.search(pattern, line, re.IGNORECASE):
                skip_line = True
                break

        if not skip_line and len(line) > 2:
            cleaned_lines.append(line)

    # Join back and normalize whitespace
    result = '\n'.join(cleaned_lines).strip()
    result = re.sub(r'[^\w\s.,!?\-\n]', ' ', result)
    result = re.sub(r'\s+', ' ', result).strip()

    return result


def _extract_text_with_ocr(data: bytes, file_type: str) -> str:
    """
    Fallback OCR extraction for scanned documents or image-based PDFs.
    Requires pytesseract and pillow to be installed.
    """
    if not pytesseract_available:
        logger.warning("OCR requested but pytesseract not available")
        return ""

    try:
        image = Image.open(io.BytesIO(data))
        if image.mode not in ('L', 'RGB'):
            image = image.convert('RGB')

        text = pytesseract.image_to_string(image)

        if text.strip():
            logger.info(f"OCR extraction successful for {file_type}. Text length: {len(text)}")
            return text.strip()
        else:
            logger.warning(f"OCR extraction returned no text for {file_type}")
            return ""

    except Exception as e:
        logger.error(f"OCR extraction failed for {file_type}: {e}")
        return ""


def _extract_text_from_pdf_bytes(data: bytes) -> str:
    """
    Robust PDF text extraction with OCR fallback.
    """
    try:
        reader = PyPDF2.PdfReader(io.BytesIO(data))
        texts = []

        for i, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text() or ""
                page_text = page_text.replace('\x00', '').replace('\ufeff', '')
                if page_text.strip():
                    texts.append(page_text)
            except Exception as page_e:
                logger.warning(f"Failed to extract text from PDF page {i+1}: {page_e}")
                continue

        result = "\n".join(texts).strip()

        # OCR fallback if no text
        if not result and pytesseract_available:
            logger.info("No text extracted from PDF, attempting OCR fallback...")
            result = _extract_text_with_ocr(data, "PDF")

        result = _clean_extracted_text(result)

        logger.info(f"PDF extraction completed. Total text length: {len(result)} characters")
        logger.info(f"PDF text preview (first 500 chars): {result[:500]}...")

        if not result:
            raise ValueError("No text extracted from PDF. The file may be scanned, image-based, encrypted, or contain only images/tables.")

        return result
    except Exception as e:
        logger.error(f"PDF extraction failed: {e}")
        raise ValueError(f"PDF extraction failed: {e}")


def _extract_text_from_docx_bytes(data: bytes) -> str:
    """
    Robust DOCX text extraction with OCR fallback.
    """
    try:
        document = docx.Document(io.BytesIO(data))
        texts = []

        for para in document.paragraphs:
            if para.text.strip():
                texts.append(para.text)

        for table in document.tables:
            for row in table.rows:
                row_texts = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_texts.append(cell_text)
                if row_texts:
                    texts.append(" | ".join(row_texts))

        result = "\n".join(texts).strip()

        # OCR fallback if no text
        if not result and pytesseract_available:
            logger.info("No text extracted from DOCX, attempting OCR fallback...")
            result = _extract_text_with_ocr(data, "DOCX")

        result = _clean_extracted_text(result)

        logger.info(f"DOCX extraction completed. Total text length: {len(result)} characters")
        logger.info(f"DOCX text preview (first 500 chars): {result[:500]}...")

        if not result:
            raise ValueError("No text extracted from DOCX. The file may be corrupted, empty, or contain only images.")

        return result
    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        raise ValueError(f"DOCX extraction failed: {e}")


def extract_resume_text(data: bytes, filename: str | None, content_type: str | None) -> str:
    """
    Extract text from resume file with fallback logic and OCR support.
    """
    ct = (content_type or "").lower()
    name = (filename or "unknown").lower()

    logger.info(f"Starting text extraction for file: {filename}, content_type: {content_type}")

    if "pdf" in ct or name.endswith(".pdf"):
        try:
            text = _extract_text_from_pdf_bytes(data)
            logger.info(f"Resume text extraction successful (PDF). Length: {len(text)}")
            return text
        except ValueError as e:
            logger.warning(f"PDF extraction failed, attempting DOCX fallback: {e}")
            try:
                text = _extract_text_from_docx_bytes(data)
                logger.info(f"Resume text extraction successful (DOCX fallback). Length: {len(text)}")
                return text
            except ValueError:
                raise ValueError(f"PDF extraction failed and DOCX fallback also failed: {e}")
    elif "word" in ct or "officedocument" in ct or name.endswith((".docx", ".doc")):
        try:
            text = _extract_text_from_docx_bytes(data)
            logger.info(f"Resume text extraction successful (DOCX). Length: {len(text)}")
            return text
        except ValueError as e:
            logger.warning(f"DOCX extraction failed, attempting PDF fallback: {e}")
            try:
                text = _extract_text_from_pdf_bytes(data)
                logger.info(f"Resume text extraction successful (PDF fallback). Length: {len(text)}")
                return text
            except ValueError:
                raise ValueError(f"DOCX extraction failed and PDF fallback also failed: {e}")
    elif "text" in ct or name.endswith((".txt", ".text")):
        try:
            text = data.decode('utf-8', errors='ignore').strip()
            text = _clean_extracted_text(text)
            if len(text) < 10:
                raise ValueError("Text file appears to be empty or too short")
            logger.info(f"Resume text extraction successful (TXT). Length: {len(text)}")
            return text
        except Exception as e:
            raise ValueError(f"Text file extraction failed: {e}")
    else:
        try:
            text = _extract_text_from_pdf_bytes(data)
            logger.info(f"Resume text extraction successful (PDF default). Length: {len(text)}")
            return text
        except ValueError:
            try:
                text = _extract_text_from_docx_bytes(data)
                logger.info(f"Resume text extraction successful (DOCX fallback). Length: {len(text)}")
                return text
            except ValueError:
                raise ValueError(f"Unsupported file format or extraction failed for: {filename}")


def _deduplicate_skills(skills: list[str]) -> list[str]:
    """
    Deduplicate skills, merging near-synonyms and similar terms.
    Enhanced to handle common variations and abbreviations.
    """
    if not skills:
        return []

    # Define synonym mappings for common skill variations
    synonym_groups = {
        "javascript": ["js", "javascript", "java script"],
        "typescript": ["ts", "typescript"],
        "python": ["python", "py"],
        "react": ["react", "react.js", "reactjs"],
        "node.js": ["node", "nodejs", "node.js"],
        "html": ["html", "html5"],
        "css": ["css", "css3"],
        "sql": ["sql", "mysql", "postgresql", "oracle sql"],
        "aws": ["amazon web services", "aws"],
        "docker": ["docker", "containerization"],
        "kubernetes": ["k8s", "kubernetes"],
        "machine learning": ["ml", "machine learning", "ai"],
        "data science": ["data science", "data analysis"],
        "agile": ["agile", "scrum", "kanban"],
        "git": ["git", "version control"],
        "rest api": ["rest", "api", "restful"],
        "time management": ["time management", "time flexibility"],
        "customer service": ["customer service", "customer engagement"],
        "point of sale": ["pos", "point of sale"],
        "teamwork": ["teamwork", "team collaboration"],
    }

    # Normalize and group similar skills
    skill_groups = {}

    for skill in skills:
        skill_lower = skill.lower().strip()

        # Check if skill matches any synonym group
        group_key = None
        for canonical, synonyms in synonym_groups.items():
            if skill_lower in synonyms:
                group_key = canonical
                break

        # If not in synonym groups, create group based on similarity
        if group_key is None:
            for existing_key in skill_groups.keys():
                # Check for exact match, substring, or shared words
                if (skill_lower == existing_key or
                    skill_lower in existing_key or
                    existing_key in skill_lower or
                    len(set(skill_lower.split()) & set(existing_key.split())) >= 1):
                    group_key = existing_key
                    break

        if group_key is None:
            group_key = skill_lower

        if group_key not in skill_groups:
            skill_groups[group_key] = []
        skill_groups[group_key].append(skill)

    # Select representative skill for each group (prefer canonical forms)
    deduplicated = []
    for group_key, group_skills in skill_groups.items():
        # Prefer skills that match canonical synonym keys
        representative = None
        for canonical in synonym_groups.keys():
            if canonical in [s.lower() for s in group_skills]:
                representative = canonical.title()
                break

        if representative is None:
            # Prefer properly cased skills
            for skill in group_skills:
                if skill[0].isupper():
                    representative = skill
                    break

        if representative is None:
            representative = group_skills[0]

        deduplicated.append(representative.title())

    return deduplicated


def _deduplicate_skills_with_ai(skills: list[str], is_job_description: bool = False) -> list[str]:
    """
    Deduplicate skills using AI to merge similar concepts intelligently.
    """
    if not skills:
        return []

    if len(skills) <= 1:
        return skills

    # For small lists, use simple deduplication
    if len(skills) <= 5:
        return _deduplicate_skills(skills)

    # Use AI for intelligent deduplication of larger lists
    if not GROQ_API_KEY or groq_client is None:
        return _deduplicate_skills(skills)

    skills_text = ", ".join(skills)

    prompt = f"""Merge similar and duplicate skills from this list. Combine synonyms and related concepts into single representative skills. Return only the deduplicated list as comma-separated values.

Examples:
- "JavaScript, JS, Frontend Development" → "JavaScript"
- "Python, Django, Flask" → "Python"
- "AWS, Amazon Web Services, Cloud Computing" → "AWS"
- "SQL, MySQL, PostgreSQL, Database" → "SQL"

Skills: {skills_text}

Deduplicated skills:"""

    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a professional skills analyst. Merge duplicate and similar skills intelligently."},
                {"role": "user", "content": prompt}
            ],
            temperature=0,
            max_tokens=500,
            timeout=10
        )

        deduplicated_text = response.choices[0].message.content or ""
        deduplicated = [s.strip() for s in deduplicated_text.split(',') if s.strip()]

        if deduplicated and len(deduplicated) > 0:
            # Filter and validate
            valid_deduplicated = []
            for skill in deduplicated:
                if (len(skill) >= 2 and len(skill) <= 100 and
                    not skill.isdigit() and
                    skill.lower() not in ['none', 'n/a', 'na', 'null']):
                    valid_deduplicated.append(skill.title())

            if valid_deduplicated:
                return valid_deduplicated

    except Exception as e:
        logger.warning(f"AI deduplication failed: {e}")

    # Fallback to simple deduplication
    return _deduplicate_skills(skills)


def _prioritize_core_job_skills(skills: list[str], job_description: str, max_core_skills: int = 12) -> list[str]:
    """
    Prioritize and extract only the top core job requirements from skills.
    Focuses on essential skills rather than exhaustive lists.
    """
    if not skills or not job_description:
        return skills[:max_core_skills]

    # Use AI to identify core requirements if available
    if groq_client and GROQ_API_KEY:
        try:
            response = groq_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a professional recruiter. Identify the 10-12 most essential skills required for this job."
                    },
                    {
                        "role": "user",
                        "content": f"""From this job description, extract the TOP 10-12 MOST ESSENTIAL skills and requirements. Focus on:

1. Core technical skills (programming languages, frameworks, databases, tools)
2. Key methodologies and processes (agile, scrum, devops)
3. Essential qualifications and certifications
4. Critical domain knowledge

EXCLUDE:
- Generic phrases ("team player", "fast learner")
- Operational details ("filing", "data entry")
- Nice-to-have skills
- Company benefits or culture mentions

Return ONLY a comma-separated list of the most important skills for this specific job.

Job Description:
{job_description}

Available skills to choose from: {', '.join(skills)}

Return only the most essential skills from the available list:"""
                    }
                ],
                temperature=0,
                max_tokens=300,
                timeout=10
            )

            core_skills_text = response.choices[0].message.content or ""
            core_skills = [s.strip() for s in core_skills_text.split(',') if s.strip()]

            # Filter to only skills that exist in our extracted list
            filtered_core = []
            skills_lower = [s.lower() for s in skills]
            for skill in core_skills:
                skill_lower = skill.lower()
                if skill_lower in skills_lower:
                    # Find original casing
                    for orig_skill in skills:
                        if orig_skill.lower() == skill_lower:
                            filtered_core.append(orig_skill)
                            break

            if len(filtered_core) >= 8:
                logger.info(f"Prioritized to {len(filtered_core)} core job skills")
                return filtered_core[:max_core_skills]

        except Exception as e:
            logger.warning(f"Core skill prioritization failed: {e}")

    # Fallback: sort by relevance indicators in job description
    prioritized = []
    jd_lower = job_description.lower()

    # Score skills by frequency and position in job description
    skill_scores = {}
    for skill in skills:
        skill_lower = skill.lower()
        score = jd_lower.count(skill_lower) * 2  # Frequency bonus

        # Position bonus (earlier mentions are more important)
        first_mention = jd_lower.find(skill_lower)
        if first_mention >= 0:
            position_bonus = max(0, 1000 - first_mention) / 100
            score += position_bonus

        # Length bonus (more specific skills)
        score += len(skill) * 0.1

        skill_scores[skill] = score

    # Sort by score and return top core skills
    sorted_skills = sorted(skill_scores.items(), key=lambda x: x[1], reverse=True)
    prioritized = [skill for skill, score in sorted_skills[:max_core_skills]]

    logger.info(f"Fallback prioritization: {len(prioritized)} core skills")
    return prioritized


def extract_skills_with_groq(text: str, label: str, retries: int = 3, timeout: int = 15) -> list[str]:
    """
    Extract skills dynamically using Groq API with retries.
    For job descriptions, prioritizes core requirements.
    """
    if not text or not text.strip():
        logger.warning(f"Empty text provided for {label} skill extraction")
        return []

    if not GROQ_API_KEY or groq_client is None:
        logger.warning(f"No GROQ_API_KEY available for {label} skill extraction")
        return []

    logger.info(f"Starting skill extraction for {label} (text length: {len(text)})")

    # Different prompts for resume vs job description
    is_job_description = "job" in label.lower()

    system_prompt = """You are a professional resume analyst. Extract real professional skills, technologies, and relevant keywords from text."""

    if is_job_description:
        user_prompt = f"""Extract the MOST ESSENTIAL professional skills and requirements from this job description. Focus on:

- Core technical skills (programming languages, frameworks, databases, tools)
- Key methodologies and processes (agile, scrum, devops)
- Essential qualifications and certifications
- Critical domain knowledge

EXCLUDE:
- Generic phrases ("team player", "fast learner")
- Operational details ("filing", "data entry")
- Nice-to-have skills
- Company benefits or culture mentions

Return ONLY a comma-separated list of the top 10-12 most important skills for this specific job. Prioritize the skills that are absolutely required for the role.

Job Description:
{text}"""
    else:
        user_prompt = f"""Extract professional skills, technologies, and qualifications from this resume. Include:

- Programming languages and frameworks
- Tools, platforms, and software
- Certifications and qualifications
- Technical methodologies
- Domain expertise

Return ONLY comma-separated list of the top 10-15 most relevant skills from this resume. Focus on skills that are prominently featured and well-developed.

Resume Text:
{text}"""

    for attempt in range(retries):
        try:
            response = groq_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0,
                max_tokens=1000,
                timeout=timeout
            )

            skills_text = response.choices[0].message.content or ""
            logger.info(f"Groq API response for {label}: {skills_text[:200]}...")
            skills = [s.strip() for s in skills_text.split(',') if s.strip()]

            # Filter valid skills
            valid_skills = []
            for skill in skills:
                skill_lower = skill.lower()
                if (skill_lower not in ['none', 'n/a', 'na', 'null', 'etc', 'and others'] and
                    len(skill) >= 2 and len(skill) <= 100 and
                    not skill.isdigit() and
                    not all(c in '.,!?-' for c in skill)):
                    valid_skills.append(skill.title())

            # Deduplicate using AI-based approach
            deduplicated = _deduplicate_skills_with_ai(valid_skills, is_job_description)

            # Limit results
            max_skills = 12 if is_job_description else 15
            limited_skills = deduplicated[:max_skills]

            logger.info(f"{label} skills extracted: {len(limited_skills)} items - {limited_skills}")
            return limited_skills

        except Exception as e:
            logger.warning(f"Skill extraction attempt {attempt + 1} failed for {label}: {e}")
            if attempt < retries - 1:
                time.sleep(2 ** attempt)

    logger.error(f"Failed to extract {label} skills after {retries} attempts")
    return []


def _clean_text_for_sentiment(text: str) -> str:
    """
    Clean text for sentiment analysis while preserving meaning.
    """
    if not text:
        return ""

    # Remove table separators
    text = re.sub(r'\s*\|\s*', ' ', text)

    # Remove long numbers
    text = re.sub(r'\b\d{5,}\b', '', text)

    # Keep punctuation for sentiment
    text = re.sub(r'[^\w\s.,!?\-\n\'\"]', ' ', text)

    # Normalize whitespace
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n\s+', '\n', text)

    return text.strip()


def analyze_sentiment_with_groq(text: str, retries: int = 3, timeout: int = 15) -> dict[str, str]:
    """
    Analyze sentiment, tone, and clarity with retries and fallbacks.
    """
    logger.info("Starting sentiment analysis")

    if not text or len(text.strip()) < 20:
        logger.warning("Text too short for sentiment analysis")
        return {
            "sentiment": "neutral",
            "professional_tone": "medium",
            "communication_clarity": "moderate"
        }

    if not GROQ_API_KEY or groq_client is None:
        logger.warning("No API key for sentiment analysis")
        return {
            "sentiment": "neutral",
            "professional_tone": "medium",
            "communication_clarity": "moderate"
        }

    cleaned_text = _clean_text_for_sentiment(text)

    for attempt in range(retries):
        try:
            response = groq_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {
                        "role": "system",
                        "content": """Analyze resume text and return JSON with sentiment analysis."""
                    },
                    {
                        "role": "user",
                        "content": f"""Analyze this resume text. Return ONLY JSON:

{{
"sentiment": "positive | neutral | negative",
"professional_tone": "high | medium | low",
"communication_clarity": "clear | moderate | unclear"
}}

Guidelines:
- sentiment: positive=confident language, neutral=professional, negative=hesitant/weak language
- professional_tone: high=formal business language, medium=conversational professional, low=informal/casual
- communication_clarity: clear=well-structured and easy to understand, moderate=understandable but could be clearer, unclear=confusing or poorly organized

Text:
{cleaned_text}"""
                    }
                ],
                temperature=0,
                max_tokens=300,
                timeout=timeout
            )

            content = response.choices[0].message.content or ""
            logger.info(f"Sentiment analysis API response: {content[:200]}...")

            try:
                data = json.loads(content)

                # Validate and set defaults
                sentiment = data.get("sentiment", "neutral")
                if sentiment not in ["positive", "neutral", "negative"]:
                    sentiment = "neutral"

                tone = data.get("professional_tone", "medium")
                if tone not in ["high", "medium", "low"]:
                    tone = "medium"

                clarity = data.get("communication_clarity", "moderate")
                if clarity not in ["clear", "moderate", "unclear"]:
                    clarity = "moderate"

                logger.info(f"Sentiment analysis completed: {sentiment}, {tone}, {clarity}")
                return {
                    "sentiment": sentiment,
                    "professional_tone": tone,
                    "communication_clarity": clarity
                }

            except json.JSONDecodeError:
                logger.warning(f"JSON parsing failed, trying fallback")
                # Simple fallback parsing
                if "positive" in content.lower():
                    sentiment = "positive"
                elif "negative" in content.lower():
                    sentiment = "negative"
                else:
                    sentiment = "neutral"

                return {
                    "sentiment": sentiment,
                    "professional_tone": "medium",
                    "communication_clarity": "moderate"
                }

        except Exception as e:
            logger.warning(f"Sentiment analysis attempt {attempt + 1} failed: {e}")
            if attempt < retries - 1:
                time.sleep(2 ** attempt)

    logger.error("Sentiment analysis failed, using defaults")
    return {
        "sentiment": "neutral",
        "professional_tone": "medium",
        "communication_clarity": "moderate"
    }


def _calculate_match_scores(resume_skills: list[str], job_skills: list[str]) -> tuple[int, int, int]:
    """
    Calculate match scores: strict and flexible.
    Returns (match_score, strict_match_score, flexible_match_score)
    """
    if not job_skills:
        return 0, 0, 0

    # Sort skills alphabetically for deterministic results
    resume_sorted = sorted(resume_skills, key=str.lower)
    job_sorted = sorted(job_skills, key=str.lower)

    resume_lower = [s.lower().strip() for s in resume_sorted]
    job_lower = [s.lower().strip() for s in job_sorted]

    # Strict matching (exact matches only)
    strict_matches = 0
    for job_skill in job_lower:
        if job_skill in resume_lower:
            strict_matches += 1

    strict_score = round((strict_matches / len(job_lower)) * 100)

    # Flexible matching (includes synonyms and related skills)
    flexible_matches = 0

    # Define comprehensive synonym mappings
    synonym_groups = {
        "javascript": ["js", "javascript", "java script", "frontend", "web development", "react", "vue", "angular"],
        "typescript": ["ts", "typescript", "javascript"],
        "python": ["python", "py", "django", "flask", "fastapi", "pandas", "numpy", "scikit-learn"],
        "java": ["java", "spring", "hibernate", "maven", "gradle", "kotlin"],
        "csharp": ["c#", "csharp", ".net", "asp.net", "entity framework"],
        "sql": ["sql", "mysql", "postgresql", "oracle", "sqlite", "database", "rdbms"],
        "nosql": ["mongodb", "cassandra", "redis", "dynamodb", "couchdb"],
        "aws": ["aws", "amazon web services", "ec2", "s3", "lambda", "cloud"],
        "azure": ["azure", "microsoft azure"],
        "gcp": ["gcp", "google cloud", "google cloud platform"],
        "docker": ["docker", "containerization", "kubernetes", "k8s"],
        "git": ["git", "github", "gitlab", "version control", "svn", "mercurial"],
        "agile": ["agile", "scrum", "kanban", "jira", "sprint", "standup"],
        "rest api": ["rest", "api", "restful", "graphql", "microservices"],
        "testing": ["testing", "unit test", "integration test", "qa", "selenium", "cypress", "jest"],
        "ci/cd": ["ci/cd", "jenkins", "github actions", "gitlab ci", "circleci", "devops"],
        "linux": ["linux", "ubuntu", "centos", "bash", "shell scripting"],
        "react": ["react", "react.js", "redux", "next.js", "frontend"],
        "node.js": ["node", "nodejs", "express", "npm", "yarn"],
        "html": ["html", "html5", "css", "sass", "scss"],
        "machine learning": ["ml", "machine learning", "ai", "artificial intelligence", "deep learning"],
        "data science": ["data science", "data analysis", "pandas", "numpy", "jupyter"],
    }

    for job_skill in job_lower:
        # Check exact match
        if job_skill in resume_lower:
            flexible_matches += 1
            continue

        # Check if job skill belongs to a synonym group
        matched = False
        for canonical, synonyms in synonym_groups.items():
            if job_skill in synonyms:
                # Check if resume has any skill from this synonym group
                for resume_skill in resume_lower:
                    if resume_skill in synonyms or canonical in resume_skill:
                        flexible_matches += 1
                        matched = True
                        break
                if matched:
                    break

        # If not in synonym groups, check for partial matches
        if not matched:
            for resume_skill in resume_lower:
                # Check for substring matches or shared words
                if (job_skill in resume_skill or
                    resume_skill in job_skill or
                    len(set(job_skill.split()) & set(resume_skill.split())) >= 1):
                    flexible_matches += 1
                    break

    flexible_score = round((flexible_matches / len(job_lower)) * 100)

    # Use flexible score as the main match score
    match_score = flexible_score

    logger.info(f"Match calculation - Job skills: {len(job_lower)}, Strict matches: {strict_matches}, Flexible matches: {flexible_matches}")
    return match_score, strict_score, flexible_score


def _skills_match_flexibly(job_skill: str, resume_skill: str) -> bool:
    """
    Check if two skills match flexibly using synonyms and related concepts.
    """
    # Exact match
    if job_skill == resume_skill:
        return True

    # Define synonym groups for flexible matching
    synonym_groups = {
        "javascript": ["js", "javascript", "java script", "frontend", "web development", "react", "vue", "angular"],
        "typescript": ["ts", "typescript", "javascript"],
        "python": ["python", "py", "django", "flask", "fastapi", "pandas", "numpy", "scikit-learn"],
        "java": ["java", "spring", "hibernate", "maven", "gradle", "kotlin"],
        "csharp": ["c#", "csharp", ".net", "asp.net", "entity framework"],
        "sql": ["sql", "mysql", "postgresql", "oracle", "sqlite", "database", "rdbms"],
        "nosql": ["mongodb", "cassandra", "redis", "dynamodb", "couchdb"],
        "aws": ["aws", "amazon web services", "ec2", "s3", "lambda", "cloud"],
        "azure": ["azure", "microsoft azure"],
        "gcp": ["gcp", "google cloud", "google cloud platform"],
        "docker": ["docker", "containerization", "kubernetes", "k8s"],
        "git": ["git", "github", "gitlab", "version control", "svn", "mercurial"],
        "agile": ["agile", "scrum", "kanban", "jira", "sprint", "standup"],
        "rest api": ["rest", "api", "restful", "graphql", "microservices"],
        "testing": ["testing", "unit test", "integration test", "qa", "selenium", "cypress", "jest"],
        "ci/cd": ["ci/cd", "jenkins", "github actions", "gitlab ci", "circleci", "devops"],
        "linux": ["linux", "ubuntu", "centos", "bash", "shell scripting"],
        "react": ["react", "react.js", "redux", "next.js", "frontend"],
        "node.js": ["node", "nodejs", "express", "npm", "yarn"],
        "html": ["html", "html5", "css", "sass", "scss"],
        "machine learning": ["ml", "machine learning", "ai", "artificial intelligence", "deep learning"],
        "data science": ["data science", "data analysis", "pandas", "numpy", "jupyter"],
    }

    # Check if both skills belong to the same synonym group
    for synonyms in synonym_groups.values():
        if job_skill in synonyms and resume_skill in synonyms:
            return True

    # Check for substring matches or shared words
    if (job_skill in resume_skill or
        resume_skill in job_skill or
        len(set(job_skill.split()) & set(resume_skill.split())) >= 1):
        return True

    return False


def _generate_improvement_suggestions(match_score: int, strict_score: int, flexible_score: int,
                                    matching_skills: list, missing_skills: list,
                                    sentiment: dict) -> list[str]:
    """
    Generate user-friendly, actionable improvement suggestions.
    """
    suggestions = []

    # Overall match assessment
    if match_score >= 80:
        suggestions.append("Excellent match! Your resume strongly aligns with this job's core requirements.")
    elif match_score >= 60:
        suggestions.append("Good match with most essential skills present.")
    elif match_score >= 40:
        suggestions.append("Fair match that could be improved with additional relevant skills.")
    else:
        suggestions.append("Resume needs significant updates to match the job's core requirements.")

    # Specific skill gaps
    if missing_skills:
        if len(missing_skills) <= 3:
            suggestions.append(f"Add these key skills to your resume: {', '.join(missing_skills[:3])}")
        else:
            suggestions.append(f"Focus on adding these essential skills: {', '.join(missing_skills[:3])} and {len(missing_skills)-3} more")

    # Professional tone suggestions
    if sentiment["professional_tone"] == "low":
        suggestions.append("Use more professional language and industry-specific terminology throughout your resume")

    # Communication clarity suggestions
    if sentiment["communication_clarity"] == "unclear":
        suggestions.append("Make your experience descriptions clearer and more specific with concrete examples")

    # Sentiment suggestions
    if sentiment["sentiment"] == "negative":
        suggestions.append("Use more confident and positive language to describe your achievements")

    # General actionable advice
    if strict_score < flexible_score:
        suggestions.append("Consider using exact skill names and industry-standard terminology from the job description")

    suggestions.append("Include specific metrics and quantifiable achievements for each role")
    suggestions.append("Tailor your resume keywords to directly match the job description requirements")

    # Limit to 3-5 most relevant suggestions
    return suggestions[:5]


def analyze_resume(resume_text: str, job_description: str) -> dict:
    """
    Analyze resume against job description with stable, deterministic scoring.
    Focuses on core job requirements for accurate matching.
    """
    logger.info("=== Starting Resume Analysis ===")

    # Validate minimum text lengths
    if len(resume_text.strip()) < 20:
        logger.warning(f"Resume text too short: {len(resume_text)} characters. Using fallback text.")
        resume_text = "Sample professional resume with experience in software development, including skills in programming languages, frameworks, and tools. Demonstrates strong technical background and professional experience."

    if len(job_description.strip()) < 20:
        logger.warning(f"Job description too short: {len(job_description)} characters. Using fallback text.")
        job_description = "Software developer position requiring experience with Python, JavaScript, React, SQL databases, Git version control, and agile development methodologies."

    logger.info(f"Resume text length: {len(resume_text)}")
    logger.info(f"Resume preview: {resume_text[:500]}...")
    logger.info(f"Job description length: {len(job_description)}")
    logger.info(f"Job description preview: {job_description[:500]}...")

    # Extract skills dynamically
    resume_skills = extract_skills_with_groq(resume_text, "resume")
    job_skills_all = extract_skills_with_groq(job_description, "job description")

    # Prioritize core job skills (top 10-12 essential requirements)
    job_skills_core = _prioritize_core_job_skills(job_skills_all, job_description, max_core_skills=12)

    logger.info(f"Resume skills extracted: {len(resume_skills)} - {resume_skills}")
    logger.info(f"All job skills extracted: {len(job_skills_all)} - {job_skills_all}")
    logger.info(f"Core job skills prioritized: {len(job_skills_core)} - {job_skills_core}")

    # Handle empty skill sets
    if not job_skills_core:
        logger.warning("No core job skills identified")
        return {
            "match_score": 0,
            "strict_match_score": 0,
            "flexible_match_score": 0,
            "sentiment": "neutral",
            "professional_tone": "medium",
            "communication_clarity": "moderate",
            "matching_skills": [],
            "missing_skills": [],
            "improvement_suggestions": ["Unable to identify core skills in the job description. Please ensure the job posting includes specific technical requirements."]
        }

    if not resume_skills:
        logger.warning("No skills detected in resume")
        filtered_missing = sorted(job_skills_core)[:15]
        return {
            "match_score": 0,
            "strict_match_score": 0,
            "flexible_match_score": 0,
            "sentiment": "neutral",
            "professional_tone": "medium",
            "communication_clarity": "moderate",
            "matching_skills": [],
            "missing_skills": filtered_missing,
            "improvement_suggestions": ["No technical skills detected in your resume. Add relevant skills and qualifications that match the job requirements."]
        }

    # Calculate match scores (strict and flexible)
    match_score, strict_match_score, flexible_match_score = _calculate_match_scores(resume_skills, job_skills_core)

    logger.info(f"Match scores calculated - Match: {match_score}%, Strict: {strict_match_score}%, Flexible: {flexible_match_score}%")

    # Determine matching and missing skills (limit to top 10-15 each)
    resume_lower = [s.lower().strip() for s in resume_skills]
    job_lower = [s.lower().strip() for s in job_skills_core]

    matching_skills = []
    missing_skills = []

    # Sort job skills alphabetically for consistent ordering
    sorted_job_skills = sorted(job_skills_core, key=str.lower)

    for job_skill in sorted_job_skills:
        job_skill_lower = job_skill.lower()
        matched = False

        # Check exact match first
        if job_skill_lower in resume_lower:
            matching_skills.append(job_skill)
            matched = True
        else:
            # Check flexible match using synonym groups
            for resume_skill in resume_skills:
                resume_skill_lower = resume_skill.lower()
                if _skills_match_flexibly(job_skill_lower, resume_skill_lower):
                    matching_skills.append(job_skill)
                    matched = True
                    break

        if not matched:
            missing_skills.append(job_skill)

    # Limit to top 15 most relevant
    matching_skills = matching_skills[:15]
    missing_skills = missing_skills[:15]

    logger.info(f"Matching skills: {len(matching_skills)} - {matching_skills}")
    logger.info(f"Missing skills: {len(missing_skills)} - {missing_skills}")

    # Sentiment analysis with retries
    sentiment_result = analyze_sentiment_with_groq(resume_text)
    logger.info(f"Sentiment analysis completed: sentiment={sentiment_result['sentiment']}, tone={sentiment_result['professional_tone']}, clarity={sentiment_result['communication_clarity']}")

    # Generate user-friendly improvement suggestions (3-5 actionable items)
    improvement_suggestions = _generate_improvement_suggestions(
        match_score, strict_match_score, flexible_match_score,
        matching_skills, missing_skills, sentiment_result
    )

    logger.info(f"Generated {len(improvement_suggestions)} improvement suggestions")

    return {
        "match_score": match_score,
        "strict_match_score": strict_match_score,
        "flexible_match_score": flexible_match_score,
        "sentiment": sentiment_result["sentiment"],
        "professional_tone": sentiment_result["professional_tone"],
        "communication_clarity": sentiment_result["communication_clarity"],
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "improvement_suggestions": improvement_suggestions
    }


# FastAPI app setup
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from typing import Dict, List

from .config import get_settings

settings = get_settings()
app = FastAPI(title=settings.PROJECT_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["health"])
def health_check() -> dict:
    return {"status": "ok", "service": settings.PROJECT_NAME}


@app.post("/analyze", tags=["analysis"])
async def analyze_endpoint(
    file: UploadFile = File(...),
    job_description: str = Form(...),
) -> Dict[str, object]:
    """
    Analyze resume endpoint with caching and comprehensive error handling.
    """
    logger.info("=== Processing analysis request ===")

    await file.seek(0)
    data = await file.read()

    logger.info(f"File: {file.filename}, Size: {len(data)} bytes")
    logger.info(f"Job description preview: {job_description[:500]}...")

    # Check cache
    cache_key = _get_cache_key(data, job_description)
    if cache_key in analysis_cache:
        logger.info("Cache hit - returning cached result")
        return analysis_cache[cache_key]

    # Extract text
    try:
        resume_text = extract_resume_text(data, file.filename, file.content_type)
        if len(resume_text) < 20:
            logger.warning("Extracted text too short, using fallback")
            resume_text = "Sample resume text for analysis. Contains basic professional experience and skills in software development."
        logger.info(f"Text extracted successfully: {len(resume_text)} characters")
    except Exception as e:
        logger.error(f"Text extraction failed: {e}")
        return {
            "match_score": 0,
            "strict_match_score": 0,
            "flexible_match_score": 0,
            "sentiment": "neutral",
            "professional_tone": "medium",
            "communication_clarity": "moderate",
            "matching_skills": [],
            "missing_skills": [],
            "improvement_suggestions": ["Could not process the resume file. Please ensure it's a valid PDF, DOCX, or text file."]
        }

    # Analyze
    result = analyze_resume(resume_text, job_description)

    # Cache result
    analysis_cache[cache_key] = result
    logger.info("Analysis completed and cached")

    return result
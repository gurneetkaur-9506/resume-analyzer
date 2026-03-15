"""
Semantic Resume-Job Matching using Sentence Transformers
"""

from sentence_transformers import SentenceTransformer, util
import torch
import numpy as np
from typing import List, Tuple, Dict
import pandas as pd

class SemanticMatcher:
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        """Initialize with a lightweight sentence transformer model."""
        self.model = SentenceTransformer(model_name)

    def compute_similarity(self, resume_phrases: List[str], job_phrases: List[str]) -> List[Dict]:
        """
        Compare resume phrases with job description phrases using semantic similarity.

        Args:
            resume_phrases: List of strings from resume (skills/experience)
            job_phrases: List of strings from job description

        Returns:
            List of dictionaries with match results
        """
        if not resume_phrases or not job_phrases:
            return []

        # Encode all phrases
        all_phrases = resume_phrases + job_phrases
        embeddings = self.model.encode(all_phrases, convert_to_tensor=True)

        # Split embeddings
        resume_embeddings = embeddings[:len(resume_phrases)]
        job_embeddings = embeddings[len(resume_phrases):]

        results = []

        # For each resume phrase, find the most similar job phrase
        for i, resume_phrase in enumerate(resume_phrases):
            # Compute cosine similarities with all job phrases
            similarities = util.cos_sim(resume_embeddings[i], job_embeddings)[0]

            # Find the best match
            best_idx = torch.argmax(similarities).item()
            best_score = similarities[best_idx].item()
            best_job_phrase = job_phrases[best_idx]

            results.append({
                'resume_phrase': resume_phrase,
                'job_phrase': best_job_phrase,
                'similarity_score': round(best_score, 3)
            })

        return results

    def print_results_table(self, results: List[Dict]) -> None:
        """Print results in a formatted table."""
        if not results:
            print("No results to display.")
            return

        print("\n" + "="*80)
        print("RESUME-JOB SEMANTIC MATCHING RESULTS")
        print("="*80)
        print(f"{'Resume Phrase':<25} {'Job Phrase':<25} {'Similarity':<10}")
        print("-"*80)

        for result in results:
            resume = result['resume_phrase'][:24] + "..." if len(result['resume_phrase']) > 24 else result['resume_phrase']
            job = result['job_phrase'][:24] + "..." if len(result['job_phrase']) > 24 else result['job_phrase']
            score = f"{result['similarity_score']:.3f}"
            print(f"{resume:<25} {job:<25} {score:<10}")

        print("="*80)

def match_resume_to_job(resume_phrases: List[str], job_phrases: List[str], model_name: str = 'all-MiniLM-L6-v2') -> List[Dict]:
    """
    Convenience function to match resume phrases to job description phrases.

    Args:
        resume_phrases: List of resume skills/experience phrases
        job_phrases: List of job description phrases
        model_name: Sentence transformer model to use

    Returns:
        List of match results with similarity scores
    """
    matcher = SemanticMatcher(model_name)
    results = matcher.compute_similarity(resume_phrases, job_phrases)
    matcher.print_results_table(results)
    return results

# Example usage
if __name__ == "__main__":
    # Sample resume phrases
    resume_skills = [
        "Python programming",
        "Machine learning algorithms",
        "Data analysis with pandas",
        "SQL database queries",
        "Git version control",
        "REST API development"
    ]

    # Sample job description phrases
    job_requirements = [
        "Proficiency in Python",
        "Experience with ML models",
        "Data manipulation skills",
        "Database management",
        "Version control systems",
        "API design and development",
        "Cloud computing knowledge",
        "Agile development methodology"
    ]

    print("Matching resume skills to job requirements...")
    results = match_resume_to_job(resume_skills, job_requirements)

    # Calculate overall match score
    if results:
        avg_score = sum(r['similarity_score'] for r in results) / len(results)
        print(".3f")
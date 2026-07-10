from pydantic import BaseModel, Field
from .base import call_qwen_agent

class ScorerOutput(BaseModel):
    score: int = Field(description="Suitability score from 0 to 100 against job requirements.")
    confidence: int = Field(description="Evaluation confidence score from 0 to 100. Lower if info is missing or ambiguous.")
    reasoning: str = Field(description="Detailed step-by-step reasoning explaining why this score and confidence was given.")

def run_scorer_agent(candidate_id: int, extracted_data: dict, job_requirements: dict = None) -> ScorerOutput:
    """
    Scorer Agent: Scores candidate suitability against the dynamic job requirements.
    """
    if not job_requirements:
        job_requirements = {
            "role_name": "Backend Engineer",
            "min_years_experience": 3,
            "required_skills": ["Python", "Redis", "RabbitMQ", "Celery", "Kafka", "distributed systems"],
            "required_education": "BS in Computer Science or equivalent"
        }
        
    role_name = job_requirements.get("role_name", "Backend Engineer")
    min_exp = job_requirements.get("min_years_experience", 3)
    skills = job_requirements.get("required_skills", [])
    education = job_requirements.get("required_education", "")
    
    prompt_system = f"""You are a senior recruitment scoring agent.
Your task is to score candidate profiles against the job requirements.
The job requirements are:
- Role: {role_name}
- Minimum Years of Experience: {min_exp}+ years
- Required Skills: {', '.join(skills)}
- Required Education: {education}

Evaluation criteria:
1. Experience: Must have at least {min_exp} years of relevant experience. Deduct points if experience is less.
2. Skills: Candidate must show experience with the required skills: {', '.join(skills)}.
3. Education: Compare candidate education against: {education}.
4. Red Flags: Consider the extraction red_flags. Gaps or date conflicts should lower the confidence.

You must output a valid json object with these fields:
- score: An integer score from 0 to 100 evaluating the candidate's fit.
- confidence: An integer evaluation confidence from 0 to 100. Reduce confidence if:
  - The years of experience or tech stack details are vague, ambiguous, or poorly specified in the resume.
  - The resume had extraction red flags (e.g. contradictory dates).
  - The candidate's fit is highly borderline.
- reasoning: A detailed explanation of your evaluation, addressing each criterion (Experience, Skills, Education, Red Flags).

Return the response as a json object in this format:
{{
  "score": 0-100,
  "confidence": 0-100,
  "reasoning": "Step-by-step evaluation..."
}}"""

    formatted_candidate = f"""Candidate Name: {extracted_data.get('name')}
Years of Experience: {extracted_data.get('years_experience')}
Skills: {', '.join(extracted_data.get('skills', [])) if extracted_data.get('skills') else 'None'}
Education: {extracted_data.get('education')}
Red Flags found during parsing: {', '.join(extracted_data.get('red_flags', [])) if extracted_data.get('red_flags') else 'None'}
Extractor Confidence: {extracted_data.get('parsing_confidence')}%"""

    prompt_user = f"Please score this candidate profile:\n\n{formatted_candidate}"
    
    return call_qwen_agent(prompt_system, prompt_user, ScorerOutput, candidate_id, "Scorer")

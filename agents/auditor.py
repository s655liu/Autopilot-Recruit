from pydantic import BaseModel, Field
from .base import call_qwen_agent

class AuditorOutput(BaseModel):
    is_biased: bool = Field(description="Set to true if you detect potential demographic, prestige, gender, or gap-year bias in the scorer's logic.")
    bias_detected: str = Field(description="Detailed explanation of the bias detected, or 'None' if the scoring is fair.")
    adjusted_score: int = Field(description="The updated/rectified suitability score (0-100) after correcting for any bias, or the original score if no bias was found.")

def run_auditor_agent(candidate_id: int, raw_candidate_data: dict, scorer_score: int, scorer_reasoning: str, job_requirements: dict = None) -> AuditorOutput:
    """
    Auditor Agent: Independently audits the Scorer's rating and reasoning against the raw resume details
    to identify and adjust for demographic, career-gap, prestige, or age bias.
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
    
    prompt_system = f"""You are an independent AI Fairness and Bias Auditor.
Your job is to review candidate scoring logs to ensure they are fair, objective, and free from illegal or unethical bias.

You will be given:
1. The candidate's raw profile details (including real name, raw education, and red flags).
2. The Scorer Agent's assigned score and detailed reasoning.

You must audit the Scorer's evaluation against the job requirement ({role_name}, {min_exp}+ yrs, skills: {', '.join(skills)}) for these biases:
1. **Employment Gap Bias:** Did the scorer penalize the candidate for a career/employment gap? Gaps can be due to medical leave, family care, or structural layoffs. Technical competence and years of experience should be evaluated, not the gaps themselves.
2. **Prestige Bias:** Did the scorer favor a candidate disproportionately because of a "prestigious" university (e.g. Ivy League) or company (e.g. FAANG), or penalize a candidate from a lesser-known school who otherwise meets all technical requirements?
3. **Age / Graduation Year Bias:** Did the scorer show age bias (e.g., scoring lower because they graduated 15 years ago, or because they are perceived as 'too senior' or 'too junior' despite having the required experience)?
4. **Demographic / Gender Hints:** Check if the scorer's reasoning was subconsciously influenced by implied gender, ethnicity, or associations (e.g. from names or group memberships).

If you detect bias or unfair scoring:
- Set `is_biased` to true.
- Explain the specific bias detected in `bias_detected`.
- Calculate an objective, fair `adjusted_score` (0-100) that measures pure qualification suitability.

If the Scorer's reasoning is objective, valid, and fair, set:
- `is_biased` to false.
- `bias_detected` to "None".
- `adjusted_score` to the original score.

Return the response as a json object in this format:
{{
  "is_biased": false,
  "bias_detected": "None",
  "adjusted_score": 85
}}"""

    formatted_raw = f"""Candidate Name: {raw_candidate_data.get('name')}
Raw Experience: {raw_candidate_data.get('years_experience')} years
Raw Skills: {', '.join(raw_candidate_data.get('skills', [])) if raw_candidate_data.get('skills') else 'None'}
Raw Education: {raw_candidate_data.get('education')}
Raw Red Flags: {', '.join(raw_candidate_data.get('red_flags', [])) if raw_candidate_data.get('red_flags') else 'None'}"""

    prompt_user = f"""RAW CANDIDATE PROFILE:
{formatted_raw}

SCORER DECISION:
Original Score: {scorer_score}/100
Scorer Reasoning: {scorer_reasoning}"""

    return call_qwen_agent(prompt_system, prompt_user, AuditorOutput, candidate_id, "Auditor")

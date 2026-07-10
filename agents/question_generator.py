from pydantic import BaseModel, Field
from .base import call_qwen_agent

class QuestionGeneratorOutput(BaseModel):
    warmup_question: str = Field(description="Tailored ice-breaker or warm-up question based on candidate background.")
    technical_questions: list[str] = Field(description="2-3 targeted technical questions assessing their specific backend or distributed systems skills.")
    red_flag_questions: list[str] = Field(description="1-2 professional, non-confrontational questions addressing any gaps or red flags in the profile.")

def run_question_generator_agent(candidate_id: int, candidate_name: str, skills: list, red_flags: list, job_requirements: dict = None) -> QuestionGeneratorOutput:
    """
    Question Generator Agent: Dynamically creates tailored technical and behavioral/red-flag questions
    based on candidate skills and identified red flags against dynamic job requirements.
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

    prompt_system = f"""You are an elite technical interviewer and technical recruitment specialist.
Your task is to generate custom interview questions for a candidate applying for the {role_name} role ({min_exp}+ yrs).
Analyze the candidate's skills and any red flags (like employment gaps or date inconsistencies) to generate:
1. One custom warm-up question tailored to their background.
2. Two to three specific, deep-dive technical questions targeting their listed skills in relation to the role.
3. One to two professional, polite, and non-confrontational behavioral questions probing the identified red flags/gaps to help them explain the situation. If no red flags are found, generate questions about handling ambiguous requirements or production issues.

You must output a JSON object matching this schema:
{{
  "warmup_question": "string",
  "technical_questions": ["string", "string"],
  "red_flag_questions": ["string"]
}}"""

    prompt_user = f"""Candidate Name: {candidate_name}
Extracted Skills: {', '.join(skills) if skills else 'None listed'}
Identified Red Flags: {', '.join(red_flags) if red_flags else 'None found'}"""

    return call_qwen_agent(prompt_system, prompt_user, QuestionGeneratorOutput, candidate_id, "QuestionGenerator")

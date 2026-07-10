from pydantic import BaseModel, Field
from .base import call_qwen_agent

class AnonymizerOutput(BaseModel):
    anonymized_text: str = Field(description="The fully anonymized and redacted version of the resume text.")

def run_anonymizer_agent(candidate_id: int, resume_text: str) -> AnonymizerOutput:
    """
    Anonymizer Agent: Redacts PII (names, contact details, company/school names, exact dates, gender indicators)
    to facilitate unbiased, merit-based screening.
    """
    prompt_system = """You are an AI compliance and data privacy specialist.
Your task is to review a candidate's resume text and redact all personally identifiable information (PII) to ensure completely unbiased first-round scoring.

You must replace the following details with standard bracketed placeholders:
1. Candidate's Name (e.g., replace with `[CANDIDATE_NAME]`)
2. Contact details: Email, phone, physical address, social media links/usernames, personal portfolios (e.g., replace with `[EMAIL]`, `[PHONE]`, `[ADDRESS]`, `[LINKEDIN]`, `[GITHUB]`)
3. Specific Institution names: Universities, colleges, high schools (e.g., replace with `[UNIVERSITY_A]`, `[COLLEGE_B]`)
4. Specific Company names: Past employers, clients (e.g., replace with `[COMPANY_A]`, `[COMPANY_B]`)
5. Dates: Graduation years, employment start/end months and years (e.g., replace with `[YEAR_1]`, `[START_DATE_2]`, `[END_DATE_2]`)
6. Gender indicators: Remove/replace gendered pronouns (he/him, she/her) and gendered organizations (e.g., change "Society of Women Engineers" to "Engineering Society").

CRITICAL: Do NOT alter or redact technical skills, programming languages, methodologies, projects, roles/titles, duties, or achievements. Keep these exactly intact, but make sure they are completely stripped of any vendor names or dates that identify specific brands or timeframes.

You must output a JSON object with:
- anonymized_text: The complete redacted text of the resume, preserving its original structure and layout as much as possible but replacing all PII.

Output format:
{
  "anonymized_text": "..."
}"""

    prompt_user = f"Please anonymize this candidate resume:\n\n{resume_text}"
    
    return call_qwen_agent(prompt_system, prompt_user, AnonymizerOutput, candidate_id, "Anonymizer")

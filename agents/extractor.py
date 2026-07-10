from pydantic import BaseModel, Field
from .base import call_qwen_agent

class ExtractorOutput(BaseModel):
    name: str = Field(description="Candidate's full name. If not clear, put 'Unknown'")
    years_experience: float = Field(description="Total years of work experience mentioned in the resume. Provide a decimal number.")
    skills: list[str] = Field(description="Key technical skills, programming languages, databases, or tools mentioned.")
    education: str = Field(description="Highest degree obtained and major/school.")
    red_flags: list[str] = Field(description="Red flags like contradictory dates, weird gaps, or missing crucial info.")
    parsing_confidence: int = Field(description="Confidence score between 0 and 100 for the extraction accuracy (lower if formatting is messy or dates are contradictory).")

def run_extractor_agent(candidate_id: int, resume_text: str) -> ExtractorOutput:
    """
    Extractor Agent: Extracts structured data from candidate's resume text.
    """
    prompt_system = """You are a precise data extraction agent. 
Your task is to parse candidate resumes and output a structured JSON object.
You must extract the candidate's name, total years of experience (as a decimal float), technical skills, education history, and any red flags (like contradictory dates or major gaps).
Also, assign a parsing_confidence score (0-100) indicating how clear, standard, and self-consistent the resume's text is. For example, if you find contradictory employment dates (e.g. starting a job after leaving it) or highly ambiguous terms, decrease parsing_confidence.

Output format must be valid JSON matching this schema:
{
  "name": "Full Name",
  "years_experience": 0.0,
  "skills": ["Skill1", "Skill2"],
  "education": "Degree, Institution",
  "red_flags": ["Flag1 (e.g. contradictory employment dates: 2024 to 2023)"],
  "parsing_confidence": 0-100
}"""

    prompt_user = f"Please extract candidate details from the following resume text:\n\n{resume_text}"
    
    return call_qwen_agent(prompt_system, prompt_user, ExtractorOutput, candidate_id, "Extractor")

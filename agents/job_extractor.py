from pydantic import BaseModel, Field
from .base import call_qwen_agent

class JobRequirements(BaseModel):
    role_name: str = Field(description="The primary job title/role name")
    min_years_experience: int = Field(description="Minimum years of experience required (extract as an integer, default to 0 if not specified)")
    required_skills: list[str] = Field(description="List of key technical skills, languages, frameworks, or tools required")
    required_education: str = Field(description="Minimum or preferred educational level")

def run_job_extractor_agent(raw_description: str) -> JobRequirements:
    """
    Job Extractor Agent: Parses a raw job description and extracts key qualifications.
    """
    prompt_system = """You are an expert technical recruiter.
Your task is to parse the raw job description provided by the user and extract key structured qualifications.

Return the response as a json object with the following fields:
- role_name: The primary title/role name.
- min_years_experience: Minimum years of experience required (extract as an integer, default to 0 if not specified).
- required_skills: A list of key technical skills, languages, or tools required.
- required_education: The minimum or preferred education level.
"""

    prompt_user = f"RAW JOB DESCRIPTION:\n{raw_description}"

    return call_qwen_agent(prompt_system, prompt_user, JobRequirements, None, "JobExtractor")

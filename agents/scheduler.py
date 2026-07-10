from pydantic import BaseModel, Field
from .base import call_qwen_agent

class SchedulerOutput(BaseModel):
    email_subject: str = Field(description="Subject line for the interview scheduling request email.")
    email_body: str = Field(description="The body of the email. Keep it professional, candidate-friendly, and propose the specific times.")
    proposed_slots: list[str] = Field(description="Subset of 2-3 specific times selected from the available slots that fit the email proposal.")

def run_scheduler_agent(candidate_id: int, candidate_name: str, candidate_summary: str, available_slots: list) -> SchedulerOutput:
    """
    Scheduler Agent: Proposes interview slots and drafts an email to the candidate.
    """
    slots_str = "\n".join([f"- {s['slot_time']}" for s in available_slots])
    
    prompt_system = """You are a friendly and professional recruitment coordinator.
Your task is to draft an interview scheduling email to the candidate.
You are given a list of available interview slots. You must pick exactly 2 or 3 distinct slots from the list that would make sense to propose in the email.
Draft a personalized, professional email inviting the candidate to a 30-minute technical screening. 
Include the proposed slots clearly in the email body.
Output a JSON object with the subject, the email body, and the list of proposed slots. The proposed slots MUST match the exact text of the slot options provided in the input.

Output format:
{
  "email_subject": "Technical Interview - [Company Name]",
  "email_body": "Hi [Name], ...",
  "proposed_slots": ["Monday, July 6th, 10:00 AM - 10:30 AM", "Tuesday, July 7th, 11:00 AM - 11:30 AM"]
}"""

    prompt_user = f"""Candidate Name: {candidate_name}
Candidate Fit Summary: {candidate_summary}
Available slots:
{slots_str}
"""
    
    return call_qwen_agent(prompt_system, prompt_user, SchedulerOutput, candidate_id, "Scheduler")

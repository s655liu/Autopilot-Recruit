import io
import json
from fastapi import FastAPI, UploadFile, File, HTTPException, Body, Form
from fastapi.middleware.cors import CORSMiddleware
import pypdf

import db
import agents
import router
import calendar_mock

app = FastAPI(
    title="Autopilot Recruit API",
    description="Backend API for Qwen-powered resume screening and interview scheduling",
    version="1.0.0"
)

# Enable CORS for frontend local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify frontend origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def execute_intake_pipeline(resume_text: str, job_id: int = 1):
    """
    Executes the complete multi-agent screening and routing pipeline.
    """
    # Load dynamic job requirements
    job = db.get_job(job_id)
    job_req = job["requirements"] if job else None

    # 1. Save candidate initial state
    candidate_id = db.add_candidate(resume_text, name=None, job_id=job_id)
    
    try:
        # 2. Raw Extraction (to get candidate name)
        raw_extracted = agents.run_extractor_agent(candidate_id, resume_text)
        db.update_candidate_extraction(
            candidate_id=candidate_id,
            name=raw_extracted.name,
            years_experience=raw_extracted.years_experience,
            skills=raw_extracted.skills,
            education=raw_extracted.education,
            red_flags=raw_extracted.red_flags,
            status="anonymizing"
        )
        
        # 3. Anonymization Step
        anonymized = agents.run_anonymizer_agent(candidate_id, resume_text)
        db.update_candidate_anonymized_resume(candidate_id, anonymized.anonymized_text)
        
        # 4. Qualifications Extraction on Anonymized Resume
        anon_extracted = agents.run_extractor_agent(candidate_id, anonymized.anonymized_text)
        db.update_candidate_extraction(
            candidate_id=candidate_id,
            name=raw_extracted.name,  # preserve candidate's real name for admin tracking
            years_experience=raw_extracted.years_experience, # use correct raw experience
            skills=raw_extracted.skills, # use correct raw skills
            education=anon_extracted.education, # use anonymized education
            red_flags=raw_extracted.red_flags, # use correct raw red flags
            status="anonymized"
        )
        
        # 5. Scoring Agent against dynamic job requirements
        candidate_data = db.get_candidate(candidate_id)
        scoring = agents.run_scorer_agent(candidate_id, candidate_data, job_requirements=job_req)
        
        # 6. Bias & Fairness Auditor Agent against dynamic job requirements
        audit = agents.run_auditor_agent(
            candidate_id=candidate_id,
            raw_candidate_data={
                "name": raw_extracted.name,
                "years_experience": raw_extracted.years_experience,
                "skills": raw_extracted.skills,
                "education": raw_extracted.education,
                "red_flags": raw_extracted.red_flags
            },
            scorer_score=scoring.score,
            scorer_reasoning=scoring.reasoning,
            job_requirements=job_req
        )
        db.update_candidate_audit(
            candidate_id=candidate_id,
            is_biased=audit.is_biased,
            bias_detected=audit.bias_detected,
            adjusted_score=audit.adjusted_score
        )
        
        # 7. Router Decision based on Audited/Adjusted Score
        status, routing_reason = router.route_candidate(
            score=audit.adjusted_score,
            scorer_confidence=scoring.confidence,
            extractor_confidence=raw_extracted.parsing_confidence
        )
        
        # Save Scoring & Routing status
        db.update_candidate_scoring(
            candidate_id=candidate_id,
            score=audit.adjusted_score,
            confidence=scoring.confidence,
            reasoning=scoring.reasoning,
            status=status
        )
        
        # 8. Generate tailored interview questions if candidate is not auto-rejected
        if status in ("auto_advanced", "needs_review"):
            try:
                q_output = agents.run_question_generator_agent(
                    candidate_id=candidate_id,
                    candidate_name=raw_extracted.name,
                    skills=raw_extracted.skills,
                    red_flags=raw_extracted.red_flags,
                    job_requirements=job_req
                )
                questions_dict = {
                    "warmup_question": q_output.warmup_question,
                    "technical_questions": q_output.technical_questions,
                    "red_flag_questions": q_output.red_flag_questions
                }
                db.update_candidate_questions(candidate_id, questions_dict)
            except Exception as ex:
                print(f"Could not generate custom interview questions: {ex}")
        
        # 9. If auto-advanced, draft interview scheduling email immediately
        if status == "auto_advanced":
            try:
                available_slots = calendar_mock.get_slots()
                candidate_summary = f"{anon_extracted.years_experience} yrs exp, skills: {', '.join(anon_extracted.skills[:5])}"
                schedule_draft = agents.run_scheduler_agent(
                    candidate_id=candidate_id,
                    candidate_name=raw_extracted.name,
                    candidate_summary=candidate_summary,
                    available_slots=available_slots
                )
                
                email_json = json.dumps({
                    "subject": schedule_draft.email_subject,
                    "body": schedule_draft.email_body,
                    "proposed_slots": schedule_draft.proposed_slots
                })
                db.update_candidate_email_draft(candidate_id, email_json)
            except Exception as ex:
                print(f"Could not draft scheduler email: {ex}")
                
        return db.get_candidate(candidate_id)
        
    except Exception as e:
        db.update_candidate_status(candidate_id, "failed")
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")

def trigger_scheduler_for_approved_candidate(candidate_id):
    """
    Generates scheduling email draft for a candidate approved by a human.
    """
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        return None
        
    available_slots = calendar_mock.get_slots()
    candidate_summary = f"{candidate['years_experience']} yrs exp, skills: {', '.join(candidate['skills'][:5])}"
    
    # Load dynamic job requirements
    job = db.get_job(candidate["job_id"])
    job_req = job["requirements"] if job else None

    # Generate questions if missing (edge case)
    if not candidate.get('interview_questions'):
        try:
            q_output = agents.run_question_generator_agent(
                candidate_id=candidate_id,
                candidate_name=candidate['name'],
                skills=candidate['skills'],
                red_flags=candidate['red_flags'],
                job_requirements=job_req
            )
            questions_dict = {
                "warmup_question": q_output.warmup_question,
                "technical_questions": q_output.technical_questions,
                "red_flag_questions": q_output.red_flag_questions
            }
            db.update_candidate_questions(candidate_id, questions_dict)
            candidate = db.get_candidate(candidate_id) # Reload candidate
        except Exception:
            pass
            
    schedule_draft = agents.run_scheduler_agent(
        candidate_id=candidate_id,
        candidate_name=candidate['name'],
        candidate_summary=candidate_summary,
        available_slots=available_slots
    )
    
    email_json = json.dumps({
        "subject": schedule_draft.email_subject,
        "body": schedule_draft.email_body,
        "proposed_slots": schedule_draft.proposed_slots
    })
    db.update_candidate_email_draft(candidate_id, email_json)
    db.update_candidate_status(candidate_id, "approved")
    return db.get_candidate(candidate_id)


# API Endpoints
@app.get("/api/candidates")
def get_candidates():
    return db.get_all_candidates()

@app.post("/api/intake")
async def process_pdf_intake(file: UploadFile = File(...), job_id: int = Form(1)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    file_bytes = await file.read()
    try:
        pdf_reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        resume_text = ""
        for page in pdf_reader.pages:
            page_text = page.extract_text()
            if page_text:
                resume_text += page_text + "\n"
        
        if not resume_text.strip():
            raise HTTPException(status_code=400, detail="Could not extract any text from the PDF.")
            
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse PDF: {str(e)}")
        
    candidate = execute_intake_pipeline(resume_text, job_id=job_id)
    return candidate

@app.post("/api/candidates/{candidate_id}/approve")
def approve_candidate(candidate_id: int):
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    updated = trigger_scheduler_for_approved_candidate(candidate_id)
    return updated

@app.post("/api/candidates/{candidate_id}/reject")
def reject_candidate(candidate_id: int):
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    db.update_candidate_status(candidate_id, "rejected")
    return {"status": "rejected"}

@app.get("/api/candidates/{candidate_id}/inquiries")
def get_inquiries(candidate_id: int):
    return db.get_candidate_inquiries(candidate_id)

@app.post("/api/candidates/{candidate_id}/inquiries")
def ask_question(candidate_id: int, payload: dict = Body(...)):
    question = payload.get("question")
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty")
        
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
        
    # Get dynamic job requirements for this candidate
    job = db.get_job(candidate["job_id"])
    job_req = job["requirements"] if job else None

    try:
        qa_response = agents.run_qa_agent(candidate_id, candidate["name"], question, job_requirements=job_req)
        db.add_candidate_inquiry(candidate_id, question, qa_response.answer)
        return {
            "candidate_id": candidate_id,
            "question": question,
            "answer": qa_response.answer
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Q&A agent error: {str(e)}")

@app.get("/api/slots")
def get_slots():
    return calendar_mock.get_slots()

@app.post("/api/candidates/{candidate_id}/schedule")
def book_interview(candidate_id: int, payload: dict = Body(...)):
    slot_time = payload.get("slot_time")
    email_subject = payload.get("email_subject")
    email_body = payload.get("email_body")
    proposed_slots = payload.get("proposed_slots", [])
    
    if not slot_time:
        raise HTTPException(status_code=400, detail="slot_time is required")
        
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
        
    # Save the updated email draft
    updated_email_json = json.dumps({
        "subject": email_subject or "",
        "body": email_body or "",
        "proposed_slots": proposed_slots
    })
    db.update_candidate_email_draft(candidate_id, updated_email_json)
    
    # Book the slot
    success = calendar_mock.book_slot(candidate_id, slot_time)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to book slot. It might be unavailable.")
        
    return {"status": "scheduled", "booked_slot": slot_time}

@app.get("/api/jobs")
def get_jobs():
    return db.get_all_jobs()

@app.post("/api/jobs")
def create_job(payload: dict = Body(...)):
    title = payload.get("title")
    description = payload.get("description")
    if not title or not description:
        raise HTTPException(status_code=400, detail="Title and description are required")
        
    try:
        req = agents.run_job_extractor_agent(description)
        requirements_dict = {
            "role_name": req.role_name,
            "min_years_experience": req.min_years_experience,
            "required_skills": req.required_skills,
            "required_education": req.required_education
        }
        job_id = db.add_job(title, description, json.dumps(requirements_dict))
        return db.get_job(job_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Job Extractor Agent error: {str(e)}")

@app.post("/api/reset")
def reset_system():
    db.reset_database()
    calendar_mock.reset_calendar()
    return {"status": "success", "message": "Database and calendar re-seeded successfully"}

@app.get("/api/logs")
def get_logs():
    return db.get_decision_logs()

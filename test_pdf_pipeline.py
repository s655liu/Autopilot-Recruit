import os
import io
import pypdf
import db
import agents
import router

def run_pdf_candidate_pipeline(pdf_path):
    print("=" * 60)
    print(f"Processing PDF candidate: {os.path.basename(pdf_path)}")
    print("=" * 60)
    
    # 1. Read PDF file bytes
    with open(pdf_path, "rb") as f:
        file_bytes = f.read()
        
    # 2. Extract text using pypdf
    try:
        pdf_reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        resume_text = ""
        for page in pdf_reader.pages:
            page_text = page.extract_text()
            if page_text:
                resume_text += page_text + "\n"
        
        print("Successfully extracted PDF text!")
        print(f"Extracted Character Count: {len(resume_text)}")
        print("Sample Text preview (First 150 chars):")
        print("-" * 30)
        print(resume_text[:150].strip())
        print("-" * 30)
        
    except Exception as e:
        print(f"Failed to parse PDF file: {e}")
        return
        
    # 3. Add to database
    candidate_id = db.add_candidate(resume_text)
    print(f"Added candidate to DB, assigned ID: {candidate_id}")
    
    try:
        # 4. Raw Extraction (to get candidate name)
        raw_extracted = agents.run_extractor_agent(candidate_id, resume_text)
        print(f"Raw Extractor Agent completed successfully:")
        print(f"  - Extracted Name: {raw_extracted.name}")
        db.update_candidate_extraction(
            candidate_id=candidate_id,
            name=raw_extracted.name,
            years_experience=raw_extracted.years_experience,
            skills=raw_extracted.skills,
            education=raw_extracted.education,
            red_flags=raw_extracted.red_flags,
            status="anonymizing"
        )
        
        # 5. Anonymization Step
        anonymized = agents.run_anonymizer_agent(candidate_id, resume_text)
        print(f"Anonymizer Agent completed successfully:")
        print(f"  - Anonymized Resume length: {len(anonymized.anonymized_text)} characters")
        db.update_candidate_anonymized_resume(candidate_id, anonymized.anonymized_text)
        
        # 6. Extraction on Anonymized Resume
        anon_extracted = agents.run_extractor_agent(candidate_id, anonymized.anonymized_text)
        print(f"Anonymized Extractor Agent completed successfully:")
        print(f"  - Anonymized Education: {anon_extracted.education}")
        print(f"  - Extractor Confidence: {anon_extracted.parsing_confidence}%")
        db.update_candidate_extraction(
            candidate_id=candidate_id,
            name=raw_extracted.name,
            years_experience=raw_extracted.years_experience, # use correct raw experience
            skills=raw_extracted.skills, # use correct raw skills
            education=anon_extracted.education, # use anonymized education
            red_flags=raw_extracted.red_flags, # use correct raw red flags
            status="anonymized"
        )
        
        # Get candidate dictionary for Scorer
        candidate_data = db.get_candidate(candidate_id)
        
        # 7. Scorer Agent (on anonymized data)
        scoring = agents.run_scorer_agent(candidate_id, candidate_data)
        print(f"Scorer Agent completed successfully:")
        print(f"  - Score: {scoring.score}/100")
        print(f"  - Confidence: {scoring.confidence}%")
        print(f"  - Reasoning: {scoring.reasoning[:150]}...")
        
        # 8. Bias & Fairness Auditor Agent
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
            scorer_reasoning=scoring.reasoning
        )
        print(f"Fairness Auditor Agent completed successfully:")
        print(f"  - Is Biased: {audit.is_biased}")
        print(f"  - Bias Detected: {audit.bias_detected}")
        print(f"  - Adjusted Score: {audit.adjusted_score}/100")
        db.update_candidate_audit(
            candidate_id=candidate_id,
            is_biased=audit.is_biased,
            bias_detected=audit.bias_detected,
            adjusted_score=audit.adjusted_score
        )
        
        # 9. Router based on Audited Score
        status, routing_reason = router.route_candidate(
            score=audit.adjusted_score,
            scorer_confidence=scoring.confidence,
            extractor_confidence=raw_extracted.parsing_confidence
        )
        print(f"Router Decision: {status}")
        print(f"  - Routing Reason: {routing_reason}")
        
        # Update DB with audited score and status
        db.update_candidate_scoring(
            candidate_id=candidate_id,
            score=audit.adjusted_score,
            confidence=scoring.confidence,
            reasoning=scoring.reasoning,
            status=status
        )
        
        # 10. Question Generator Agent (on raw name + anonymized qualifications)
        if status in ("auto_advanced", "needs_review"):
            q_output = agents.run_question_generator_agent(
                candidate_id=candidate_id,
                candidate_name=raw_extracted.name,
                skills=raw_extracted.skills,
                red_flags=raw_extracted.red_flags
            )
            print("Question Generator Agent completed successfully:")
            print(f"  - Warm-up Question: {q_output.warmup_question}")
            print(f"  - Technical Questions: {q_output.technical_questions}")
            print(f"  - Red Flag Questions: {q_output.red_flag_questions}")
            
            # Save in database
            questions_dict = {
                "warmup_question": q_output.warmup_question,
                "technical_questions": q_output.technical_questions,
                "red_flag_questions": q_output.red_flag_questions
            }
            db.update_candidate_questions(candidate_id, questions_dict)
            
    except Exception as e:
        print(f"Error processing candidate: {e}")
        db.update_candidate_status(candidate_id, "failed")
        
    print("\n")

def main():
    print("Resetting database for clean run...")
    db.reset_database()
    
    sample_dir = r"c:\Users\s314l\OneDrive\Desktop\Projects\Qwen Hackathon\sample_files\resumes"
    pdf_resumes = [
        os.path.join(sample_dir, "backend_obvious_accept.pdf"),
        os.path.join(sample_dir, "backend_obvious_reject.pdf"),
        os.path.join(sample_dir, "backend_ambiguous.pdf"),
        os.path.join(sample_dir, "Shawn_Liu_Resume.pdf")
    ]
    
    for pdf in pdf_resumes:
        if os.path.exists(pdf):
            run_pdf_candidate_pipeline(pdf)
        else:
            print(f"PDF file not found: {pdf}")

if __name__ == "__main__":
    main()

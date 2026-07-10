const API_BASE = "http://localhost:8000/api";

export interface Candidate {
  id: number;
  name: string | null;
  resume_text: string;
  status: string;
  years_experience: number | null;
  skills: string[];
  education: string | null;
  red_flags: string[];
  score: number | null;
  confidence: number | null;
  reasoning: string | null;
  email_draft: string | null; // JSON string
  scheduled_slot: string | null;
  interview_questions: any; // dict or null
  anonymized_resume: string | null;
  audit_is_biased: number;
  audit_bias_detected: string | null;
  audit_adjusted_score: number | null;
  job_id: number;
  job_title: string | null;
  created_at: string;
  updated_at: string;
}

export interface Job {
  id: number;
  title: string;
  raw_description: string;
  requirements: {
    role_name?: string;
    min_years_experience?: number;
    required_skills?: string[];
    required_education?: string;
  };
  created_at: string;
}

export interface Inquiry {
  id: number;
  candidate_id: number;
  question: string;
  answer: string;
  created_at: string;
}

export interface CalendarSlot {
  id: number;
  slot_time: string;
  is_available: number;
  candidate_id: number | null;
  candidate_name: string | null;
}

export interface DecisionLog {
  id: number;
  candidate_id: number | null;
  agent_name: string;
  prompt: string;
  response: string | null;
  error: string | null;
  created_at: string;
}

export async function fetchCandidates(): Promise<Candidate[]> {
  const res = await fetch(`${API_BASE}/candidates`);
  if (!res.ok) throw new Error("Failed to fetch candidates");
  return res.json();
}

export async function uploadCandidateResume(file: File, jobId: number): Promise<Candidate> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("job_id", jobId.toString());
  
  const res = await fetch(`${API_BASE}/intake`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const errData = await res.json();
    throw new Error(errData.detail || "Failed to process resume");
  }
  return res.json();
}

export async function approveCandidate(id: number): Promise<Candidate> {
  const res = await fetch(`${API_BASE}/candidates/${id}/approve`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Failed to approve candidate");
  return res.json();
}

export async function rejectCandidate(id: number): Promise<{ status: string }> {
  const res = await fetch(`${API_BASE}/candidates/${id}/reject`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Failed to reject candidate");
  return res.json();
}

export async function fetchInquiries(candidateId: number): Promise<Inquiry[]> {
  const res = await fetch(`${API_BASE}/candidates/${candidateId}/inquiries`);
  if (!res.ok) throw new Error("Failed to fetch inquiries");
  return res.json();
}

export async function askAgentQuestion(candidateId: number, question: string): Promise<Inquiry> {
  const res = await fetch(`${API_BASE}/candidates/${candidateId}/inquiries`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  if (!res.ok) throw new Error("Failed to submit question");
  return res.json();
}

export async function fetchSlots(): Promise<CalendarSlot[]> {
  const res = await fetch(`${API_BASE}/slots`);
  if (!res.ok) throw new Error("Failed to fetch slots");
  return res.json();
}

export async function bookSlot(
  candidateId: number,
  slotTime: string,
  emailSubject: string,
  emailBody: string,
  proposedSlots: string[]
): Promise<{ status: string; booked_slot: string }> {
  const res = await fetch(`${API_BASE}/candidates/${candidateId}/schedule`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      slot_time: slotTime,
      email_subject: emailSubject,
      email_body: emailBody,
      proposed_slots: proposedSlots,
    }),
  });
  if (!res.ok) {
    const errData = await res.json();
    throw new Error(errData.detail || "Failed to schedule slot");
  }
  return res.json();
}

export async function resetSystem(): Promise<{ status: string; message: string }> {
  const res = await fetch(`${API_BASE}/reset`, {
    method: "POST",
  });
  if (!res.ok) throw new Error("Failed to reset system");
  return res.json();
}

export async function fetchLogs(): Promise<DecisionLog[]> {
  const res = await fetch(`${API_BASE}/logs`);
  if (!res.ok) throw new Error("Failed to fetch decision logs");
  return res.json();
}

export async function fetchJobs(): Promise<Job[]> {
  const res = await fetch(`${API_BASE}/jobs`);
  if (!res.ok) throw new Error("Failed to fetch jobs");
  return res.json();
}

export async function createJob(title: string, description: string): Promise<Job> {
  const res = await fetch(`${API_BASE}/jobs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, description }),
  });
  if (!res.ok) {
    const errData = await res.json();
    throw new Error(errData.detail || "Failed to create job opening");
  }
  return res.json();
}

import React, { useState, useEffect } from 'react';
import type { Candidate, CalendarSlot } from '../services/api';
import { fetchSlots } from '../services/api';

interface SchedulerProps {
  candidates: Candidate[];
  onBook: (
    candidateId: number,
    slotTime: string,
    emailSubject: string,
    emailBody: string,
    proposedSlots: string[]
  ) => void;
}

interface DraftState {
  subject: string;
  body: string;
  selectedSlot: string;
  expandedQuestions: boolean;
}

export const Scheduler: React.FC<SchedulerProps> = ({ candidates, onBook }) => {
  const [availableSlots, setAvailableSlots] = useState<CalendarSlot[]>([]);
  const [drafts, setDrafts] = useState<{ [key: number]: DraftState }>({});

  const scheduleQueue = candidates.filter(c => c.status === 'auto_advanced' || c.status === 'approved');

  useEffect(() => {
    fetchSlots()
      .then(slots => setAvailableSlots(slots.filter(s => s.is_available === 1)))
      .catch(err => console.error("Error fetching slots:", err));
  }, [candidates]);

  // Initialize draft states for each candidate if not already present
  useEffect(() => {
    scheduleQueue.forEach(cand => {
      if (!drafts[cand.id] && cand.email_draft) {
        try {
          const emailData = JSON.parse(cand.email_draft);
          const proposed = emailData.proposed_slots || [];
          
          // Get first slot option that is actually available
          const availableTimes = availableSlots.map(s => s.slot_time);
          const defaultSlot = proposed.find((s: string) => availableTimes.includes(s)) || availableTimes[0] || '';
          
          setDrafts(prev => ({
            ...prev,
            [cand.id]: {
              subject: emailData.subject || '',
              body: emailData.body || '',
              selectedSlot: defaultSlot,
              expandedQuestions: false
            }
          }));
        } catch (e) {
          console.error("Error parsing email draft:", e);
        }
      }
    });
  }, [scheduleQueue, availableSlots]);

  const handleFieldChange = (candId: number, field: keyof DraftState, value: any) => {
    setDrafts(prev => ({
      ...prev,
      [candId]: {
        ...prev[candId],
        [field]: value
      }
    }));
  };

  const toggleQuestions = (candId: number) => {
    handleFieldChange(candId, 'expandedQuestions', !drafts[candId]?.expandedQuestions);
  };

  if (scheduleQueue.length === 0) {
    return (
      <div className="card">
        <p style={{ color: 'var(--text-secondary)' }}>
          No candidates in the scheduler queue. Complete reviews or upload strong candidates to trigger scheduling.
        </p>
      </div>
    );
  }

  const availableSlotTimes = availableSlots.map(s => s.slot_time);

  return (
    <div>
      <p style={{ color: 'var(--text-secondary)', marginBottom: '20px' }}>
        Showing <strong>{scheduleQueue.length}</strong> candidate invitations ready to review and book.
      </p>

      {scheduleQueue.map(cand => {
        const draft = drafts[cand.id];
        if (!draft) return <div key={cand.id}>Loading invite draft...</div>;

        const emailData = JSON.parse(cand.email_draft || '{}');
        const proposedSlots = emailData.proposed_slots || [];

        // Put recommended slots at the top
        const selectableSlots = [...proposedSlots.filter((s: string) => availableSlotTimes.includes(s))];
        availableSlotTimes.forEach(s => {
          if (!selectableSlots.includes(s)) {
            selectableSlots.push(s);
          }
        });

        const questions = cand.interview_questions;

        return (
          <div key={cand.id} className="card" style={{ borderColor: 'var(--color-purple)', marginBottom: '30px' }}>
            <div className="card-title-row">
              <h3>📅 Schedule Interview: {cand.name}</h3>
              <span className="badge badge-scheduled">{cand.status.replace('_', ' ')}</span>
            </div>
            <p style={{ fontSize: '0.88rem', color: 'var(--text-secondary)', marginBottom: '15px' }}>
              Score: {cand.score}/100 | Experience: {cand.years_experience} years
            </p>

            {/* Questions Expander */}
            {questions && (questions.warmup_question || (questions.technical_questions && questions.technical_questions.length > 0)) && (
              <div className="expander" style={{ marginBottom: '20px' }}>
                <div className="expander-header" onClick={() => toggleQuestions(cand.id)}>
                  <span>💡 Qwen-Generated Tailored Interview Questions (For Interviewer Reference)</span>
                  <span>{draft.expandedQuestions ? '▲' : '▼'}</span>
                </div>
                {draft.expandedQuestions && (
                  <div className="expander-content">
                    {questions.warmup_question && (
                      <div>
                        <strong>Warm-up / Ice-breaker:</strong>
                        <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>{questions.warmup_question}</p>
                      </div>
                    )}
                    {questions.technical_questions && questions.technical_questions.length > 0 && (
                      <div>
                        <strong>Tailored Technical Questions:</strong>
                        <ul style={{ paddingLeft: '20px', marginTop: '4px', color: 'var(--text-secondary)' }}>
                          {questions.technical_questions.map((q: string, idx: number) => <li key={idx}>{q}</li>)}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}

            <div className="form-group">
              <label className="form-label">Subject Line</label>
              <input
                type="text"
                value={draft.subject}
                onChange={e => handleFieldChange(cand.id, 'subject', e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Email Invitation Body</label>
              <textarea
                rows={8}
                value={draft.body}
                onChange={e => handleFieldChange(cand.id, 'body', e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Confirm Interview Slot (Agent recommended slots are listed first):</label>
              {selectableSlots.length === 0 ? (
                <p style={{ color: 'var(--color-danger)', fontSize: '0.9rem' }}>
                  No slots are available in the mock calendar! Please click "Reset Database & Reseed Slots" in the sidebar.
                </p>
              ) : (
                <select
                  value={draft.selectedSlot}
                  onChange={e => handleFieldChange(cand.id, 'selectedSlot', e.target.value)}
                >
                  {selectableSlots.map((s, idx) => (
                    <option key={idx} value={s}>
                      {proposedSlots.includes(s) ? `⭐ [RECOMMENDED] ${s}` : s}
                    </option>
                  ))}
                </select>
              )}
            </div>

            <button
              className="btn btn-primary"
              style={{ marginTop: '10px' }}
              disabled={selectableSlots.length === 0}
              onClick={() => onBook(cand.id, draft.selectedSlot, draft.subject, draft.body, proposedSlots)}
            >
              Confirm Schedule & Book Event
            </button>
          </div>
        );
      })}
    </div>
  );
};

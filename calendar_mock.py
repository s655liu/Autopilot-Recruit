import db

def get_slots():
    """
    Returns a list of all currently available mock interview slots.
    """
    return db.get_available_slots()

def book_slot(candidate_id: int, slot_time: str) -> bool:
    """
    Books a slot for a specific candidate.
    Returns True if booking was successful, False otherwise.
    """
    available_slots = db.get_available_slots()
    available_times = [s['slot_time'] for s in available_slots]
    
    if slot_time not in available_times:
        return False
        
    db.book_interview_slot(candidate_id, slot_time)
    return True

def reset_calendar():
    """
    Resets the mock calendar slots to default availability.
    """
    conn = db.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM calendar_slots")
    conn.commit()
    conn.close()
    db.seed_calendar_slots()

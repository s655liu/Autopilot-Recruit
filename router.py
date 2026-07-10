# Routing Threshold Constants
AUTO_REJECT_THRESHOLD = 40
AUTO_ADVANCE_THRESHOLD = 80
CONFIDENCE_THRESHOLD = 60

def route_candidate(score: int, scorer_confidence: int, extractor_confidence: int) -> tuple[str, str]:
    """
    Determines the candidate pipeline status based on scoring and confidence metrics.
    
    Returns a tuple of (status, reasoning_summary).
    Possible status values: 'auto_advanced', 'auto_rejected', 'needs_review'.
    """
    
    # Check for low confidence from Extractor
    if extractor_confidence < CONFIDENCE_THRESHOLD:
        return (
            "needs_review", 
            f"Extractor confidence is low ({extractor_confidence}% < {CONFIDENCE_THRESHOLD}%). Candidate details may be ambiguous or malformed."
        )
        
    # Check for low confidence from Scorer
    if scorer_confidence < CONFIDENCE_THRESHOLD:
        return (
            "needs_review",
            f"Scorer confidence is low ({scorer_confidence}% < {CONFIDENCE_THRESHOLD}%). Suitability assessment is uncertain."
        )
        
    # Standard threshold logic
    if score >= AUTO_ADVANCE_THRESHOLD:
        return (
            "auto_advanced",
            f"Candidate score ({score}) meets the auto-advance threshold ({AUTO_ADVANCE_THRESHOLD}) with high confidence."
        )
    elif score < AUTO_REJECT_THRESHOLD:
        return (
            "auto_rejected",
            f"Candidate score ({score}) falls below the auto-reject threshold ({AUTO_REJECT_THRESHOLD}) with high confidence."
        )
    else:
        return (
            "needs_review",
            f"Candidate score ({score}) falls in the human review range ({AUTO_REJECT_THRESHOLD} - {AUTO_ADVANCE_THRESHOLD-1})."
        )

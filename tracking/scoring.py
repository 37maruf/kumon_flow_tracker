"""Fair scoring. Completed = 1, Missed = 0, N/A ignored (not earned, not possible)."""

COMPLETED = "completed"
MISSED = "missed"
NOT_APPLICABLE = "not_applicable"


def build_score(completed, missed, na):
    applicable = completed + missed
    pct = round(completed / applicable * 100, 1) if applicable else None
    pct_text = f"{pct:.1f}%" if pct is not None else "–"
    return {
        "completed": completed,
        "missed": missed,
        "na": na,
        "applicable": applicable,
        "pct": pct,
        "label": f"{completed} / {applicable} activities · {pct_text}",
        "na_label": f"{na} N/A",
    }


def score_statuses(statuses):
    statuses = list(statuses)
    return build_score(
        statuses.count(COMPLETED),
        statuses.count(MISSED),
        statuses.count(NOT_APPLICABLE),
    )


def score_session(session):
    return score_statuses(a.status for a in session.activities.all())


def combine_scores(scores):
    """Weekly/monthly %: add all counts together. Never average session percentages."""
    scores = list(scores)
    return build_score(
        sum(s["completed"] for s in scores),
        sum(s["missed"] for s in scores),
        sum(s["na"] for s in scores),
    )

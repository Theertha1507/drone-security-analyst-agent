def summarize(index, ctx) -> str:
    kinds = index.kind_summary()
    alerts = index.alerts()
    seen = ", ".join(f"{k['kind']} (in {k['frames']} frames)" for k in kinds) or "nothing"
    order = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    top = next((s for s in order if any(a["severity"] == s for a in alerts)), None)
    atxt = f"{len(alerts)} alert{'s' if len(alerts) != 1 else ''} (highest: {top})" if alerts else "no alerts"
    return f"Over {index.count_frames()} frames the drone saw {seen}, raising {atxt}."
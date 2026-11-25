def summarize(index, ctx) -> str:
    objs = index.distinct_objects()
    alerts = index.alerts()
    vehicles = [o for o in objs if o["kind"] != "person"]
    people = sum(o["n"] for o in objs if o["kind"] == "person")
    vtxt = ", ".join(f"{o['label']} (x{ctx.entities[o['label']]['entries'] or o['n']})" for o in vehicles) or "no vehicles"
    order = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    top = next((s for s in order if any(a["severity"] == s for a in alerts)), None)
    atxt = f"{len(alerts)} alerts (highest: {top})" if alerts else "no alerts"
    return (f"Over {index.count_frames()} frames the drone saw {vtxt} and {people} person sightings, "
            f"raising {atxt}.")

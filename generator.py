"""Turns an analysis result into a brief, a checklist and client questions."""

TBC = "To Be Confirmed"
SECTIONS = [
    ("overview", "Project Overview"),
    ("objectives", "Project Objectives"),
    ("requirements", "Confirmed Requirements"),
    ("features", "Required Features"),
    ("deliverables", "Deliverables"),
    ("timeline", "Timeline and Deadline"),
    ("responsibilities", "Responsibilities"),
    ("clarifications", "Pending Clarifications"),
]
PLATFORMS = {"E-commerce website", "Website", "Mobile app", "Web application"}


def _bullets(items, empty=TBC):
    return "\n".join(f"• {i}" for i in items) if items else empty


def questions(a):
    out, seen = [], set()
    rank = {"High": 0, "Medium": 1, "Low": 2}
    items = [(m["priority"], m["question"]) for m in a["missing"]]
    items += [("High" if i == 0 else "Medium", u["question"]) for i, u in enumerate(a["unclear"])]
    if not a["confirmed"]:
        items.insert(0, ("High", "Can you describe what you need built or delivered, item by item?"))
    for priority, q in sorted(items, key=lambda x: rank[x[0]]):
        if q == "What exact date do you need this by?" and any("project deadline" in s.lower() for s in seen):
            continue
        if q not in seen:
            seen.add(q)
            out.append({"priority": priority, "question": q})
    return out


def checklist(a):
    tasks = [c["task"] for c in a["confirmed"]]
    tasks += [f"Confirm: {m['label'].lower()}" for m in a["missing"] if m["priority"] != "Low"]
    tasks += [f"Clarify what \"{u['phrase']}\" means" for u in a["unclear"]]
    return [{"task": t, "status": "To do"} for t in dict.fromkeys(tasks)]


def brief(a):
    labels = [c["label"] for c in a["confirmed"]]
    features = [l for l in labels if l not in PLATFORMS]
    missing = {m["label"] for m in a["missing"]}
    facts = a["facts"]

    overview = [f"Project type: {a['project_type'] if a['confirmed'] else TBC}"]
    if labels:
        overview.append("The client has asked for: " + ", ".join(labels) + ".")
    overview.append(f"Target audience (client's words): {facts['audience']}" if facts["audience"] else f"Target audience: {TBC}")

    timeline = [f"Deadline (client's words): {facts['deadline']}" if facts["deadline"] else f"Deadline: {TBC}"]
    if a["urgency"]:
        timeline.append(f"The client wrote \"{a['urgency']}\". This is not a fixed date.")
    timeline += [f"Milestones: {TBC}", f"Budget (client's words): {facts['budget']}" if facts["budget"] else f"Budget: {TBC}"]

    content = f"Content and images: {TBC}" if "Content and images" in missing else "Content and images: mentioned in the request; check the original wording and confirm."
    text = {
        "overview": "\n".join(overview),
        "objectives": _bullets([f"Deliver: {l}" for l in labels]) + f"\nBusiness goal: {TBC}",
        "requirements": _bullets([f"{c['label']} (from: \"{c['evidence']}\")" for c in a["confirmed"]]),
        "features": _bullets(features),
        "deliverables": _bullets(labels) + f"\nHandover format: {TBC}",
        "timeline": "\n".join(timeline),
        "responsibilities": f"{content}\nApprovals and feedback: {TBC}\nDesign, development and testing: {TBC}\nHosting and maintenance: {TBC}",
        "clarifications": _bullets([q["question"] for q in questions(a)], "No open questions detected. Please review with the client."),
    }
    if a["excluded"]:
        text["requirements"] += "\n\nStated as NOT required:\n" + _bullets([e["label"] for e in a["excluded"]])
    return [{"key": k, "title": t, "content": text[k]} for k, t in SECTIONS]

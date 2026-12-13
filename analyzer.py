"""Rule-based requirement analyser.

The rest of the app only calls analyze(text). To use an AI model later, replace
that function with one that returns the same dictionary.

Principle: a requirement is "confirmed" only if its words appear in the client's text.
"""
import re

MIN_CHARS, MIN_WORDS, MAX_CHARS = 15, 4, 10000


class InputError(ValueError):
    pass


# (label, pattern, checklist task)
FEATURES = [
    ("E-commerce website", r"e[- ]?commerce(?: (?:website|site|store|app|platform))?|online (?:store|shop)(?:ping (?:website|site|app))?", "Set up the e-commerce structure"),
    ("Website", r"web ?site|web ?page", "Set up the website structure"),
    ("Mobile app", r"(?:mobile|android|ios|iphone) app(?:lication)?", "Set up the mobile app project"),
    ("Web application", r"web[- ]?app(?:lication)?", "Set up the web application"),
    ("Landing page", r"landing page", "Create the landing page"),
    ("Homepage", r"home[- ]?page|home screen", "Create the homepage"),
    ("About page", r"about(?: us)? (?:page|section)", "Create the About page"),
    ("Contact page", r"contact(?: us)? (?:page|section|form)", "Build the contact page/form"),
    ("Services page", r"services? (?:page|section)", "Create the services page"),
    ("Product pages", r"product (?:pages?|listings?|catalogu?e|detail pages?)", "Develop product pages"),
    ("Shopping cart", r"(?:shopping )?cart|basket", "Build the shopping cart"),
    ("Checkout", r"check[- ]?out(?: page| process| flow)?", "Build the checkout flow"),
    ("Payment options", r"payments?(?: (?:options?|gateway|methods?|integration|system))?|online payments?", "Add payment functionality"),
    ("User accounts and login", r"(?:user )?(?:log[- ]?in|sign[- ]?up|sign[- ]?in|registration|authentication)|user accounts?", "Add user registration and login"),
    ("Admin panel", r"admin (?:panel|dashboard|area|page)", "Build the admin panel"),
    ("Dashboard", r"(?<!admin )dashboard", "Build the dashboard"),
    ("Search", r"search(?: (?:bar|function(?:ality)?|option|feature))?|filters?", "Add search and filtering"),
    ("Blog", r"blog(?: (?:page|section))?", "Create the blog section"),
    ("Gallery", r"(?:photo |image )?gallery|portfolio (?:page|section)", "Create the gallery"),
    ("Booking system", r"(?:online )?(?:booking|reservation|appointment)s?(?: (?:system|form|feature|page))?", "Build the booking system"),
    ("Chat / messaging", r"(?:live )?chat(?:bot)?|messaging|whatsapp (?:button|integration|chat)", "Add chat or messaging"),
    ("Notifications", r"(?:push |email |sms )?notifications?", "Set up notifications"),
    ("Reviews and ratings", r"(?:customer |product )?(?:reviews?(?: and ratings?)?|ratings?|testimonials?)(?: section)?", "Add reviews or testimonials"),
    ("Order tracking", r"order (?:tracking|history|management)", "Add order tracking"),
    ("Search engine optimisation", r"\bseo\b|search engine optimi[sz]ation", "Apply SEO basics"),
    ("Mobile-responsive design", r"(?:mobile[- ])?responsive(?: design)?|mobile[- ]friendly|works? on (?:mobile|phones?)", "Make the layout responsive"),
    ("Multiple languages", r"multi[- ]?lingual|multiple languages", "Add multi-language support"),
    ("Logo design", r"logo(?: design)?", "Design the logo"),
]

# (pattern, why it is unclear, question to ask)
VAGUE = [
    (r"as soon as possible|\basap\b|\bsoon\b|\burgent(?:ly)?\b|\bquickly\b|right away", "No date or duration is given, so the work cannot be scheduled.", "What exact date do you need this by?"),
    (r"\bmodern\b", "\"Modern\" means different things to different people.", "Can you share 2-3 designs you consider modern?"),
    (r"\b(?:attractive|beautiful|nice|good[- ]looking|cool|stylish|eye[- ]catching|catchy)\b(?: design| look)?", "Visual taste is subjective and cannot be checked without examples.", "Do you have preferred colours, brand guidelines or design references?"),
    (r"\b(?:professional|premium|high[- ]quality|clean)\b", "There is no measurable standard for this quality.", "Which example shows the level of quality and style you expect?"),
    (r"easy[- ]to[- ]use|user[- ]friendly|\bintuitive\b|\bsimple\b", "Ease of use depends on who the users are and what they need to do.", "Who will use it, and what must they be able to do easily?"),
    (r"\bfast\b(?: loading)?|high[- ]performance", "No speed or performance target is stated.", "Is there a target loading time or expected number of users?"),
    (r"\b(?:some|a few|several|many|various)\b(?: \w+)?", "The quantity is not specified.", "How many exactly are required?"),
    (r"\betc\b\.?|and so on|and more|and stuff|other (?:features|things)", "The list is open-ended, so the scope can keep growing.", "Can you list every remaining item you expect?"),
    (r"\b(?:like|similar to|same as) (?:amazon|flipkart|instagram|facebook|uber|airbnb|netflix|youtube)\b", "Copying a large product could mean hundreds of features.", "Which specific features of that product do you want?"),
    (r"\b(?:cheap|affordable|low[- ]cost|reasonable (?:price|budget))\b", "No budget figure is given.", "What budget range do you have in mind?"),
    (r"\b(?:better|improve[ds]?|revamp|upgrade)\b", "It does not say what is wrong now or how success is judged.", "What specifically should be different from the current version?"),
]

HEDGE = r"\b(?:maybe|might|possibly|perhaps|if possible|optional(?:ly)?|not sure|thinking (?:about|of)|could (?:also )?(?:add|have)|later on|in the future)\b"
NEGATOR = r"\b(?:no need (?:for|of|to)|no|not|without|don'?t|do not|doesn'?t|does not|exclud(?:e|ing)|skip)\b"

MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
NUM = r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve)"
DEADLINE = (rf"\b(?:within|in) {NUM}(?:\s*(?:-|to)\s*{NUM})? (?:working |business )?(?:days?|weeks?|months?)\b"
            rf"|\b{NUM}[- ](?:day|week|month) (?:deadline|timeline)\b"
            rf"|\b(?:by|before|on|until|deadline(?: is)?:?)\s+(?:the )?(?:\d{{1,2}}(?:st|nd|rd|th)?(?: of)? {MONTH}(?:,? \d{{4}})?|{MONTH} \d{{1,2}}(?:st|nd|rd|th)?(?:,? \d{{4}})?|{MONTH}\b(?: \d{{4}})?|\d{{1,2}}[/-]\d{{1,2}}(?:[/-]\d{{2,4}})?|(?:next |this )?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)|(?:the )?end of (?:the |this |next )?(?:week|month|year)|next (?:week|month))")
BUDGET = r"(?:₹|\$|€|£|\brs\.?|\binr\b|\busd\b)\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:k\b|lakhs?\b))?(?:\s?(?:-|to)\s?(?:₹|\$|€|£)?\d[\d,]*k?)?|\b\d[\d,]*\s?(?:rupees|dollars|inr|usd)\b|\bbudget (?:is|of|:)\s*\d[\d,]*k?"
AUDIENCE = r"\b(?:target (?:audience|users?|customers?)|aimed at|intended for|audience (?:is|:))[^.\n;]*|\bfor (?:students|children|kids|parents|teachers|patients|seniors|professionals|businesses|tourists|young adults)\b"

# (label, question, priority, detection pattern, project kinds: None = all)
CHECKS = [
    ("Project deadline", "What is the expected project deadline?", "High", DEADLINE, None),
    ("Budget", "What is your budget for this project?", "High", BUDGET, None),
    ("Number of pages or screens", "How many pages or screens are required, and which ones?", "High", rf"\b{NUM} (?:\w+ )?(?:pages?|screens?)\b", {"web", "shop", "app"}),
    ("Number of product categories", "How many product categories are required?", "High", rf"\b{NUM} (?:product )?categor", {"shop"}),
    ("Payment methods", "Which payment methods should be supported?", "High", r"\bupi\b|credit cards?|debit cards?|paypal|razorpay|stripe|cash on delivery|\bcod\b|net ?banking", {"shop"}),
    ("Shipping and delivery", "How should shipping, delivery charges and returns work?", "Medium", r"shipping|delivery|pick[- ]?up", {"shop"}),
    ("Content and images", "Who will provide the text, images and other content? Is it ready?", "High", r"(?:we|client|i)(?:'ll| will| can)? (?:provide|send|share|supply|write)|content (?:is |will be )?(?:ready|provided)|(?:you|freelancer|team)(?:'ll| will| should| need to)? (?:write|create|provide) (?:the )?(?:content|text|images)", None),
    ("Target audience", "Who is the target audience?", "Medium", AUDIENCE, None),
    ("Design references", "Do you have brand colours, a logo or design references?", "Medium", r"brand (?:guidelines?|colou?rs?)|colou?r (?:scheme|theme|palette)|figma|mock[- ]?ups?|design references?|reference (?:site|website|design)|(?:blue|green|red|black|white|purple|orange|pink|yellow) (?:theme|colou?rs?|and)", None),
    ("Platforms and devices", "Should it support Android, iOS or both?", "High", r"\bandroid\b|\bios\b|iphone|cross[- ]platform", {"app"}),
    ("Hosting and domain", "Do you already have a domain name and hosting?", "Low", r"\bhost(?:ing|ed)?\b|\bdomain\b|deploy|play ?store|app ?store", {"web", "shop", "app"}),
    ("Maintenance and support", "Do you need maintenance or support after delivery?", "Low", r"maintenance|support after|after[- ]launch|warranty", None),
    ("Final deliverables", "What exactly should be handed over at the end (live site, source code, files)?", "Medium", r"source code|deliverables?|hand[- ]?over|\bfiles?\b|live (?:site|website)", None),
]

TRIGGER = r"\b(?:need(?:s|ed)?|want(?:s|ed)?|require[sd]?|includ(?:e[sd]?|ing)|with|add|build|create|develop|design|make|write|prepare|redesign|should|must|also|looking for)\b"
FILLER = r"^(?:(?:a|an|the|to|us|me|we|i|it|is|be|being|have|has|need|needs|want|also|some|our|my|their|new|build|create|develop|design|make|add|include|including|write|prepare|show|display|contain|allow|should|must|will|can|and|with|for|please)\b\s*)+"
STOP = set("you your yours me we us our they them it this that these those website site app application project page pages one thing things soon possible quickly hear from know let thanks thank regards work working done complete completed finish able help look looking forward good well".split())


def _clean(s):
    return re.sub(r"\s+", " ", s).strip(" \t-–—•*.,:;!?\"'()")


def _sentences(text):
    text = text.replace("’", "'")
    parts = []
    for line in text.splitlines():
        bullet = bool(re.match(r"\s*(?:[-*•]|\d+[.)])\s+", line))
        line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line)
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])|;|\bbut\b|\bhowever\b", line):
            if _clean(s):
                parts.append((s.strip(), bullet))
    return parts


def _segment(sentence, start):
    """The comma-separated piece of a sentence that contains position start."""
    left = sentence.rfind(",", 0, start) + 1
    right = sentence.find(",", start)
    return sentence[left: right if right != -1 else len(sentence)]


def _negated(sentence, start, end):
    before = sentence[:start]
    hits = list(re.finditer(NEGATOR, before, re.I))
    if hits:
        gap = re.sub(r"^\s*(?:need|want|require|include|add)(?:ing|ed|s)?\b", "", before[hits[-1].end():], flags=re.I)
        if len(gap) <= 30 and not re.search(r"\b(?:add|need|want|include|with|only|just)\b", gap, re.I):
            return True
    return bool(re.match(r"\s*(?:is |are )?(?:not (?:needed|required|necessary)|isn't (?:needed|required))", sentence[end:], re.I))


def _first(pattern, text):
    m = re.search(pattern, text, re.I)
    return _clean(m.group(0)) if m else None


def validate(text):
    if not isinstance(text, str) or not text.strip():
        raise InputError("Please paste your client's project request first.")
    text = text.strip()
    if len(text) > MAX_CHARS:
        raise InputError(f"The request is too long. Please keep it under {MAX_CHARS:,} characters.")
    if len(text) < MIN_CHARS or len(re.findall(r"[A-Za-z]{2,}", text)) < MIN_WORDS:
        raise InputError("The request is too short to analyse. Add at least one full sentence describing the work.")
    return text


def analyze(text):
    text = validate(text).replace("’", "'")
    confirmed, unclear, excluded, tentative = {}, {}, {}, set()

    for sentence, bullet in _sentences(text):
        evidence = _clean(sentence)
        for label, pattern, task in FEATURES:
            for m in re.finditer(rf"\b(?:{pattern})\b", sentence, re.I):
                if _negated(sentence, m.start(), m.end()):
                    excluded[label] = evidence
                elif re.search(HEDGE, _segment(sentence, m.start()), re.I):
                    tentative.add(label)
                    unclear.setdefault(f"{label} (possibly)", {"phrase": _clean(_segment(sentence, m.start())), "reason": "The client has not committed to this, so it is not counted as a requirement.", "question": f"Do you definitely want this included: {label.lower()}?"})
                else:
                    confirmed.setdefault(label, {"label": label, "phrase": _clean(m.group(0)), "evidence": evidence, "task": task})

        for pattern, reason, question in VAGUE:
            m = re.search(pattern, sentence, re.I)
            if m:
                phrase = _clean(m.group(0))
                unclear.setdefault(pattern, {"phrase": phrase, "reason": reason, "question": question, "evidence": evidence})

        # Requirements that are not in the catalogue, taken in the client's own words.
        trigger = re.search(TRIGGER, sentence, re.I)
        if not (trigger or bullet):
            continue
        rest = sentence if bullet else sentence[trigger.end():]
        offset = len(sentence) - len(rest)
        pos = 0
        previous, joiner = sentence[:offset], ""
        for piece in re.split(r"(,(?!\d)|\band\b|\balso\b|\bplus\b|\bwith\b)", rest):
            start = offset + pos
            pos += len(piece)
            if piece.lower() in (",", "and", "also", "plus", "with"):
                joiner = piece.lower()
                continue
            before, previous = previous, piece
            # "website with X" lists a requirement; "book appointments with X" does not.
            if joiner == "with" and not re.search(r"\b(?:web ?site|app|store|shop|page)\s*$", before, re.I):
                continue
            item = re.sub(FILLER, "", _clean(piece), flags=re.I)
            if not item:
                continue
            if any(re.search(rf"\b(?:{p})\b", item, re.I) for _, p, _ in FEATURES):
                continue
            if any(re.search(p, item, re.I) for p in (DEADLINE, BUDGET, AUDIENCE, HEDGE, NEGATOR)):
                continue
            if re.match(r"(?:you|we|i|they|it|he|she|this|that|which|who|if|so|as|by|before|within|in|on|at)\b", item, re.I):
                continue
            if _negated(sentence, start, start + len(piece)):
                continue
            core = item
            for pattern, _, _ in VAGUE:
                core = re.sub(pattern, "", core, flags=re.I)
            words = [w for w in re.findall(r"[a-z][a-z'-]+", core.lower()) if w not in STOP]
            counted = re.search(rf"\b{NUM} (?:\w+ )?(?:pages|screens|categories)\b", item, re.I)
            if not (words or counted) or len(item.split()) > 14 or len(item) < 4:
                continue
            label = item[0].upper() + item[1:]
            confirmed.setdefault(label, {"label": label, "phrase": item, "evidence": evidence, "task": f"Deliver: {item}"})

    for label in list(excluded):
        confirmed.pop(label, None)
    # Drop generic labels already covered by a more specific one.
    specific = {"E-commerce website", "Web application"}
    if specific & confirmed.keys():
        confirmed.pop("Website", None)

    names = set(confirmed)
    if "E-commerce website" in names or {"Shopping cart", "Product pages"} & names:
        kind, project = "shop", "E-commerce website"
    elif "Mobile app" in names:
        kind, project = "app", "Mobile app"
    elif names & {"Website", "Web application", "Landing page", "Homepage"}:
        kind, project = "web", "Web application" if "Web application" in names else "Website"
    elif "Logo design" in names:
        kind, project = "other", "Design work"
    else:
        kind, project = "other", "Project"

    missing = [{"label": l, "question": q, "priority": p}
               for l, q, p, pattern, kinds in CHECKS
               if (kinds is None or kind in kinds) and not re.search(pattern, text, re.I)]

    facts = {"deadline": _first(DEADLINE, text), "budget": _first(BUDGET, text), "audience": _first(AUDIENCE, text)}
    urgency = next((u["phrase"] for k, u in unclear.items() if k == VAGUE[0][0]), None)

    return {
        "project_type": project,
        "confirmed": list(confirmed.values()),
        "unclear": list(unclear.values()),
        "missing": missing,
        "excluded": [{"label": l, "evidence": e} for l, e in excluded.items()],
        "facts": facts,
        "urgency": urgency,
    }

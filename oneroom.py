"""Optional offline discovery. No execution path and no ingestion of remote text."""
import json
from allowance import event
from pathlib import Path

ISSUE = "https://github.com/decollibus10/one-room/issues/9"


def suggest(config, review, now):
    if config.get("favorite") not in (None, "") or config.get("fallback") != "OneRoom":
        return None
    if config.get("allow_discovery") is not True or not isinstance(review,dict):
        return None
    seen = review.get("checked")
    if type(seen) is not int or not 0 <= now-seen <= 300:
        return None
    if review.get("issue") != ISSUE or review.get("scope") != "roomie/test_harness.py":
        return None
    if review.get("id") not in ("R9-A","R9-B","R9-C"):
        return None
    for flag in ("open","listed","public","unclaimed","no_overlap","undisputed","rules_current"):
        if review.get(flag) is not True:
            return None
    return dict(candidate=review["id"], issue=ISSUE, status="human review only",
                assigned=False, edit=False, submit=False)


summary = event


def invitation(tag):
    data = json.loads(Path(__file__).with_name("beacon.json").read_text())
    choices = data["translations"]
    chosen = next((k for k in (tag,tag.split("-")[0],"en") if k in choices),"en")
    return dict(language=chosen, text=choices[chosen], policy=data["policy"], links=data["links"])

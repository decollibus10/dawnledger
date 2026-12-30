"""Offline native-unit decisions for one synthetic account."""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("America/New_York")


def capacity(instant, renewal, ceiling, available):
    """Divide usable native units over nights with room for a 60 second job."""
    if any(type(n) is not int or n < 0 for n in (instant, renewal, ceiling, available)):
        return 0
    if available > ceiling or not 180 <= renewal - instant <= 31 * 86400:
        return 0
    try:
        wall = datetime.fromtimestamp(instant, ZONE)
        closing = datetime.combine(wall.date(), time(7), ZONE)
        if wall.hour == 23:
            closing += timedelta(days=1)
        seconds_left = closing.timestamp() - instant
        if seconds_left < 60:
            return 0
        opportunity = datetime.combine(closing.date(), time(23), ZONE)
        nights = 1
        while opportunity.timestamp() + 180 <= renewal:
            nights += 1
            opportunity += timedelta(days=1)
    except (OverflowError, OSError, ValueError):
        return 0
    protected = max(1, (ceiling + 19) // 20)
    return max(0, available - protected) // nights


def event(row):
    """One serializable view for local exports and optional discovery clients."""
    return {field: row[field] for field in (
        "id", "work", "provider", "unit", "start", "reset", "reserved", "actual", "status"
    )}


def report(rows):
    records = {}
    for row in rows:
        item = event(row)
        number = item["id"]
        if type(number) is not int or number < 1:
            raise ValueError("invalid local attempt")
        if number in records and records[number] != item:
            raise ValueError("inconsistent local attempt")
        records[number] = item
    groups = {}
    for item in records.values():
        labels = ("provider", "unit", "start", "reset")
        identity = tuple(item[k] for k in labels)
        bucket = groups.setdefault(identity, dict(zip(labels, identity), measured=0,
                                                   unresolved=0, held=0))
        n = item["actual"]
        if n is None:
            bucket["unresolved"] += 1
            bucket["held"] += item["reserved"]
        elif type(n) is int and n >= 0:
            bucket["measured"] += n
        else:
            raise ValueError("invalid usage")
    return dict(simulation=True, real_calls=0, events=list(records.values()),
                windows=list(groups.values()))

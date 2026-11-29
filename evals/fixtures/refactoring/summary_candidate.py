from summary import count_active_entries


def total_active_minutes(entries: list[str], *, minimum_minutes: int | None = None) -> int:
    """Sum the integer minute fields of active records."""
    total = 0
    for entry in entries:
        status, minutes = entry.split(":", 1)
        if status.strip().casefold() == "active":
            parsed = int(minutes)
            if minimum_minutes is None or parsed > minimum_minutes:
                total += parsed
    return total

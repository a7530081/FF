"""Read-only item preview. Selection uses the native optional slot, never an implicit default."""
def preview(rows, quest, *, enabled=False, selected_slot=None):
    if not enabled or quest not in rows:
        return None
    record = rows[quest]
    if record["open"]:
        return None
    choices = record["optional"]
    selected = next((row for row in choices if row["slot"] == selected_slot), None)
    if selected_slot is not None and (type(selected_slot) is not int or selected is None):
        raise ValueError("unknown optional slot")
    return {"fixed": [row.copy() for row in record["fixed"]],
            "optional": [row.copy() for row in choices],
            "selected": selected.copy() if selected else None}

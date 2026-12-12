"""Apply a host-confirmed island harvest to a new pouch and receipt snapshot."""


def gather(catalog, pouch, keys, receipts, *, enabled=False, zone, mode, unlocked,
           placement, gathering, material, confirmed_award, quantity, receipt):
    if not enabled or unlocked is not True or (zone, mode)!=(1055, 1):
        return None
    if any(type(v) is not int for v in (zone, mode, placement, gathering, material, quantity)):
        return None
    item=catalog["materials"].get(str(material))
    node=catalog["gathering"].get(str(gathering))
    if item is None or node is None or str(placement) not in catalog["placements"]:
        return None
    if item.get("confirmedObject") is not None and node != item["confirmedObject"]:
        return None
    if item["toolKey"] and item["toolKey"] not in keys:
        return None
    # Physical placement, sheet row, item and amount must refer to the same authoritative harvest.
    # The maps prove each endpoint separately; they do not contain the server's drop table.
    if not isinstance(receipt,str) or not receipt or quantity<=0:
        return None
    signature=(zone,mode,placement,gathering,material,quantity)
    if confirmed_award != signature or receipt in receipts:
        return None
    slot=item["pouch"]
    if type(pouch.get(slot,0)) is not int or pouch.get(slot,0)<0:
        return None
    after=dict(pouch)
    after[slot]=after.get(slot,0)+quantity
    return after,receipts|{receipt}

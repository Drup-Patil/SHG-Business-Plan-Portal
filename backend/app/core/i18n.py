"""Small helpers for bilingual text."""


def format_inr(paise: int | None) -> str:
    """12500000 -> '₹1,25,000' (Indian grouping, rupees, no decimals)."""
    if paise is None:
        return "-"
    rupees = round(paise / 100)
    sign = "-" if rupees < 0 else ""
    s = str(abs(rupees))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ",".join(groups) + "," + tail
    return f"{sign}₹{s}"

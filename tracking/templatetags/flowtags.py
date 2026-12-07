from django import template

register = template.Library()


@register.filter
def tone(pct):
    """Colour band for a score percentage: good / mid / low / none."""
    if pct is None:
        return "none"
    if pct >= 80:
        return "good"
    if pct >= 50:
        return "mid"
    return "low"


@register.filter
def css_pct(pct):
    """Percentage as a plain number for use in width:…%."""
    return f"{(pct or 0):.1f}"


@register.filter
def initial(name):
    name = (name or "").strip()
    return name[:1].upper()

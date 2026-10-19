from django import template

register = template.Library()


@register.filter
def money(value):
    if value is None or value == "":
        return "Kelishiladi"
    return f"{value:,.2f}".rstrip("0").rstrip(".").replace(",", " ")

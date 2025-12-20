from django import template

register = template.Library()

@register.filter
def add_class(field, css_class):
    attrs = field.field.widget.attrs.copy()
    existing = attrs.get('class', '')
    if existing:
        attrs['class'] = existing + ' ' + css_class
    else:
        attrs['class'] = css_class
    return field.as_widget(attrs=attrs)
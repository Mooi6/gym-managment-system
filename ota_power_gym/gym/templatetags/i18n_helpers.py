from django import template
from django.utils.translation import get_language

register = template.Library()


@register.simple_tag
def bilingual(english_text, arabic_text):
    language = get_language() or 'en'
    return arabic_text if language.startswith('ar') else english_text

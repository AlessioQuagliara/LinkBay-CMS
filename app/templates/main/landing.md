# {{ brand }}

> {{ h1_pre }}{{ h1_hi }}{{ h1_post }}

{{ lede }}

## {{ readers_title }}
{% for e in readers %}
- {{ e }}
{% endfor %}

## {{ features_title }}
{% for feat in features %}
### {{ feat.title }}
{{ feat.text }}
{% for b in feat.bullets %}
- {{ b }}
{% endfor %}
{% endfor %}

## {{ formats_title }}
{{ formats_lead }}
{% for fm in formats %}
- {{ fm.name }} — {{ fm.note }}
{% endfor %}

## Come funziona
{% for s in steps %}
{{ s.n }}. {{ s.title }} — {{ s.text }}
{% endfor %}

## {{ faq_title }}
{% for f in faqs %}
### {{ f.q }}
{{ f.a }}
{% endfor %}

## {{ solnovo_title }}
{{ solnovo_text }} {{ solnovo_url }}

---
- Richiedi il tuo sito: {{ base_url }}/auth/register
- Accedi: {{ base_url }}/auth/login
- Versione web: {{ base_url }}/

© 2026 {{ brand }} — {{ footer_note }}

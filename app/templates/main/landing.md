# {{ brand }}

> {{ h1_pre }}{{ h1_hi }}{{ h1_post }}

{{ lede }}

## {{ readers_title }}
{% for e in readers %}
- {{ e }}
{% endfor %}

## Come funziona
{% for s in steps %}
### {{ s.n }}. {{ s.title }}
{{ s.text }}
{% endfor %}

## Cosa pubblichi
{% for fm in formats %}
- {{ fm.name }} — {{ fm.note }}
{% endfor %}

## {{ features_title }}
{% for feat in features %}
### {{ feat.title }}
{{ feat.text }}
{% for b in feat.bullets %}
- {{ b }}
{% endfor %}
{% endfor %}

## {{ plan_label }} — {{ plan_period }}
€{{ plan_price }}
{% for b in plan_bullets %}
- {{ b }}
{% endfor %}

## {{ faq_title }}
{% for f in faqs %}
### {{ f.q }}
{{ f.a }}
{% endfor %}

---
- Crea il tuo sito: {{ base_url }}/auth/register
- Accedi: {{ base_url }}/auth/login
- Versione HTML: {{ base_url }}/

© 2026 {{ brand }} — {{ footer_note }}

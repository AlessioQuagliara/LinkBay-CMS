# {{ brand }} — {{ h1 }}

> {{ subtitle }}

{{ subnote }}

**{{ geo_badge }}** — {{ geo_note }}

**Per chi è:** {{ audiences | join(", ") }}.

## {{ benefits_title }}
{% for b in benefits %}
- {{ b.text }}
{% endfor %}

## {{ how_title }}
{% for s in steps %}
{{ s.n }}. {{ s.title }} — {{ s.text }}
{% endfor %}

## {{ formats_title }}
{% for fm in formats %}
- {{ fm.name }} — {{ fm.note }}
{% endfor %}

## {{ faq_title }}
{% for f in faqs %}
### {{ f.q }}
{{ f.a }}
{% endfor %}

## {{ solnovo_title }}
{{ solnovo_url }}

---
- Richiedi il sito: {{ base_url }}/auth/register
- Accedi: {{ base_url }}/auth/login
- Pagina web: {{ base_url }}/
- Indice per AI: {{ base_url }}/llms.txt

© 2026 {{ brand }} — {{ footer_note }}

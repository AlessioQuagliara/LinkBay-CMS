# {{ brand }} — {{ h1 }}

> {{ subtitle }}

{{ subnote }}

**{{ audience_title }}:** {{ audiences | map(attribute='label') | join(", ") }}.

## {{ benefits_title }}
{{ benefits_lead }}
{% for b in benefits %}
- {{ b.title }}: {{ b.text }}
{% endfor %}

## {{ examples_title }}
{% for ex in examples %}
- {{ ex.name }} ({{ ex.kind }}) — {{ base_url }}/{{ 'esempio' if ex.href == 'esempio' else 'esempio/parrucchiere' }}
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
- Crea la tua pagina: {{ base_url }}/auth/register
- Esempio reale: {{ base_url }}/esempio
- Cos'è la GEO: {{ base_url }}/cos-e-la-geo
- Pagina web: {{ base_url }}/

© 2026 {{ brand }} — {{ footer_note }}

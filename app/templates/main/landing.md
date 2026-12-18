# {{ brand }} — {{ h1 }}

> {{ subtitle }}

{{ subnote }}

**{{ audience_title }}:** {{ audiences | map(attribute='label') | join(", ") }}.

## {{ compare_title }}

**{{ compare_old_label }}**
{% for item in compare_old %}
- {{ item }}
{% endfor %}

**{{ compare_new_label }}**
{% for item in compare_new %}
- {{ item }}
{% endfor %}

## {{ examples_title }}
{% for ex in examples %}
- {{ ex.name }} ({{ ex.kind }}) — {{ ex.desc }} — pagina: {{ base_url }}/esempio{{ ex.path }} · testo per AI: {{ base_url }}/esempio{{ ex.path }}/index.md
{% endfor %}

## {{ how_title }}
{% for s in steps %}
{{ s.n }}. {{ s.title }} — {{ s.text }}
{% endfor %}

## {{ formats_title }}
{{ formats_lead }}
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
- Crea la tua scheda: {{ base_url }}/auth/register
- Esempi reali: {{ base_url }}/esempio · {{ base_url }}/esempio/parrucchiere
- Cos'è la GEO: {{ base_url }}/cos-e-la-geo
- Pagina web: {{ base_url }}/

© 2026 {{ brand }} — {{ footer_note }}

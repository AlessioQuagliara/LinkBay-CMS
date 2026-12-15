# {{ brand }}

> {{ tagline }}

{{ lede }}

## {{ how_title }}
{% for s in steps %}
### {{ s.title }}
{{ s.text }}
{% endfor %}
## {{ what_title }}
{% for f in features %}
- {{ f }}
{% endfor %}
## Link
- Registrati (gratis): {{ base_url }}/auth/register
- Accedi: {{ base_url }}/auth/login
- Pagina HTML: {{ base_url }}/

© 2026 {{ brand }} — {{ base_url }}/terms-of-service · {{ base_url }}/privacy-policy · {{ base_url }}/cookie-policy

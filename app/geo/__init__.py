"""Motore GEO: dal JSON di un sito produce HTML, Markdown, JSON-LD, llms.txt,
robots.txt e sitemap.xml da un'unica sorgente (vedi PLAN.md, Fase 3).

- schema.py  — modello Pydantic dei dati sito (validazione del form)
- render.py  — renderizzazione da Jinja2 (una sorgente, più formati)
- public.py  — blueprint dei tenant (sottodomini), content negotiation
- hosts.py   — risoluzione host app vs sottodominio tenant
- templates/ — page.html.j2, page.md.j2, llms.txt.j2, robots.txt.j2,
               sitemap.xml.j2
"""

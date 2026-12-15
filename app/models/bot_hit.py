from app.extensions import db


class BotHitDaily(db.Model):
    """Contatore aggregato giornaliero delle visite dei bot (GPTBot,
    ClaudeBot, Googlebot, PerplexityBot, …), per sito e per formato servito
    (html | markdown). Il rilevamento avviene SOLO dallo User-Agent e serve
    solo a conteggiare — non cambia mai il contenuto servito (rischio cloaking).
    Scrittura: INSERT ... ON CONFLICT DO UPDATE (vedi app/geo/public.py)."""

    __tablename__ = "bot_hits_daily"

    site_id = db.Column(
        db.Integer, db.ForeignKey("sites.id", ondelete="CASCADE"), primary_key=True
    )
    day = db.Column(db.Date, primary_key=True)
    bot = db.Column(db.String(40), primary_key=True)
    format = db.Column(db.String(10), primary_key=True)  # "html" | "markdown"
    hits = db.Column(db.Integer, nullable=False, default=1)

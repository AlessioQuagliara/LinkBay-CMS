import os
from dotenv import load_dotenv

# Carica le variabili d'ambiente dal file .env
load_dotenv()

class Config:
    """
    Configurazione generale dell'applicazione.
    """
    LANGUAGES = ['en', 'it', 'es', 'fr', 'de']
    DEFAULT_LANGUAGE = 'en'
    
    # Chiave segreta per la sicurezza dell'app
    SECRET_KEY = os.getenv("SECRET_KEY", "REDACTED_LEGACY_SECRET_KEY")

    # Configurazione database PostgreSQL per CMS_DEF
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'postgresql+psycopg2://root:root@localhost/cms_def')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # configurazione per Google AUTH
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "REDACTED_GOOGLE_CLIENT_ID.apps.googleusercontent.com")
    GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "GOCSPX-REDACTED_GOOGLE_SECRET")
    FACEBOOK_CLIENT_ID = os.getenv("FACEBOOK_CLIENT_ID", "474199322354663")
    FACEBOOK_CLIENT_SECRET = os.getenv("FACEBOOK_CLIENT_SECRET", "REDACTED_LEGACY_SECRET")
    APPLE_CLIENT_ID = os.getenv("APPLE_CLIENT_ID", "REDACTED_GOOGLE_CLIENT_ID.apps.googleusercontent.com")
    APPLE_CLIENT_SECRET = os.getenv("APPLE_CLIENT_SECRET", "GOCSPX-REDACTED_GOOGLE_SECRET")

    # DeepSeek API Key
    DEEPSEEK_API_KEY = 'sk-REDACTED_API_KEY'

    # Configurazione per l'invio di email
    MAIL_SERVER = 'smtps.aruba.it'
    MAIL_PORT = 465
    MAIL_USE_TLS = False
    MAIL_USE_SSL = True
    MAIL_USERNAME = 'noreply@linkbay-cms-support.com'
    MAIL_PASSWORD = 'WtQ5i8h20@'
    MAIL_DEFAULT_SENDER = 'noreply@linkbay-cms-support.com'
    
    if os.getenv('ENVIRONMENT') == 'development':
        # Altre configurazioni 
        SESSION_COOKIE_SECURE = False  # PER CHI MODIFICA = Sicuro solo su HTTPS, disabilitato in locale
        SESSION_PERMANENT = False  # PER CHI MODIFICA = Non mantenere la sessione dopo la chiusura del browser
        # Configurazioni GoDaddy API TEST
        GODADDY_API_URL = 'https://api.ote-godaddy.com/v1'
        GODADDY_API_KEY = '3mM44WkB29Cg9H_GRJds69oVsyQQrUYFoeTyh'
        GODADDY_API_SECRET = '42FBcBbn8SZFWuGGsetaDF'
        # Configurazioni Stripe interne
        STRIPE_WEBHOOK_SECRET = 'whsec_1ed569a345b3c8495889ef29f755ed3cc625b21d5dace1785aba1ded3361a5ef'
        STRIPE_SECRET_KEY='sk_live_REDACTED_FROM_HISTORY'
        STRIPE_PUBLISHABLE_KEY='pk_live_REDACTED_FROM_HISTORY'
    else:
        SESSION_COOKIE_SECURE = True  # PER CHI MODIFICA = Sicuro solo su HTTPS, disabilitato in locale
        SESSION_PERMANENT = True  # PER CHI MODIFICA = Non mantenere la sessione dopo la chiusura del browser
        # Configurazioni GoDaddy API PRODUZIONE
        GODADDY_API_URL = 'https://api.godaddy.com/v1'
        GODADDY_API_KEY = 'h1p3oVvDvVzt_4bcJJnnHMd3naQ74EaWzzS'  
        GODADDY_API_SECRET = 'NeLezhbgDrRdE56raE5KmY'  
        # Configurazioni Stripe interne
        STRIPE_WEBHOOK_SECRET = 'whsec_1ed569a345b3c8495889ef29f755ed3cc625b21d5dace1785aba1ded3361a5ef'
        STRIPE_SECRET_KEY='sk_live_REDACTED_FROM_HISTORY'
        STRIPE_PUBLISHABLE_KEY='pk_live_REDACTED_FROM_HISTORY'

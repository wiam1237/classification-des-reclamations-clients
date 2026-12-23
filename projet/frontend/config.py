import os

# URL de l'API backend
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

# Clé API optionnelle (X-API-Key)
API_KEY = os.getenv("API_KEY", None)

# Timeout pour les requêtes API (en secondes)
TIMEOUT = 10

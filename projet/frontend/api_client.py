import requests
from frontend.config import API_URL, API_KEY, TIMEOUT

class APIClient:
    def __init__(self):
        self.base_url = API_URL.rstrip('/')
        self.headers = {}
        if API_KEY:
            self.headers["X-API-Key"] = API_KEY

    def _handle_response(self, response):
        try:
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            if response.status_code == 422:
                detail = response.json().get("detail", "Erreur de validation des données.")
                return {"error": f"Erreur 422 : {detail}"}
            elif response.status_code == 401:
                return {"error": "Erreur 401 : Clé API invalide ou absente."}
            return {"error": f"Erreur API ({response.status_code}) : {str(e)}"}
        except Exception as e:
            return {"error": f"Erreur inattendue : {str(e)}"}

    def health(self, timeout=None):
        try:
            response = requests.get(f"{self.base_url}/health", timeout=TIMEOUT if timeout is None else timeout)
            return self._handle_response(response)
        except requests.exceptions.ConnectionError:
            return {"error": "Impossible de se connecter au backend. Vérifiez qu'il est lancé."}
        except requests.exceptions.Timeout:
            return {"error": "Le backend a mis trop de temps à répondre (Timeout)."}

    def get_categories(self):
        try:
            response = requests.get(f"{self.base_url}/categories", headers=self.headers, timeout=TIMEOUT)
            return self._handle_response(response)
        except Exception as e:
            return {"error": f"Erreur lors de la récupération des catégories : {str(e)}"}

    def predict(self, text):
        try:
            payload = {"text": text}
            response = requests.post(f"{self.base_url}/predict", json=payload, headers=self.headers, timeout=TIMEOUT)
            return self._handle_response(response)
        except Exception as e:
            return {"error": f"Erreur lors de la prédiction : {str(e)}"}

    def send_correction(self, text, final_category, final_urgent=None, agent_id=None, comment=None):
        try:
            payload = {
                "text": text,
                "final_category": final_category,
                "final_urgent": final_urgent,
                "agent_id": agent_id,
                "comment": comment
            }
            # Nettoyage des None pour correspondre au schéma Pydantic
            payload = {k: v for k, v in payload.items() if v is not None}
            response = requests.post(f"{self.base_url}/corrections", json=payload, headers=self.headers, timeout=TIMEOUT)
            return self._handle_response(response)
        except Exception as e:
            return {"error": f"Erreur lors de l'envoi de la correction : {str(e)}"}

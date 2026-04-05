import os
import google.generativeai as genai
from dotenv import load_dotenv

# On charge ta clé API depuis le fichier .env
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("Erreur : La clé API n'a pas été trouvée. Vérifie ton fichier .env")
else:
    genai.configure(api_key=api_key)
    print("Clé trouvée ! Voici les modèles que tu peux utiliser : \n")
    
    # On interroge les serveurs de Google
    try:
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                print(f"- {m.name}")
    except Exception as e:
        print(f"Erreur lors de la connexion : {e}")
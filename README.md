# SecurFit - Coach IA Fitness

Une application web qui offre des programmes d'entraînement et de nutrition personnalisés générés par l'IA Google Gemini.

## Installation

### 1. Cloner le projet
```bash
cd securfit_app
```

### 2. Créer un environnement virtuel
```bash
python -m venv venv
venv\Scripts\activate  # Sur Windows
source venv/bin/activate  # Sur macOS/Linux
```

### 3. Installer les dépendances
```bash
pip install -r requirements.txt
```

### 4. Configurer la clé API
1. Copie le fichier `.env.example` en `.env`
2. Remplace `ta_cle_api_ici` par ta clé API Google Gemini
```bash
copy .env.example .env
```

## Utilisation

Lancer l'application :
```bash
python app.py
```

L'application sera disponible à : `http://localhost:5000`

## Structure du projet

- `app.py` - Application Flask principale
- `test_api.py` - Utilitaire pour tester la connexion à l'API
- `CONSIGNES_JURY_TECH_PRO.md` - Argumentaire technique pour le jury
- `templates/index.html` - Interface utilisateur
- `.env` - Configuration locale (Non suivi par Git)

## Sécurité

- Les clés API sont stockées dans `.env` et **non pas dans le code**
- Le fichier `.env` est ignoré par Git pour éviter les fuites de clés

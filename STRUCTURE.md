# 📁 Structure du Projet SecurFit

## Arborescence

```
securfit_app/
├── app.py                  # Application Flask principale
├── test_api.py            # Test de connexion à l'API Gemini
├── .env                    # Variables d'environnement (à créer)
├── .env.example           # Template .env
├── .gitignore             # Fichiers ignorés par Git
├── requirements.txt       # Dépendances Python
├── README.md              # Documentation
│
├── templates/             # Templates HTML
│   ├── index.html         # Page principale
│   ├── style.css          # ⚠️ Obsolète (voir static/css)
│   └── script.js          # ⚠️ Obsolète (voir static/js)
│
└── static/                # ✅ Fichiers statiques (CSS, JS, images)
    ├── css/
    │   └── style.css      # Feuille de styles principale
    └── js/
        └── script.js      # Scripts JavaScript
```

## Bonne Structure MVP

✅ **CSS séparé** - Maintenabilité et performance
✅ **JavaScript séparé** - Réutilisabilité et organisation
✅ **Dossier static** - Convention Flask
✅ **HTML épuré** - Facilité de lecture

## Chargement des Fichiers

Flask charge automatiquement :
- **CSS**: `static/css/style.css` → via `{{ url_for('static', filename='css/style.css') }}`
- **JS**: `static/js/script.js` → via `{{ url_for('static', filename='js/script.js') }}`

## Évolution Future

Pour scaler le projet :

```
static/
├── css/
│   ├── style.css
│   ├── layouts/
│   │   ├── header.css
│   │   └── footer.css
│   └── components/
│       ├── buttons.css
│       └── forms.css
├── js/
│   ├── script.js
│   ├── utils/
│   │   └── api.js
│   └── components/
│       └── slider.js
└── images/
    └── logo.png
```

## Note

Les fichiers `templates/style.css` et `templates/script.js` peuvent être supprimés - ils ne sont plus utilisés.

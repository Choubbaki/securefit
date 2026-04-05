from flask import Flask, render_template, request, redirect, url_for, flash
import os
import google.generativeai as genai
from dotenv import load_dotenv
from datetime import datetime
from functools import wraps
import PIL.Image

import pymysql
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer, SignatureExpired

# Charger les variables d'environnement depuis .env
load_dotenv()

# ========================================
# CREATION BASE DE DONNEES (SI NECESSAIRE)
# ========================================
try:
    connection = pymysql.connect(host='localhost', user='root', password='')
    with connection:
        with connection.cursor() as cursor:
            cursor.execute("CREATE DATABASE IF NOT EXISTS securfit_db")
except Exception as e:
    print("Information MySQL :", str(e))

app = Flask(__name__)
# On utilise une clé fixe pour que les sessions utilisateurs (cookies de connexion) ne soient pas détruites à chaque redémarrage du serveur !
app.secret_key = "securfit_ai4sdg3_cle_securisee_super_forte"

# ========================================
# CONFIGURATION MYSQL & LOGIN
# ========================================
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/securfit_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = "Veuillez vous connecter."
login_manager.login_message_category = "error"

# ========================================
# CONFIGURATION GMAIL (FLASK-MAIL)
# ========================================
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.getenv("MAIL_USERNAME") 
app.config['MAIL_PASSWORD'] = os.getenv("MAIL_PASSWORD") 

mail = Mail(app)
s = URLSafeTimedSerializer(app.secret_key)

# Modèles de base de données
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    is_verified = db.Column(db.Boolean, default=False)
    points = db.Column(db.Integer, default=0) # Ajout du score pour le classement
    is_admin = db.Column(db.Boolean, default=False) # NOUVEAU: Droits Administrateur
    
    # Relations
    logs = db.relationship('FatigueLog', backref='user', lazy=True)

class FatigueLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    level = db.Column(db.Integer, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

# MODÈLE : ACTUALITÉS (NEWS)
class News(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    author = db.relationship('User', backref=db.backref('news', lazy=True))
    is_ai_generated = db.Column(db.Boolean, default=False)  # Tag IA

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# DÉCORATEUR POUR L'ACCÈS ADMINISTRATEUR EXCLUSIF
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash("Accès refusé. Privilèges Administrateur requis.", "error")
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# Création des tables 
with app.app_context():
    # db.drop_all() # Bloqué par mesure de sécurité !
    db.create_all()
    
    # Création automatique du compte UNIQUE Administrateur
    if not User.query.filter_by(username='admin').first():
        admin_account = User(
            username='admin',
            password_hash=generate_password_hash('P@ssword123', method='pbkdf2:sha256'),
            email='admin@smartfit.ai',
            is_admin=True,
            points=9999
        )
        db.session.add(admin_account)
        db.session.commit()

# ========================================
# CONFIGURATION IA
# ========================================
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("ATTENTION : La clé API GEMINI n'est pas configurée.")
else:
    genai.configure(api_key=api_key)

model = genai.GenerativeModel('models/gemini-2.5-flash')

# ========================================
# FONCTIONS EMAIL
# ========================================
def send_verification_email(user_email):
    if not app.config['MAIL_USERNAME'] or not app.config['MAIL_PASSWORD']:
        print("ATTENTION: Impossible d'envoyer l'e-mail. Config Gmail manquante.")
        return False
    try:
        token = s.dumps(user_email, salt='email-confirm')
        link = url_for('confirm_email', token=token, _external=True)
        msg = Message('SmartFit AI - Confirmez votre adresse E-mail', 
                      sender=app.config['MAIL_USERNAME'], 
                      recipients=[user_email])
        msg.body = f"Lien de confirmation : {link}"
        mail.send(msg)
        return True
    except Exception as e:
        print("Erreur globale lors de l'envoi de l'e-mail :", e)
        return False

# ========================================
# ROUTES AUTH
# ========================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('dashboard'))
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username')).first()
        if user and check_password_hash(user.password_hash, request.form.get('password')):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash("Identifiants incorrects.", "error")
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated: return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        
        if User.query.filter_by(username=username).first():
            flash("Ce nom d'utilisateur est déjà pris.", "error")
        elif email and User.query.filter_by(email=email).first():
            flash("Cet e-mail est déjà utilisé.", "error")
        else:
            new_user = User(username=username, 
                            password_hash=generate_password_hash(request.form.get('password'), method='pbkdf2:sha256'), 
                            email=email,
                            is_admin=False)
            db.session.add(new_user)
            db.session.commit()
            
            if email and not send_verification_email(email):
                flash("Veuillez configurer votre .env pour que l'envoi d'e-mail fonctionne.", "info")
                
            login_user(new_user)
            return redirect(url_for('dashboard'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        email = request.form.get('email')
        current_user.phone = request.form.get('phone')
        
        if email != current_user.email:
            if User.query.filter(User.email == email, User.id != current_user.id).first():
                flash("Cet e-mail est déjà utilisé.", "error")
            else:
                current_user.email = email
                current_user.is_verified = False
                send_verification_email(email)
                flash("E-mail mis à jour. Veuillez vérifier votre boîte de réception.", "info")
        else:
            flash("Profil mis à jour !", "success")
        db.session.commit()
        return redirect(url_for('profile'))
    return render_template('profile.html')

@app.route('/confirm_email/<token>')
@login_required
def confirm_email(token):
    try:
        email = s.loads(token, salt='email-confirm', max_age=3600)
        if current_user.email == email:
            current_user.is_verified = True
            db.session.commit()
            flash("Votre adresse e-mail a été vérifiée avec succès.", "success")
    except:
        flash("Lien invalide ou expiré.", "error")
    return redirect(url_for('profile'))

@app.route('/resend_verification')
@login_required
def resend_verification():
    if current_user.email and not current_user.is_verified:
        send_verification_email(current_user.email)
        flash("Un nouvel e-mail a été envoyé (Avis : requiert config GMAIL .env valide).", "info")
    return redirect(url_for('profile'))

# ========================================
# ROUTES ADMIN & NEWS
# ========================================
@app.route('/admin', methods=['GET', 'POST'])
@admin_required
def admin_dashboard():
    # SI l'admin publie une actualité
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        if title and content:
            new_news = News(title=title, content=content, author_id=current_user.id)
            db.session.add(new_news)
            db.session.commit()
            flash("Notification utilisateur (Actualité) diffusée avec succès.", "success")
        return redirect(url_for('admin_dashboard'))

    # CALCUL DES K.P.I (Indicateurs Clés de Performance - Excluant l'Admin)
    clients_normaux = User.query.filter_by(is_admin=False).all()
    total_users = len(clients_normaux)
    total_points = sum(u.points for u in clients_normaux)
    
    # Calcul de la moyenne de fatigue de la communauté (Excluant l'Admin)
    client_ids = [u.id for u in clients_normaux]
    if client_ids:
        all_logs = FatigueLog.query.filter(FatigueLog.user_id.in_(client_ids)).all()
    else:
        all_logs = []
        
    avg_fatigue = round(sum(log.level for log in all_logs) / max(len(all_logs), 1), 1)
    
    # Récupérer les 20 dernières actualités publiées
    recent_news = News.query.order_by(News.date_posted.desc()).limit(20).all()
    
    return render_template('admin.html', 
                           total_users=total_users, 
                           total_points=total_points, 
                           avg_fatigue=avg_fatigue,
                           recent_news=recent_news,
                           all_users=clients_normaux)

@app.route('/news')
@login_required
def news():
    feed = News.query.order_by(News.date_posted.desc()).all()
    return render_template('news.html', feed=feed)

@app.route('/news/generate-ai', methods=['POST'])
@login_required
def generate_ai_news():
    """Génère automatiquement un article santé via Gemini (API JSON pour AJAX)."""
    from flask import jsonify
    import random
    
    topics = [
        "5 exercices express pour réduire la fatigue mentale",
        "Le sommeil et les performances cognitives",
        "Hydratation et concentration : les bons réflexes",
        "La méthode 4-7-8 contre le stress",
        "Les 7 aliments anti-fatigue à adopter",
        "Micro-pauses : la science des 5 minutes",
        "Magnésium et récupération musculaire",
        "20 minutes de marche par jour : les bienfaits prouvés",
        "Burn-out : 5 signaux d'alarme à ne pas ignorer",
        "Méditation pour débutants : protocole 7 jours",
    ]
    topic = random.choice(topics)
    
    try:
        admin_user = User.query.filter_by(is_admin=True).first()
        if not admin_user:
            return jsonify({'success': False, 'error': 'Compte admin introuvable.'}), 400
        
        prompt = f"""Tu es rédacteur de SmartFit AI (ODD 3 — Santé et Bien-être).
Rédige un article santé court (150-200 mots maximum) sur : "{topic}"

Format STRICT :
Ligne 1 : Le titre (sans préfixe)
Ligne 2 : vide
Lignes suivantes : 3 conseils numérotés + 1 ligne "À retenir :"

Français, ton bienveillant et direct. Pas de mise en forme markdown."""

        response = model.generate_content(prompt)
        raw = response.text.strip()
        
        lines = raw.split('\n')
        title = lines[0].replace('**', '').replace('#', '').strip()
        content = '\n'.join(lines[1:]).strip()
        
        if not title or not content:
            return jsonify({'success': False, 'error': 'Contenu vide retourné par l\'IA.'}), 500
        
        new_article = News(
            title=title,
            content=content,
            author_id=admin_user.id,
            is_ai_generated=True
        )
        db.session.add(new_article)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'article': {
                'id': new_article.id,
                'title': title,
                'content': content,
                'date': new_article.date_posted.strftime('%d %b %Y · %H:%M')
            }
        })
        
    except Exception as e:
        print("Erreur génération news IA:", e)
        return jsonify({'success': False, 'error': 'Erreur IA. Vérifiez la clé API Gemini.'}), 500

# ========================================
# ROUTES PREMIUM (Tracker, Défis, Commu)
# ========================================
@app.route('/tracker')
@login_required
def tracker():
    from datetime import timedelta
    logs = FatigueLog.query.filter_by(user_id=current_user.id).order_by(FatigueLog.date.asc()).all()
    dates  = [log.date.strftime('%d/%m') for log in logs]
    levels = [log.level for log in logs]
    
    ai_report = None
    report_error = None

    if levels:
        try:
            # Données des 7 derniers jours pour le rapport
            recent_logs = logs[-7:] if len(logs) >= 7 else logs
            avg_recent  = round(sum(l.level for l in recent_logs) / len(recent_logs), 1)
            avg_all     = round(sum(l.level for l in logs) / len(logs), 1)
            trend       = "en hausse (dégradation)" if (len(levels) >= 2 and levels[-1] > values[-2] if (values := levels) else False) else "stable ou en baisse (amélioration)" 
            history_str = ", ".join([f"{log.date.strftime('%d/%m')} → {log.level}/10" for log in recent_logs])
            
            prompt = f"""Tu es MedAI, un médecin du sport intelligent intégré à l'application SmartFit AI (ODD 3 — Bien-être et Santé).
            
Voici les données de fatigue récentes de l'utilisateur '{current_user.username}' :
- Historique récent : {history_str}
- Moyenne des 7 derniers jours : {avg_recent}/10
- Moyenne globale : {avg_all}/10
- Nombre total d'enregistrements : {len(logs)}
- Score de points ODD3 acquis : {current_user.points} pts

Génère un **rapport de débrief médical complet et personnalisé** structuré ainsi :
1. **BILAN GÉNÉRAL (2-3 phrases)** : État de santé globale, tendance observée, ton empathique mais direct.
2. **POINTS POSITIFS** : Ce que l'utilisateur fait bien (2 bullet points max).
3. **POINTS D'ATTENTION** : Risques ou alertes détectées (2 bullet points max).
4. **RECOMMANDATIONS PRIORITAIRES** : 3 actions concrètes, mesurables et réalisables aujourd'hui.
5. **MESSAGE DE MOTIVATION** : Une phrase percutante et personnalisée (pas générique).

Réponds en français, de manière concise, professionnelle et bienveillante. Utilise des émojis de manière subtile."""

            response = model.generate_content(prompt)
            ai_report = response.text
        except Exception as e:
            print("Erreur rapport IA tracker:", e)
            report_error = "Rapport IA temporairement indisponible."
    
    return render_template('tracker.html', dates=dates, levels=levels,
                           ai_report=ai_report, report_error=report_error)

@app.route('/challenges', methods=['GET', 'POST'])
@login_required
def challenges():
    # Validation Anti-Triche via IA Vision
    if request.method == 'POST':
        if 'image' not in request.files:
            flash("Tentative refusée. Vous devez prouver l'action avec une photo.", "error")
            return redirect(url_for('challenges'))
            
        file = request.files['image']
        challenge_type = request.form.get('challenge_type', '')
        
        if file.filename == '':
            flash("Erreur: Image vide. L'IA attend une véritable preuve photographique.", "error")
            return redirect(url_for('challenges'))
            
        try:
            img = PIL.Image.open(file)
            
            prompt_gemini = f"""
Tu es l'arbitre intraitable d'une compétition santé (SecureFit). Le joueur veut valider l'objectif : '{challenge_type}'.
Règles de validation :
- Si l'objectif est 'hydratation', la photo DOIT montrer de l'eau, un verre ou une bouteille d'eau. 
- Si l'objectif est 'cardio', la photo DOIT montrer des baskets, une salle de sport, de l'équipement ou un environnement de course.
- L'utilisateur essaie tout le monde de tricher en photgraphiant son ordi ou son mur.
Si la preuve EST VISUELLEMENT CONFORME, réponds EXACTEMENT : "OUI".
Sinon, réponds "NON" suivi d'une courte phrase piquante de ton cru sur le fait qu'il s'agit d'une tentative de fraude et d'une description sarcastique de ce que contient vraiment l'image.
"""
            if not api_key:
                flash("Clé API Gemini absente. L'Administrateur doit lier le serveur dans .env.", "error")
                return redirect(url_for('challenges'))
                
            response = model.generate_content([prompt_gemini, img])
            text_response = response.text.strip().upper()
            
            if text_response.startswith('OUI'):
                current_user.points += 50
                db.session.commit()
                flash("Preuve infalsifiable VALIDÉE par le serveur vision IA ! +50 pts crédités sur votre Solde ODD3.", "success")
            else:
                flash(f"⚠️ LE CERVEAU IA A REJETÉ VOTRE ACTION : {response.text}", "error")
                
        except Exception as e:
            flash(f"L'IA a rencontré une erreur lors de l'analyse rétinienne de votre photo : {str(e)}", "error")
            
        return redirect(url_for('challenges'))
    return render_template('challenges.html')

@app.route('/community')
@login_required
def community():
    # Classement dynamique basé sur la BDD ! (L'Admin est exclu du hub)
    users = User.query.filter_by(is_admin=False).order_by(User.points.desc()).all()
    return render_template('community.html', users=users)

# ========================================
# DASHBOARD PRINCIPAL
# ========================================
@app.route('/', methods=['GET', 'POST'])
@login_required
def dashboard():
    ai_response = None
    fatigue_level = 5 
    
    if request.method == 'POST':
        fatigue_level = int(request.form.get('fatigue', 5))
        
        # Sauvegarder l'évolution de la fatigue pour les graphiques (Persistance BDD)
        log = FatigueLog(level=fatigue_level, user_id=current_user.id)
        db.session.add(log)
        
        # Astuce : Gagner quelques points pour avoir loggué sa journée
        current_user.points += 10
        db.session.commit()
        
        import json, re
        prompt = f"""
Tu es un médecin IA expert en bien-être physique et mental (ODD 3).
Le patient '{current_user.username}' a un niveau de fatigue de {fatigue_level}/10.

Génère EXACTEMENT un JSON valide (sans markdown, sans texte autour) avec 4 tâches personnalisées pour cette journée.
FORMAT STRICT :
[
  {{
    "icon": "sleep|water|exercise|nutrition|stretch|breathe|walk|meditation",
    "title": "Titre court de la tâche",
    "description": "Description courte (max 12 mots)",
    "duration": "Ex: 20 min",
    "priority": "high|medium|low"
  }}
]
- Si fatigue >= 7 : privilégie repos, sommeil, méditation, hydratation.
- Si fatigue <= 3 : programme cardio, marche, musculation légère.
- Sinon : équilibre entre activité et récupération.
Réponds UNIQUEMENT avec le JSON. Aucun texte avant ou après.
"""
        try:
            if not api_key:
                ai_response = None
                tasks = []
            else:
                response = model.generate_content(prompt)
                raw = response.text.strip()
                # Nettoyer le JSON si Gemini ajoute du markdown
                raw = re.sub(r'```json|```', '', raw).strip()
                tasks = json.loads(raw)
                ai_response = tasks  # On passe la liste
        except Exception as e:
            tasks = []
            ai_response = None
            
    else:
        tasks = []
        
    return render_template('index.html', ai_response=ai_response, tasks=tasks, current_fatigue=fatigue_level)

if __name__ == '__main__':
    app.run(debug=True)
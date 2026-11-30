# E-Learning - Plateforme de Gestion des Cours

Application web e-learning pour la filière Informatique permettant aux étudiants d'accéder facilement à leurs cours, de consulter les supports par niveau (L1, L2, L3) et d'interagir via des commentaires.

## Informations du Projet

- **Dépôt GitHub**: [https://github.com/fortunedjuombessy4-arch/e_learning](https://github.com/fortunedjuombessy4-arch/e_learning)
- **Framework**: Django 4.2.6
- **Base de données**: MySQL
- **Frontend**: HTML5, CSS3, Tailwind CSS, JavaScript, Alpine.js
- **Architecture**: MVT (Model-View-Template)

## Table des Matières

1. [Fonctionnalités](#fonctionnalités)
2. [Prérequis](#prérequis)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Structure du Projet](#structure-du-projet)
6. [Utilisation](#utilisation)
7. [Types d'Utilisateurs](#types-dutilisateurs)
8. [API Endpoints](#api-endpoints)
9. [Déploiement](#déploiement)
10. [Contributeurs](#contributeurs)

---

## Fonctionnalités

### Pour les Étudiants
- Inscription et authentification sécurisée
- Consultation des cours par niveau (L1, L2, L3)
- Affichage détaillé du contenu des cours (titre, description, PDF, vidéo)
- Téléchargement des documents de cours (PDF, DOC, PPT)
- Système de commentaires sur les cours
- Suivi de la progression des cours
- Forum de discussion
- Système de notifications
- Recherche et filtrage des cours

### Pour les Enseignants
- Gestion complète des cours (CRUD)
- Ajout de documents et vidéos aux cours
- Modération des commentaires
- Visualisation des statistiques d'utilisation
- Gestion des inscriptions étudiants

### Pour les Administrateurs
- Gestion complète des utilisateurs (étudiants et enseignants)
- Affectation des cours aux enseignants
- Gestion des catégories de cours
- Statistiques globales de la plateforme
- Surveillance des activités

---

## Prérequis

### Logiciels requis
- Python 3.8 ou supérieur
- MySQL 5.7 ou supérieur
- pip (gestionnaire de paquets Python)
- Git
- WampServer ou XAMPP (pour MySQL en local)

### Connaissances recommandées
- Python/Django
- HTML/CSS/JavaScript
- MySQL
- Git

---

## Installation

### 1. Cloner le dépôt

```bash
git clone git@github.com:fortunedjuombessy4-arch/e_learning.git
cd e_learning
```

### 2. Créer un environnement virtuel

```bash
# Linux/Mac
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 3. Installer les dépendances

```bash
pip install -r requirements.txt
```

Si le fichier `requirements.txt` n'existe pas, installer manuellement :

```bash
pip install django==4.2.6
pip install mysqlclient
pip install Pillow
```

### 4. Créer la base de données MySQL

Connectez-vous à MySQL et créez la base de données :

```sql
CREATE DATABASE `E-Learning` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'elearning_user'@'localhost' IDENTIFIED BY 'votre_mot_de_passe';
GRANT ALL PRIVILEGES ON `E-Learning`.* TO 'elearning_user'@'localhost';
FLUSH PRIVILEGES;
```

### 5. Configurer les paramètres

Modifiez `projet/settings.py` si nécessaire pour adapter la configuration de la base de données :

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'E-Learning',
        'USER': 'root',  # ou 'elearning_user'
        'PASSWORD': '',  # ou 'votre_mot_de_passe'
        'HOST': '127.0.0.1',
        'PORT': '3306',
    }
}
```

### 6. Créer la structure des dossiers

```bash
# Créer les dossiers media et static
mkdir -p media/avatars media/courses/thumbnails media/courses/documents
mkdir -p static/css static/js static/images
```

### 7. Effectuer les migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 8. Créer un superutilisateur

```bash
python manage.py createsuperuser
```

Suivez les instructions pour créer le compte administrateur.

### 9. Créer la structure des templates

```bash
cd templates
mkdir -p auth student teacher admin_panel courses forum errors components
cd ..
```

### 10. Lancer le serveur de développement

```bash
python manage.py runserver
```

Accédez à l'application via : [http://127.0.0.1:8000](http://127.0.0.1:8000)

---

## Configuration

### Variables d'environnement

Pour la production, créez un fichier `.env` à la racine du projet :

```env
SECRET_KEY=votre_clé_secrète_django
DEBUG=False
ALLOWED_HOSTS=votre-domaine.com,www.votre-domaine.com

DB_NAME=E-Learning
DB_USER=elearning_user
DB_PASSWORD=votre_mot_de_passe
DB_HOST=127.0.0.1
DB_PORT=3306

EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=votre-email@gmail.com
EMAIL_HOST_PASSWORD=votre_mot_de_passe_email
```

### Configuration Email

Pour activer l'envoi d'emails (notifications, réinitialisation de mot de passe), modifiez dans `settings.py` :

```python
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'votre-email@gmail.com'
EMAIL_HOST_PASSWORD = 'votre-mot-de-passe-application'
```

---

## Structure du Projet

```
e_learning/
│
├── e_learning/                 # Application principale
│   ├── migrations/            # Migrations de base de données
│   ├── __init__.py
│   ├── admin.py              # Configuration admin Django
│   ├── apps.py
│   ├── forms.py              # Formulaires
│   ├── models.py             # Modèles de données
│   ├── urls.py               # Routes de l'application
│   └── views.py              # Vues/Contrôleurs
│
├── projet/                    # Configuration du projet
│   ├── __init__.py
│   ├── settings.py           # Paramètres Django
│   ├── urls.py               # Routes principales
│   └── wsgi.py
│
├── templates/                 # Templates HTML
│   ├── base.html             # Template de base
│   ├── home.html             # Page d'accueil
│   ├── auth/                 # Templates d'authentification
│   ├── student/              # Templates étudiants
│   ├── teacher/              # Templates enseignants
│   ├── admin_panel/          # Templates administrateur
│   ├── courses/              # Templates cours
│   ├── forum/                # Templates forum
│   ├── errors/               # Pages d'erreur
│   └── components/           # Composants réutilisables
│
├── static/                    # Fichiers statiques
│   ├── css/                  # Feuilles de style
│   ├── js/                   # Scripts JavaScript
│   └── images/               # Images
│
├── media/                     # Fichiers uploadés
│   ├── avatars/              # Photos de profil
│   └── courses/              # Documents et images de cours
│
├── manage.py                  # Script de gestion Django
├── requirements.txt           # Dépendances Python
└── README.md                  # Cette documentation
```

---

## Utilisation

### Accès à l'application

- **Page d'accueil**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Administration Django**: [http://127.0.0.1:8000/django-admin/](http://127.0.0.1:8000/django-admin/)
- **Connexion**: [http://127.0.0.1:8000/login/](http://127.0.0.1:8000/login/)
- **Inscription**: [http://127.0.0.1:8000/register/](http://127.0.0.1:8000/register/)

### Commandes utiles

```bash
# Créer les migrations
python manage.py makemigrations

# Appliquer les migrations
python manage.py migrate

# Créer un superutilisateur
python manage.py createsuperuser

# Collecter les fichiers statiques
python manage.py collectstatic

# Lancer le serveur de développement
python manage.py runserver

# Lancer le serveur sur un port spécifique
python manage.py runserver 8080

# Lancer le serveur accessible depuis le réseau
python manage.py runserver 0.0.0.0:8000

# Créer un dump de la base de données
python manage.py dumpdata > backup.json

# Restaurer depuis un dump
python manage.py loaddata backup.json

# Vider une table spécifique
python manage.py flush

# Shell interactif Django
python manage.py shell
```

---

## Types d'Utilisateurs

### 1. SUPER ADMINISTRATEUR (ADMIN)

**Accès**: Dashboard administrateur via `/admin-panel/`

**Permissions**:
- Gestion complète des utilisateurs (CRUD)
- Création de comptes enseignants et étudiants
- Affectation des cours aux enseignants
- Gestion des catégories
- Accès aux statistiques globales
- Surveillance des activités

**Workflow**:
1. Se connecter avec les identifiants admin
2. Créer des catégories de cours
3. Créer des comptes enseignants
4. Créer des comptes étudiants
5. Assigner des cours aux enseignants
6. Surveiller les statistiques

### 2. ENSEIGNANT (TEACHER)

**Accès**: Dashboard enseignant via `/teacher/dashboard/`

**Permissions**:
- Gestion de ses propres cours (CRUD)
- Ajout de documents (PDF, DOC, PPT)
- Ajout de liens vidéo (YouTube, Vimeo)
- Modération des commentaires
- Visualisation des statistiques de ses cours
- Consultation de la liste des étudiants inscrits

**Workflow**:
1. Se connecter avec le compte enseignant
2. Créer un nouveau cours
3. Ajouter des documents et vidéos
4. Publier le cours
5. Modérer les commentaires
6. Suivre les statistiques

### 3. ÉTUDIANT (STUDENT)

**Accès**: Dashboard étudiant via `/dashboard/`

**Permissions**:
- Consultation des cours de son niveau
- Inscription aux cours
- Téléchargement des documents
- Ajout de commentaires
- Participation au forum
- Suivi de sa progression

**Workflow**:
1. S'inscrire sur la plateforme
2. Parcourir les cours disponibles
3. S'inscrire aux cours souhaités
4. Consulter les supports
5. Télécharger les documents
6. Commenter et participer au forum

---

## API Endpoints

### Endpoints publics

```
GET  /                          # Page d'accueil
GET  /courses/                  # Liste des cours
GET  /courses/<slug>/           # Détails d'un cours
GET  /about/                    # À propos
GET  /contact/                  # Contact
```

### Authentification

```
GET  /register/                 # Formulaire d'inscription
POST /register/                 # Créer un compte
GET  /login/                    # Formulaire de connexion
POST /login/                    # Se connecter
GET  /logout/                   # Se déconnecter
```

### Étudiant (authentification requise)

```
GET  /dashboard/                           # Dashboard étudiant
GET  /my-courses/                          # Mes cours
POST /courses/<id>/enroll/                 # S'inscrire à un cours
POST /courses/<id>/comment/                # Ajouter un commentaire
GET  /documents/<id>/download/             # Télécharger un document
POST /enrollments/<id>/update-progress/    # Mettre à jour la progression
```

### Enseignant (authentification requise)

```
GET  /teacher/dashboard/                    # Dashboard enseignant
GET  /teacher/courses/                      # Liste des cours
GET  /teacher/courses/create/               # Créer un cours
POST /teacher/courses/create/               # Enregistrer un cours
GET  /teacher/courses/<id>/edit/            # Modifier un cours
POST /teacher/courses/<id>/edit/            # Enregistrer les modifications
POST /teacher/courses/<id>/delete/          # Supprimer un cours
POST /teacher/courses/<id>/add-document/    # Ajouter un document
POST /teacher/documents/<id>/delete/        # Supprimer un document
GET  /teacher/comments/                     # Gérer les commentaires
POST /teacher/comments/<id>/toggle/         # Approuver/désapprouver
```

### Administrateur (authentification requise)

```
GET  /admin-panel/                          # Dashboard admin
GET  /admin-panel/statistics/               # Statistiques globales
GET  /admin-panel/users/                    # Liste des utilisateurs
GET  /admin-panel/users/create/             # Créer un utilisateur
POST /admin-panel/users/create/             # Enregistrer l'utilisateur
GET  /admin-panel/users/<id>/edit/          # Modifier un utilisateur
POST /admin-panel/users/<id>/delete/        # Supprimer un utilisateur
GET  /admin-panel/courses/                  # Liste des cours
POST /admin-panel/courses/<id>/assign/      # Assigner un cours
GET  /admin-panel/categories/               # Gestion des catégories
```

### Forum (authentification requise)

```
GET  /forum/                    # Liste des sujets
GET  /forum/create/             # Créer un sujet
POST /forum/create/             # Enregistrer le sujet
GET  /forum/<slug>/             # Détails d'un sujet
POST /forum/<slug>/             # Ajouter une réponse
```

### API AJAX

```
GET  /api/notifications/count/              # Nombre de notifications non lues
GET  /api/courses/search/?q=<query>         # Recherche de cours
GET  /api/courses/<id>/statistics/          # Statistiques d'un cours
```

---

## Déploiement

### Déploiement en Production

#### 1. Préparer le serveur

```bash
# Installer les dépendances système
sudo apt update
sudo apt install python3-pip python3-venv nginx mysql-server
```

#### 2. Configurer MySQL

```bash
sudo mysql_secure_installation
sudo mysql -u root -p

# Dans MySQL
CREATE DATABASE `E-Learning` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'elearning_user'@'localhost' IDENTIFIED BY 'mot_de_passe_fort';
GRANT ALL PRIVILEGES ON `E-Learning`.* TO 'elearning_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

#### 3. Déployer l'application

```bash
cd /var/www/
git clone git@github.com:fortunedjuombessy4-arch/e_learning.git
cd e_learning
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn
```

#### 4. Configurer Django pour la production

Modifier `projet/settings.py` :

```python
DEBUG = False
ALLOWED_HOSTS = ['votre-domaine.com', 'www.votre-domaine.com']
STATIC_ROOT = '/var/www/e_learning/staticfiles/'
MEDIA_ROOT = '/var/www/e_learning/media/'
```

#### 5. Collecter les fichiers statiques

```bash
python manage.py collectstatic --noinput
```

#### 6. Configurer Gunicorn

Créer `/etc/systemd/system/elearning.service` :

```ini
[Unit]
Description=E-Learning Gunicorn daemon
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/e_learning
ExecStart=/var/www/e_learning/venv/bin/gunicorn \
    --workers 3 \
    --bind unix:/var/www/e_learning/elearning.sock \
    projet.wsgi:application

[Install]
WantedBy=multi-user.target
```

#### 7. Configurer Nginx

Créer `/etc/nginx/sites-available/elearning` :

```nginx
server {
    listen 80;
    server_name votre-domaine.com www.votre-domaine.com;

    location = /favicon.ico { access_log off; log_not_found off; }
    
    location /static/ {
        alias /var/www/e_learning/staticfiles/;
    }
    
    location /media/ {
        alias /var/www/e_learning/media/;
    }

    location / {
        include proxy_params;
        proxy_pass http://unix:/var/www/e_learning/elearning.sock;
    }
}
```

#### 8. Activer et démarrer les services

```bash
sudo systemctl start elearning
sudo systemctl enable elearning
sudo ln -s /etc/nginx/sites-available/elearning /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

#### 9. Configurer SSL avec Let's Encrypt

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d votre-domaine.com -d www.votre-domaine.com
```

---

## Base de Données

### Schéma principal

**User** (Utilisateur personnalisé)
- id, username, email, password
- user_type (ADMIN, TEACHER, STUDENT)
- level (L1, L2, L3)
- phone, avatar, bio
- date_of_birth, address

**Course** (Cours)
- id, title, slug, description
- level (L1, L2, L3)
- category, teacher
- thumbnail, video_url
- status (DRAFT, PUBLISHED, ARCHIVED)
- difficulty, duration
- views_count, enrolled_count

**CourseDocument** (Documents)
- id, course, title, file
- file_size, description
- download_count

**Comment** (Commentaires)
- id, course, user, parent
- content, is_approved

**Enrollment** (Inscriptions)
- id, student, course
- progress (0-100)
- completed, enrolled_at

**Category** (Catégories)
- id, name, slug
- description, icon, color

**ForumTopic** (Sujets de forum)
- id, title, slug, content
- author, course
- is_pinned, is_locked
- views_count

**ForumPost** (Messages de forum)
- id, topic, author, content

**Notification** (Notifications)
- id, recipient, notification_type
- title, message, link
- is_read

**UserActivity** (Activités)
- id, user, action, course
- ip_address, timestamp

---

## Tests

### Lancer les tests

```bash
python manage.py test e_learning
```

### Tests unitaires à créer

Créer `e_learning/tests.py` :

```python
from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Course, Category

User = get_user_model()

class CourseTestCase(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(
            username='teacher1',
            password='pass123',
            user_type='TEACHER'
        )
        self.category = Category.objects.create(name='Programmation')
        self.course = Course.objects.create(
            title='Python Basics',
            description='Learn Python',
            level='L1',
            category=self.category,
            teacher=self.teacher
        )
    
    def test_course_creation(self):
        self.assertEqual(self.course.title, 'Python Basics')
        self.assertEqual(self.course.teacher, self.teacher)
```

---

## Contributeurs

- **Fortune Djuombessy** - Développeur principal
- GitHub: [@fortunedjuombessy4-arch](https://github.com/fortunedjuombessy4-arch)

---

## Licence

Ce projet est sous licence MIT. Voir le fichier `LICENSE` pour plus de détails.

---

## Support

Pour toute question ou problème :
- Ouvrir une issue sur GitHub
- Email: support@elearning.com

---

## Changelog

### Version 1.0.0 (2024-11-22)
- Version initiale
- Système d'authentification complet
- Gestion des cours (CRUD)
- Forum de discussion
- Système de notifications
- Dashboard pour les 3 types d'utilisateurs
- Statistiques et analytics


## Compte tests


 Administrateur:
  - Username: admin
  - Password: admin123
  - Type: ADMIN

  Enseignant:
  - Username: enseignant
  - Password: teacher123
  - Type: TEACHER

  Étudiant:
  - Username: etudiant
  - Password: student123
  - Type: STUDENT
---

## TODO / Améliorations futures

- [ ] Système de quiz et évaluations
- [ ] Chat en temps réel entre étudiants
- [ ] Système de badges et certifications
- [ ] Export des cours en PDF
- [ ] Application mobile (React Native)
- [ ] Intégration avec des outils de visioconférence
- [ ] Système de paiement pour cours premium
- [ ] API REST complète
- [ ] Tests unitaires complets
- [ ] Documentation API avec Swagger
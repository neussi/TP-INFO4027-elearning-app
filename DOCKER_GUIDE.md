# Guide Docker - E-Learning

## Prérequis
- Docker installé sur votre machine

## Démarrage Rapide

### 1. Créer le Dockerfile
Créez un fichier nommé `Dockerfile` à la racine du projet (copier le contenu de l'artifact Dockerfile)

### 2. Créer le .dockerignore
Créez un fichier `.dockerignore` à la racine (copier le contenu de l'artifact .dockerignore)

### 3. Construire l'image Docker
```bash
docker build -t elearning-app .
```

### 4. Lancer le conteneur
```bash
docker run -d -p 8000:8000 --name elearning elearning-app
```

### 5. Accéder à l'application
Ouvrez votre navigateur : **http://localhost:8000**

---

## Commandes Essentielles

### Construction
```bash
# Construire l'image
docker build -t elearning-app .

# Reconstruire sans cache
docker build --no-cache -t elearning-app .
```

### Démarrage
```bash
# Démarrer le conteneur
docker run -d -p 8000:8000 --name elearning elearning-app

# Démarrer avec volume pour la base de données
docker run -d -p 8000:8000 -v $(pwd)/db.sqlite3:/app/db.sqlite3 --name elearning elearning-app

# Démarrer avec volumes pour media et static
docker run -d -p 8000:8000 \
  -v $(pwd)/db.sqlite3:/app/db.sqlite3 \
  -v $(pwd)/media:/app/media \
  -v $(pwd)/staticfiles:/app/staticfiles \
  --name elearning elearning-app
```

### Arrêt et Suppression
```bash
# Arrêter le conteneur
docker stop elearning

# Supprimer le conteneur
docker rm elearning

# Arrêter et supprimer en une commande
docker rm -f elearning
```

### Surveillance
```bash
# Voir les logs
docker logs elearning

# Voir les logs en temps réel
docker logs -f elearning

# Voir les conteneurs en cours
docker ps

# Voir tous les conteneurs (y compris arrêtés)
docker ps -a
```

### Accès au Conteneur
```bash
# Accéder au terminal du conteneur
docker exec -it elearning bash

# Exécuter une commande Django
docker exec -it elearning python manage.py createsuperuser

# Accéder au shell Django
docker exec -it elearning python manage.py shell
```

---

## Scénarios d'Utilisation

### Premier Démarrage
```bash
# 1. Construire
docker build -t elearning-app .

# 2. Lancer
docker run -d -p 8000:8000 --name elearning elearning-app

# 3. Créer un superutilisateur
docker exec -it elearning python manage.py createsuperuser

# 4. Ouvrir http://localhost:8000
```

### Redémarrage après Modifications
```bash
# 1. Arrêter et supprimer
docker rm -f elearning

# 2. Reconstruire
docker build -t elearning-app .

# 3. Relancer
docker run -d -p 8000:8000 --name elearning elearning-app
```

### Avec Persistance des Données
```bash
# Démarrage avec volumes
docker run -d -p 8000:8000 \
  -v $(pwd)/db.sqlite3:/app/db.sqlite3 \
  -v $(pwd)/media:/app/media \
  --name elearning elearning-app
```

### Nettoyage Complet
```bash
# Arrêter et supprimer le conteneur
docker rm -f elearning

# Supprimer l'image
docker rmi elearning-app

# Nettoyer tout Docker
docker system prune -a
```

---

## Dépannage

### Erreur : "port is already allocated"
```bash
# Le port 8000 est déjà utilisé
# Solution 1 : Utiliser un autre port
docker run -d -p 8001:8000 --name elearning elearning-app

# Solution 2 : Arrêter le service qui utilise le port 8000
sudo lsof -i :8000
sudo kill -9 [PID]
```

### Erreur : "container name already in use"
```bash
# Un conteneur avec ce nom existe déjà
# Solution : Supprimer l'ancien conteneur
docker rm -f elearning
```

### Le conteneur s'arrête immédiatement
```bash
# Voir les logs d'erreur
docker logs elearning

# Vérifier les erreurs de construction
docker build -t elearning-app .
```

### Vérifier que tout fonctionne
```bash
# Voir si le conteneur tourne
docker ps | grep elearning

# Vérifier les logs
docker logs elearning

# Tester l'accès
curl http://localhost:8000
```

---

## Structure du Projet

```
e_learning/
├── Dockerfile          # Configuration Docker
├── .dockerignore       # Fichiers à exclure
├── requirements.txt    # Dépendances Python
├── manage.py
├── e_learning/
├── projet/
├── templates/
├── static/
├── media/
└── db.sqlite3
```

---

## Commandes pour Créer un Admin

```bash
# Méthode 1 : Interactive
docker exec -it elearning python manage.py createsuperuser

# Méthode 2 : Script automatique
docker exec -it elearning python manage.py shell -c "
from django.contrib.auth import get_user_model;
User = get_user_model();
User.objects.create_superuser('admin@test.com', 'admin123')
"
```

---

## Commande Rapide Tout-en-Un

```bash
# Construction + Lancement + Logs
docker build -t elearning-app . && \
docker run -d -p 8000:8000 --name elearning elearning-app && \
docker logs -f elearning
```

---

## C'est Tout !

Votre application Django est maintenant conteneurisée avec Docker !

**URL de l'application** : http://localhost:8000
**Interface Admin** : http://localhost:8000/admin

---

## Aide Rapide

| Commande | Description |
|----------|-------------|
| `docker build -t elearning-app .` | Construire l'image |
| `docker run -d -p 8000:8000 --name elearning elearning-app` | Démarrer |
| `docker stop elearning` | Arrêter |
| `docker rm elearning` | Supprimer |
| `docker logs -f elearning` | Voir les logs |
| `docker exec -it elearning bash` | Accéder au terminal |

**Bon développement !**
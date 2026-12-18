# Guide Pas à Pas : Refaire le Déploiement Complet de A à Z (`refaire.md`)

Ce guide vous permet de **reproduire seul, étape par étape et sans rien deviner**, l'ensemble du projet **E-Learning UY1** (Architecture Microservices + API REST + Frontend SPA séparé) et tous ses déploiements :
1. **Déploiement en Local** (Monolithe Django + Pile Microservices Docker Compose)
2. **Migration des Données** (`db.sqlite3` $\rightarrow$ PostgreSQL `auth_db`, `course_db`, `community_db`)
3. **Déploiement Hybride** (Calcul Cloud sur Serveur 1 + Base de données distante sur Serveur 2)
4. **Déploiement Distribué Multi-Serveurs** (Load Balancing *Round-Robin* entre Serveur 1 et Serveur 2)
5. **Orchestration Kubernetes (`k3s`) + Reverse Proxy HTTPS + CI/CD GitHub Actions**

---

## 0. Prérequis, Dépôt GitHub et Accès aux Serveurs

### 0.1 Outils nécessaires sur votre machine locale
- `git`, `docker`, `docker compose` (v2+), `rsync`, `curl`, `ssh`

### 0.2 Cloner le dépôt et connaître les branches
Le projet comporte **4 branches** sur GitHub :
- `main` : Code complet, scripts de migration, `docker-compose.*.yml`, manifestes Kubernetes, CI/CD et documentation.
- `deploy/kubernetes` : Interface dédiée au cluster Kubernetes (`https://uy1-learning.npe-techs.com`).
- `deploy/distributed` : Interface dédiée au mode distribué 2 serveurs (`https://uy1-learning-dist.npe-techs.com`).
- `deploy/hybrid` : Interface dédiée au mode hybride (`https://uy1-learning-hybrid.npe-techs.com`).

```bash
git clone https://github.com/neussi/TP-INFO4027-elearning-app.git
cd TP-INFO4027-elearning-app
```

### 0.3 Informations de connexion aux deux serveurs

| Serveur | IP & Port SSH | Utilisateurs disponibles | Rôle dans le TP |
| :--- | :--- | :--- | :--- |
| **Serveur 1 (Dédié 100% au TP)** | `77.216.156.186` (Port `22`) | • `root` (accès total)<br>• `tpinfo4027` / `pwdgroupe6` (`sudo`, `docker`, `kubectl`) | Reverse Proxy Nginx HTTPS, Kubernetes `k3s`, Gateway Distribué, Pile Hybride. |
| **Serveur 2 (Production partagée)** | `167.86.88.92` (Port `48127`) | • `patrice` (via clé SSH `~/.ssh/id_ed25519`)<br>• `tpinfo4027` (shell restreint `rbash`, commandes `tp-status`, `tp-logs`) | Base PostgreSQL distante + Worker distribué isolé sur ports `47811–47813`. |

> **RÈGLE DE SÉCURITÉ CRITIQUE SUR LE SERVEUR 2 (`167.86.88.92`)** :  
> Ce serveur héberge déjà plus de 20 applications en production. **Ne jamais utiliser les ports standards (`80`, `443`, `5432`, `6443`)** et **ne jamais modifier** les autres conteneurs. Tous les services du TP sur ce serveur doivent rester isolés dans `/home/patrice/tp-elearning-worker` sur les ports **`47811`**, **`47812`** et **`47813`**.

#### Commandes pour se connecter aux serveurs
```bash
# Se connecter au Serveur 1 (avec le compte groupe ou root)
ssh tpinfo4027@77.216.156.186        # mot de passe : pwdgroupe6
# ou
ssh root@77.216.156.186

# Se connecter au Serveur 2 (port SSH 48127)
ssh -p 48127 -i ~/.ssh/id_ed25519 patrice@167.86.88.92
# ou avec le compte restreint du groupe (supervision uniquement) :
ssh -o PreferredAuthentications=password -o PubkeyAuthentication=no -p 48127 tpinfo4027@167.86.88.92
```

---

## Étape 1 : Déploiement en Local (Monolithe + Microservices)

### 1.1 Lancer le Monolithe Django initial (Baseline)
Permet de vérifier l'application d'origine avant découpage.
```bash
docker build -t elearning-app .
docker rm -f elearning 2>/dev/null || true
docker run -d -p 8000:8000 \
  -v "$(pwd)/db.sqlite3:/app/db.sqlite3" \
  -v "$(pwd)/media:/app/media" \
  --name elearning elearning-app
```
**Vérification :** Ouvrez `http://localhost:8000` (ou `curl -I http://localhost:8000/`).

### 1.2 Lancer la Pile Microservices complète en Local
Le fichier `docker-compose.local.yml` démarre 7 conteneurs : `postgres` (port `5440`), `redis`, `auth-service` (`8001`), `course-service` (`8002`), `community-service` (`8003`), `frontend` (`80`) et `gateway` (`8080`).
```bash
docker compose -f docker-compose.local.yml up -d --build
docker compose -f docker-compose.local.yml ps
```
**Vérification :**
```bash
curl -s http://localhost:8080/gateway-health
# Attendu : {"status":"healthy","component":"api-gateway"}
```

---

## Étape 2 : Migration des Données (`db.sqlite3` $\rightarrow$ PostgreSQL)

Les données historiques du monolithe (`db.sqlite3`) doivent être ventilées dans les 3 bases PostgreSQL créées automatiquement par `microservices/migration/init-dbs.sql` (`auth_db`, `course_db`, `community_db`).

### 2.1 Exécuter la migration vers le PostgreSQL local
```bash
docker run --rm --network projet_elearning_docker_default \
  -v "$(pwd)/db.sqlite3:/data/db.sqlite3:ro" \
  -v "$(pwd)/microservices/migration:/mig:ro" \
  -e SQLITE_PATH=/data/db.sqlite3 \
  -e AUTH_DB_URL=postgresql://elearning:elearning_secret@postgres:5432/auth_db \
  -e COURSE_DB_URL=postgresql://elearning:elearning_secret@postgres:5432/course_db \
  -e COMMUNITY_DB_URL=postgresql://elearning:elearning_secret@postgres:5432/community_db \
  projet_elearning_docker-auth-service python /mig/migrate_sqlite_to_postgres.py
```

### 2.2 Résultat attendu (Audit 100% intégrité)
Le script affiche la correspondance exacte entre SQLite et PostgreSQL :
- `auth_db.users` : **10 / 10**
- `course_db.categories` : **9 / 9**
- `course_db.courses` : **3 / 3**
- `course_db.course_documents` : **3 / 3**
- `course_db.enrollments` : **4 / 4**
- `community_db.comments` : **1 / 1**
- `community_db.notifications` : **8 / 8**
- `community_db.user_activities` : **77 / 77**

**Vérification sur l'API locale :**
```bash
curl -s http://localhost:8080/api/v1/courses
# Ouvrir http://localhost:8080 dans le navigateur
```

---

## Étape 3 : Préparation des Serveurs pour la Production

### 3.1 Préparer le Serveur 1 (`77.216.156.186`)
Connectez-vous sur le Serveur 1 et installez `docker compose` (v2), `rsync`, `nginx` et `openssl` si ce n'est pas déjà fait :
```bash
ssh root@77.216.156.186
apt-get update && apt-get install -y rsync curl nginx openssl
mkdir -p /usr/local/lib/docker/cli-plugins /opt/elearning-microservices /etc/nginx/ssl
curl -SL https://github.com/docker/compose/releases/download/v2.32.4/docker-compose-linux-x86_64 \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
docker compose version
```

Générer le certificat TLS auto-signé (utilisé entre Cloudflare Full SSL et Nginx) :
```bash
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/nginx/ssl/npe-techs.key \
  -out /etc/nginx/ssl/npe-techs.crt \
  -subj '/CN=*.npe-techs.com'
```

### 3.2 Préparer le Serveur 2 (`167.86.88.92`) — En toute sécurité
Vérifiez les ports libres avant toute action, puis créez le dossier isolé :
```bash
ssh -p 48127 -i ~/.ssh/id_ed25519 patrice@167.86.88.92
ss -tulpn | grep -E "47811|47812|47813"   # Doit être vide !
mkdir -p /home/patrice/tp-elearning-worker
exit
```

### 3.3 Envoyer les fichiers du projet vers les deux serveurs (depuis votre PC local)
```bash
# Vers Serveur 1
rsync -avz microservices docker-compose.distributed.server1.yml docker-compose.local.yml docker-compose.hybrid.yml media db.sqlite3 \
  root@77.216.156.186:/opt/elearning-microservices/

# Vers Serveur 2 (uniquement le nécessaire pour le worker)
rsync -avz -e "ssh -p 48127 -i ~/.ssh/id_ed25519" \
  microservices docker-compose.distributed.server2.yml media db.sqlite3 \
  patrice@167.86.88.92:/home/patrice/tp-elearning-worker/
```

---

## Étape 4 : Déploiement Distribué sur 2 Serveurs (`uy1-learning-dist.npe-techs.com`)

### 4.1 Lancer le Nœud Worker sur le Serveur 2 (`167.86.88.92`)
Ce nœud démarre PostgreSQL (`:47811`), `course-service` Nœud 2 (`:47812`) et `community-service` (`:47813`).
```bash
ssh -p 48127 -i ~/.ssh/id_ed25519 patrice@167.86.88.92
cd /home/patrice/tp-elearning-worker
docker compose -f docker-compose.distributed.server2.yml up -d --build
docker compose -f docker-compose.distributed.server2.yml ps
exit
```

### 4.2 Lancer le Nœud Principal & Load Balancer sur le Serveur 1 (`77.216.156.186`)
*(Optionnel mais recommandé pour avoir l'interface dédiée Distribuée)* : récupérez le frontend de la branche `deploy/distributed` avant de builder :
```bash
# Depuis votre PC local :
git checkout deploy/distributed
rsync -avz microservices/frontend/ root@77.216.156.186:/opt/elearning-microservices/microservices/frontend/
git checkout main
```

Puis sur le Serveur 1 :
```bash
ssh root@77.216.156.186
cd /opt/elearning-microservices
docker compose -f docker-compose.distributed.server1.yml up -d --build
docker compose -f docker-compose.distributed.server1.yml ps
```

### 4.3 Migrer les données vers le PostgreSQL du Serveur 2 (`167.86.88.92:47811`)
Toujours depuis le Serveur 1 :
```bash
cd /opt/elearning-microservices
docker run --rm \
  -v $(pwd)/db.sqlite3:/data/db.sqlite3:ro \
  -v $(pwd)/microservices/migration:/mig:ro \
  -e SQLITE_PATH=/data/db.sqlite3 \
  -e AUTH_DB_URL=postgresql://elearning:elearning_secret@167.86.88.92:47811/auth_db \
  -e COURSE_DB_URL=postgresql://elearning:elearning_secret@167.86.88.92:47811/course_db \
  -e COMMUNITY_DB_URL=postgresql://elearning:elearning_secret@167.86.88.92:47811/community_db \
  elearning-microservices-auth-service python /mig/migrate_sqlite_to_postgres.py
```

Redémarrez `auth-service` et `course-service` sur le Serveur 1 si nécessaire pour qu'ils prennent en compte les tables initialisées :
```bash
docker restart elearning-auth-s1 elearning-course-s1
```

---

## Étape 5 : Déploiement Hybride (`uy1-learning-hybrid.npe-techs.com`)

Le mode hybride exécute toute la couche applicative + Redis sur le **Serveur 1 (`127.0.0.1:8088`)**, tout en pointant vers la base PostgreSQL distante (`167.86.88.92:47811`).

```bash
# Depuis votre PC local (pour utiliser l'interface dédiée Hybride) :
git checkout deploy/hybrid
rsync -avz microservices/frontend/ root@77.216.156.186:/opt/elearning-microservices/microservices/frontend/
git checkout main

# Sur le Serveur 1 :
ssh root@77.216.156.186
cd /opt/elearning-microservices
HYBRID_DB_HOST=167.86.88.92 HYBRID_DB_PORT=47811 \
  docker compose -p elearning-hybrid -f docker-compose.hybrid.yml up -d --build
```

---

## Étape 6 : Orchestration Kubernetes `k3s` (`uy1-learning.npe-techs.com`)

### 6.1 Installer `k3s` sur le Serveur 1 (avec Docker et sans Traefik)
```bash
ssh root@77.216.156.186
curl -sfL https://get.k3s.io | INSTALL_K3S_EXEC='--docker --disable traefik' sh -
kubectl get nodes   # Doit afficher Ready
```

### 6.2 Construire les images Docker locales pour `k3s`
```bash
# Depuis votre PC local (pour utiliser l'interface dédiée Kubernetes) :
git checkout deploy/kubernetes
rsync -avz microservices/frontend/ root@77.216.156.186:/opt/elearning-microservices/microservices/frontend/
git checkout main

# Sur le Serveur 1 :
cd /opt/elearning-microservices
docker build -t elearning-microservices-auth-service:latest ./microservices/auth-service
docker build -t elearning-microservices-course-service:latest ./microservices/course-service
docker build -t elearning-microservices-community-service:latest ./microservices/community-service
docker build -t elearning-microservices-frontend:latest ./microservices/frontend
docker build -t elearning-microservices-gateway:latest ./microservices/gateway
```

### 6.3 Déployer les manifestes Kubernetes et migrer les données
```bash
kubectl apply -f /opt/elearning-microservices/microservices/k8s/
kubectl get pods -n elearning
```
Une fois le Pod `postgres` en état `1/1 Running`, migrez les données dans son `PVC` :
```bash
PG_IP=$(kubectl get svc postgres -n elearning -o jsonpath='{.spec.clusterIP}')
docker run --rm \
  -v /opt/elearning-microservices/db.sqlite3:/data/db.sqlite3:ro \
  -v /opt/elearning-microservices/microservices/migration:/mig:ro \
  -e SQLITE_PATH=/data/db.sqlite3 \
  -e AUTH_DB_URL=postgresql://elearning:elearning_secret@${PG_IP}:5432/auth_db \
  -e COURSE_DB_URL=postgresql://elearning:elearning_secret@${PG_IP}:5432/course_db \
  -e COMMUNITY_DB_URL=postgresql://elearning:elearning_secret@${PG_IP}:5432/community_db \
  elearning-microservices-auth-service python /mig/migrate_sqlite_to_postgres.py

kubectl rollout restart deployment/auth-service deployment/course-service deployment/community-service -n elearning
kubectl get pods -n elearning
```

---

## Étape 7 : Configurer le Reverse Proxy HTTPS Nginx & DNS Cloudflare

### 7.1 Enregistrements DNS (dans Cloudflare)
Créez 3 enregistrements de type `A` pointant vers `77.216.156.186` (Proxy activé, mode SSL **Full**) :
- `uy1-learning.npe-techs.com` $\rightarrow$ `77.216.156.186`
- `uy1-learning-dist.npe-techs.com` $\rightarrow$ `77.216.156.186`
- `uy1-learning-hybrid.npe-techs.com` $\rightarrow$ `77.216.156.186`

### 7.2 Configuration Nginx sur le Serveur 1
Créez le fichier `/etc/nginx/sites-available/elearning.conf` :
```nginx
server {
    listen 80;
    listen 443 ssl;
    server_name uy1-learning.npe-techs.com;
    ssl_certificate /etc/nginx/ssl/npe-techs.crt;
    ssl_certificate_key /etc/nginx/ssl/npe-techs.key;
    client_max_body_size 50M;
    location / {
        proxy_pass http://127.0.0.1:30080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

server {
    listen 80;
    listen 443 ssl;
    server_name uy1-learning-dist.npe-techs.com;
    ssl_certificate /etc/nginx/ssl/npe-techs.crt;
    ssl_certificate_key /etc/nginx/ssl/npe-techs.key;
    client_max_body_size 50M;
    location / {
        proxy_pass http://127.0.0.1:8090;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

server {
    listen 80;
    listen 443 ssl;
    server_name uy1-learning-hybrid.npe-techs.com;
    ssl_certificate /etc/nginx/ssl/npe-techs.crt;
    ssl_certificate_key /etc/nginx/ssl/npe-techs.key;
    client_max_body_size 50M;
    location / {
        proxy_pass http://127.0.0.1:8088;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```
Activez et rechargez Nginx :
```bash
rm -f /etc/nginx/sites-enabled/default
ln -sf /etc/nginx/sites-available/elearning.conf /etc/nginx/sites-enabled/elearning.conf
nginx -t && systemctl enable --now nginx && systemctl reload nginx
```

---

## Étape 8 : Activer le Pipeline CI/CD GitHub Actions

Le workflow `.github/workflows/ci-cd.yml` se déclenche à chaque `git push` sur `main` :
1. **`lint-and-test`** : vérifie les imports FastAPI des 3 microservices.
2. **`build-and-push-images`** : construit et pousse les 5 images Docker vers `ghcr.io`.
3. **`deploy-production`** : déploie par SSH sur le Serveur 1 si vous ajoutez dans GitHub (**Settings $\rightarrow$ Secrets and variables $\rightarrow$ Actions**) :
   - **Secrets** : `SERVER1_HOST` (`77.216.156.186`) et `SSH_PRIVATE_KEY` (votre clé privée SSH).
   - **Variable** : `ENABLE_CD` = `true`.

---

## Étape 9 : Batterie de Vérification Finale

Exécutez ces commandes depuis n'importe quel terminal pour valider que les 3 sites et le Load Balancing fonctionnent :
```bash
# 1. Vérifier les 3 URLs HTTPS
for url in https://uy1-learning.npe-techs.com https://uy1-learning-dist.npe-techs.com https://uy1-learning-hybrid.npe-techs.com; do
  echo "=== $url ==="
  curl -s "$url/gateway-health" && echo ""
  curl -s -o /dev/null -w "HTTP %{http_code}\n" "$url/"
done

# 2. Vérifier l'alternance Round-Robin sur le Distribué (Serveur 1 <-> Serveur 2)
for i in 1 2 3 4; do
  echo -n "Req $i: "
  curl -s -D - -o /dev/null https://uy1-learning-dist.npe-techs.com/api/v1/courses | grep -i "x-node-name" | tr -d '\r'
done
```

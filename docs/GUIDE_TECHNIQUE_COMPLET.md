# Guide Technique Complet — Architecture Microservices, Déploiements & CI/CD

Ce document constitue le **guide technique pas à pas** de tout ce qui a été conçu, configuré, déployé et vérifié sur l'infrastructure réelle du projet **E-Learning UY1** (`TP INFO4027`). Il couvre chaque workflow avec ses diagrammes d'architecture, ses fichiers, ses commandes exactes et ses points de contrôle.

---

## 1. Vue d'ensemble de l'infrastructure et des URLs

| Environnement / Rôle | Hôte / IP | Ports exposés | URL publique / locale |
| :--- | :--- | :--- | :--- |
| **Monolithe initial (Baseline)** | `localhost` | `8000` | `http://localhost:8000` |
| **Microservices Local** | `localhost` | `8080` (Gateway), `5440` (PG) | `http://localhost:8080` |
| **Serveur 1 (Dédié Cloud)** | `77.216.156.186` | `80`, `443` (Nginx), `30080` (K8s), `8090` (Dist), `8088` (Hybrid), `47815` (Redis) | `https://uy1-learning.npe-techs.com`<br>`https://uy1-learning-dist.npe-techs.com`<br>`https://uy1-learning-hybrid.npe-techs.com` |
| **Serveur 2 (Production partagée, isolé)** | `167.86.88.92` | `47811` (PostgreSQL), `47812` (Course Nœud 2), `47813` (Community) | Interne via Gateway du Serveur 1 |

> **Règle de sécurité appliquée sur le Serveur 2 (`167.86.88.92`)** : Ce serveur hébergeant plus de 20 conteneurs en production, un audit réseau (`ss -tulpn` et `docker ps`) a été effectué avant toute intervention. Tous nos conteneurs sont isolés dans `/home/patrice/tp-elearning-worker` sur la plage `47811–47813`, sans toucher aux bases ni aux reverse proxies existants.

---

## 2. Architecture Microservices & Séparation Frontend / Backend

### Diagramme des flux applicatifs

```mermaid
flowchart TD
    Client["Navigateur Client (HTML5 / Tailwind / Alpine.js)"] -->|HTTPS + Bearer JWT| CF["Cloudflare DNS / TLS"]
    CF -->|Proxy HTTPS :443| HostNginx["Nginx Hôte (Serveur 1)"]
    HostNginx -->|uy1-learning-dist| GW["API Gateway Nginx (:8090 / :8080)"]

    GW -->|"/*"| FE["Frontend SPA (Nginx :80)"]
    GW -->|"/api/v1/auth/*, /users/*"| AUTH["auth-service (FastAPI :8001)"]
    GW -->|"/api/v1/courses/*, /categories/*, /documents/*, /enrollments/*"| COURSE["course-service (FastAPI :8002)"]
    GW -->|"/api/v1/comments/*, /forum/*, /notifications/*, /stats/*"| COMM["community-service (FastAPI :8003)"]

    AUTH --> AUTHDB[("auth_db (PostgreSQL 16)")]
    COURSE --> COURSEDB[("course_db (PostgreSQL 16)")]
    COURSE -.->|Cache| REDIS[("Redis 7")]
    COMM --> COMMDB[("community_db (PostgreSQL 16)")]
```

### Workflow d'authentification JWT (stateless)
```mermaid
sequenceDiagram
    participant U as Frontend SPA
    participant G as API Gateway
    participant A as auth-service (:8001)
    participant C as course-service (:8002)

    U->>G: POST /api/v1/auth/login (username, password)
    G->>A: Forward requête
    A->>A: Vérifie hash (pbkdf2_sha256 Django OU bcrypt)
    A-->>U: 200 OK { access_token: JWT (HS256), user }
    U->>U: Stocke JWT dans localStorage
    U->>G: POST /api/v1/courses/10/enroll (Authorization: Bearer JWT)
    G->>C: Forward requête
    C->>C: Décode & valide JWT localement (JWT_SECRET partagé)
    C-->>U: 200 OK { enrollment }
```

---

## 3. Scénario 1 : Déploiement en Local

### Étape 1 : Monolithe Django (Baseline)
```bash
docker build -t elearning-app .
docker run -d -p 8000:8000 \
  -v "$(pwd)/db.sqlite3:/app/db.sqlite3" \
  -v "$(pwd)/media:/app/media" \
  --name elearning elearning-app
```
Vérification : `curl -I http://localhost:8000/` (attendu : `HTTP 200`).

### Étape 2 : Pile Microservices Locale (`docker-compose.local.yml`)
```bash
docker compose -f docker-compose.local.yml up -d --build
docker compose -f docker-compose.local.yml ps
```
Vérification des 7 conteneurs (`postgres` sur `:5440`, `redis`, `auth-service`, `course-service`, `community-service`, `frontend`, `gateway` sur `:8080`) :
```bash
curl -s http://localhost:8080/gateway-health
curl -s http://localhost:8080/api/v1/courses
```

---

## 4. Scénario 2 : Migration des Données (`db.sqlite3` $\rightarrow$ PostgreSQL)

### Diagramme du workflow de migration

```mermaid
flowchart LR
    SQLite[("db.sqlite3 (Monolithe Django)")] -->|Extraction Python| Script["migrate_sqlite_to_postgres.py"]
    Script -->|10 users + hashes PBKDF2| AuthDB[("auth_db.users")]
    Script -->|9 categories, 3 courses, 3 docs, 4 enrollments| CourseDB[("course_db")]
    Script -->|1 comment, 8 notifs, 77 activities| CommDB[("community_db")]
    Script -->|setval + SELECT COUNT| Audit["Vérification 100% Intégrité"]
```

### Commandes pas à pas
1. **Initialisation des 3 bases** : Exécutée automatiquement au démarrage de PostgreSQL via `microservices/migration/init-dbs.sql` (`auth_db`, `course_db`, `community_db`).
2. **Exécution de la migration** (exemple vers le PostgreSQL local sur le réseau Docker) :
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
3. **Résultat attendu** : Correspondance exacte `10/10` (`users`), `9/9` (`categories`), `3/3` (`courses`), `3/3` (`course_documents`), `4/4` (`enrollments`), `1/1` (`comments`), `8/8` (`notifications`), `77/77` (`user_activities`).

---

## 5. Scénario 3 : Déploiement Hybride (`uy1-learning-hybrid.npe-techs.com`)

### Architecture
- **Plan applicatif Cloud (Serveur 1, `127.0.0.1:8088`)** : `gateway`, `frontend`, `auth-service`, `course-service`, `community-service`, `redis`.
- **Plan données distant (`167.86.88.92:47811`)** : Base PostgreSQL souveraine ciblée via `HYBRID_DB_HOST` et `HYBRID_DB_PORT`.

### Commandes de déploiement sur le Serveur 1
```bash
cd /opt/elearning-microservices
HYBRID_DB_HOST=167.86.88.92 HYBRID_DB_PORT=47811 \
  docker compose -p elearning-hybrid -f docker-compose.hybrid.yml up -d --build
```
Vérification :
```bash
curl -s https://uy1-learning-hybrid.npe-techs.com/gateway-health
curl -s -D - https://uy1-learning-hybrid.npe-techs.com/api/v1/courses | grep -i x-node-name
# Attendu : x-node-name: cloud-hybrid-course
```

---

## 6. Scénario 4 : Déploiement Distribué sur 2 Serveurs (`uy1-learning-dist.npe-techs.com`)

### Diagramme de répartition entre Serveur 1 et Serveur 2

```mermaid
flowchart LR
    User["Client HTTPS"] --> Nginx1["Nginx Hôte Serveur 1 (:443)"]
    Nginx1 --> GW1["Gateway Distribué (:8090)"]

    subgraph S1["Serveur 1 : 77.216.156.186"]
        GW1 --> FE1["Frontend SPA"]
        GW1 --> AUTH1["auth-service (:8001)"]
        GW1 -->|50% Round-Robin| C1["course-service Nœud 1 (:8002)"]
        REDIS1[("Redis :47815")]
    end

    subgraph S2["Serveur 2 (Isolé) : 167.86.88.92"]
        C2["course-service Nœud 2 (:47812)"]
        COMM2["community-service (:47813)"]
        PG2[("PostgreSQL 16 (:47811)")]
    end

    GW1 -->|50% Round-Robin| C2
    GW1 --> COMM2
    C1 -.-> PG2
    AUTH1 -.-> PG2
    C2 --> PG2
    COMM2 --> PG2
```

### Étapes de mise en place
1. **Sur le Serveur 2 (`167.86.88.92`)** :
```bash
cd /home/patrice/tp-elearning-worker
docker compose -f docker-compose.distributed.server2.yml up -d --build
docker compose -f docker-compose.distributed.server2.yml ps
```
2. **Sur le Serveur 1 (`77.216.156.186`)** :
```bash
cd /opt/elearning-microservices
docker compose -f docker-compose.distributed.server1.yml up -d --build
```
3. **Vérification du Load Balancing Round-Robin** :
```bash
for i in 1 2 3 4; do
  curl -s -D - -o /dev/null https://uy1-learning-dist.npe-techs.com/api/v1/courses | grep -i x-node-name
done
# Alternance entre srv1-77.216.156.186 et srv2-167.86.88.92
```

---

## 7. Scénario 5 : Orchestration Kubernetes (`k3s`) (`uy1-learning.npe-techs.com`)

### Diagramme du cluster `k3s`

```mermaid
flowchart TD
    Ext["Nginx Hôte (:443)"] --> NP["Service gateway (NodePort :30080)"]
    NP --> GWPod["Pod gateway"]
    GWPod --> FEPods["Deployment frontend (2 réplicas)"]
    GWPod --> AuthPods["Deployment auth-service (2 réplicas)"]
    GWPod --> CoursePods["Deployment course-service (2 réplicas)"]
    GWPod --> CommPods["Deployment community-service (2 réplicas)"]
    AuthPods --> PGSvc["Service postgres (:5432) + PVC 2Gi"]
    CoursePods --> PGSvc
    CoursePods --> RedisSvc["Service redis (:6379)"]
    CommPods --> PGSvc
```

### Commandes pas à pas (Serveur 1)
1. **Installation de `k3s` avec le runtime Docker (sans Traefik pour éviter le conflit sur le port 80)** :
```bash
curl -sfL https://get.k3s.io | INSTALL_K3S_EXEC='--docker --disable traefik' sh -
kubectl get nodes
```
2. **Déploiement des manifestes** :
```bash
kubectl apply -f /opt/elearning-microservices/microservices/k8s/
kubectl get pods -n elearning
```
3. **Migration des données dans le PostgreSQL du cluster** :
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
```

---

## 8. Configuration Reverse Proxy HTTPS (Nginx + Cloudflare)

Sur le Serveur 1 (`/etc/nginx/sites-available/elearning.conf`), Nginx écoute sur `80` et `443 ssl` (certificat `/etc/nginx/ssl/npe-techs.crt` compatible Cloudflare Full SSL) et répartit selon le `server_name` :
- `uy1-learning.npe-techs.com` $\rightarrow$ `http://127.0.0.1:30080` (Kubernetes `k3s`)
- `uy1-learning-dist.npe-techs.com` $\rightarrow$ `http://127.0.0.1:8090` (Distribué 2 serveurs)
- `uy1-learning-hybrid.npe-techs.com` $\rightarrow$ `http://127.0.0.1:8088` (Hybride Cloud+DB)

---

## 9. Pipeline CI/CD GitHub Actions (`.github/workflows/ci-cd.yml`)

```mermaid
flowchart LR
    Push["git push origin main"] --> Lint["Job 1 : lint-and-test (auth, course, community)"]
    Lint --> Build["Job 2 : build-and-push-images (5 images vers ghcr.io)"]
    Build -->|"Si vars.ENABLE_CD == 'true'"| Deploy["Job 3 : deploy-production (SSH Serveur 1)"]
```

- **Job 1 (`lint-and-test`)** : Installe les dépendances de chaque microservice et vérifie l'import FastAPI (`from app.main import app`).
- **Job 2 (`build-and-push-images`)** : Construit les 5 images Docker et les pousse sur `ghcr.io` lors d'un `push` sur `main`.
- **Job 3 (`deploy-production`)** : Déploie automatiquement par SSH sur `77.216.156.186` lorsque la variable de dépôt `ENABLE_CD=true` et les secrets `SERVER1_HOST` / `SSH_PRIVATE_KEY` sont renseignés dans GitHub.

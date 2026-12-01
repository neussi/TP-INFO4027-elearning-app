# Architecture Microservices & Scénarios de Déploiement — Plateforme E-Learning (TP INFO4027)

Ce document décrit l'architecture complète de la plateforme **E-Learning** transformée d'un monolithe Django ([e_learning](file:///home/npe-tech/Projets/projet_elearning_docker/e_learning)) vers une architecture **Microservices + API REST + Frontend SPA séparé**, ainsi que les **5 scénarios de déploiement et de migration** mis en œuvre et validés.

---

## 1. Architecture Microservices & Séparation Frontend / Backend

```
                       [ Navigateur / Utilisateur ]
                                    │
                                    ▼
                 ┌─────────────────────────────────────┐
                 │      API Gateway (Nginx :80/8080)   │
                 └──┬──────────┬──────────┬──────────┬─┘
                    │          │          │          │
       /*           │ /auth    │ /courses │ /forum   │ /media
       ▼            ▼ /users   ▼ /enroll  ▼ /stats   │
┌─────────────┐ ┌────────┐ ┌────────┐ ┌───────────┐  │
│  Frontend   │ │  Auth  │ │ Course │ │ Community │  │
│  SPA (Nginx)│ │Service │ │Service │ │  Service  │  │
│Tailwind+JS  │ │ :8001  │ │ :8002  │ │   :8003   │  │
└─────────────┘ └───┬────┘ └───┬────┘ └─────┬─────┘  │
                    │          │  ▲         │        │
                    ▼          ▼  │ Redis   ▼        │
               ┌─────────┐ ┌─────────┐ ┌──────────┐  │
               │ auth_db │ │course_db│ │community │  │
               │(PG 16)  │ │(PG 16)  │ │_db (PG16)│  │
               └─────────┘ └─────────┘ └──────────┘  │
```

### Composants
| Composant | Technologie | Port | Base de données / Rôle |
| :--- | :--- | :--- | :--- |
| **Frontend SPA** | HTML5, Tailwind CSS, Alpine.js (Nginx) | `80` | Interface découplée consommant uniquement l'API REST via JWT (`localStorage`). |
| **API Gateway** | Nginx Reverse Proxy & Load Balancer | `80` / `8080` | Point d'entrée unique, routage par préfixe `/api/v1/*`, répartition de charge et bascule automatique (*failover*). |
| **auth-service** | FastAPI + SQLAlchemy + JWT | `8001` | Gestion des comptes (`ADMIN`, `TEACHER`, `STUDENT`), authentification JWT, compatibilité avec les empreintes Django `pbkdf2_sha256` et `bcrypt`. |
| **course-service** | FastAPI + SQLAlchemy + Redis | `8002` | Catégories, cours (`L1`, `L2`, `L3`), documents PDF/DOC/PPT, inscriptions et suivi de progression. |
| **community-service** | FastAPI + SQLAlchemy | `8003` | Commentaires sur les cours, forum de discussion, notifications et statistiques globales. |

---

## 2. Scénario 1 : Déploiement en Local

Deux modes sont disponibles en local :
1. **Baseline Monolithique** (`Dockerfile` à la racine) : Django 4.2.6 + SQLite ([db.sqlite3](file:///home/npe-tech/Projets/projet_elearning_docker/db.sqlite3)) sur `http://localhost:8000`.
2. **Pile Microservices Complète** ([docker-compose.local.yml](file:///home/npe-tech/Projets/projet_elearning_docker/docker-compose.local.yml)) : 7 conteneurs (`postgres`, `redis`, `auth-service`, `course-service`, `community-service`, `frontend`, `gateway`) sur `http://localhost:8080`.

```bash
docker compose -f docker-compose.local.yml up -d --build
```

---

## 3. Scénario 2 : Migration des Données (SQLite $\rightarrow$ PostgreSQL)

Le script [migrate_sqlite_to_postgres.py](file:///home/npe-tech/Projets/projet_elearning_docker/microservices/migration/migrate_sqlite_to_postgres.py) extrait les données historiques du monolithe ([db.sqlite3](file:///home/npe-tech/Projets/projet_elearning_docker/db.sqlite3)) et les répartit dans les 3 bases PostgreSQL isolées (`auth_db`, `course_db`, `community_db`), réinitialise les séquences SQL (`setval`) et vérifie l'intégrité ligne par ligne :

| Table cible | Base | Lignes migrées & vérifiées |
| :--- | :--- | :--- |
| `users` | `auth_db` | **10** |
| `categories` | `course_db` | **9** |
| `courses` | `course_db` | **3** |
| `course_documents` | `course_db` | **3** |
| `enrollments` | `course_db` | **4** |
| `comments` | `community_db` | **1** |
| `notifications` | `community_db` | **8** |
| `user_activities` | `community_db` | **77** |

---

## 4. Scénario 3 : Déploiement Hybride (Cloud + On-Premise)

Défini dans [docker-compose.hybrid.yml](file:///home/npe-tech/Projets/projet_elearning_docker/docker-compose.hybrid.yml) :
- **Nœud Cloud (Serveur 1 — `77.216.156.186`)** : Héberge l'API Gateway (`:8088`), le Frontend SPA, les 3 microservices *stateless* et le cache Redis.
- **Nœud On-Premise (Serveur local / établissement)** : Conserve la base de données PostgreSQL souveraine et les fichiers médias, reliés au Cloud via tunnel chiffré (WireGuard/SSH) configuré par la variable `HYBRID_DB_HOST`.

```bash
HYBRID_DB_HOST=10.100.0.2 HYBRID_DB_PORT=5439 docker compose -f docker-compose.hybrid.yml up -d
```

---

## 5. Scénario 4 : Déploiement Distribué sur 2 Serveurs

Répartition réelle entre le **Serveur 1** (`77.216.156.186`, dédié au TP) et le **Serveur 2** (`167.86.88.92`, serveur existant protégé sur des ports isolés `47811–47813` sans impacter les applications en production) :

- **Serveur 1 (`77.216.156.186`)** — [docker-compose.distributed.server1.yml](file:///home/npe-tech/Projets/projet_elearning_docker/docker-compose.distributed.server1.yml) :
  - `gateway` (port `80`) avec [nginx.distributed.conf](file:///home/npe-tech/Projets/projet_elearning_docker/microservices/gateway/nginx.distributed.conf) en *Round-Robin* + *failover*.
  - `frontend`, `auth-service`, `course-service` (Nœud 1), `redis` (port `47815`).
- **Serveur 2 (`167.86.88.92`)** — [docker-compose.distributed.server2.yml](file:///home/npe-tech/Projets/projet_elearning_docker/docker-compose.distributed.server2.yml) :
  - `postgres` (port `47811`), `course-service` (Nœud 2, port `47812`), `community-service` (port `47813`).

### Vérification du Load Balancing (en-tête HTTP `X-Node-Name`)
Les appels successifs sur `http://77.216.156.186/api/v1/courses` alternent automatiquement entre `srv1-77.216.156.186` et `srv2-167.86.88.92`.

---

## 6. Scénario 5 : Orchestration Kubernetes (`k3s`)

Les manifestes sont situés dans [microservices/k8s/](file:///home/npe-tech/Projets/projet_elearning_docker/microservices/k8s) :
- [00-namespace-config.yaml](file:///home/npe-tech/Projets/projet_elearning_docker/microservices/k8s/00-namespace-config.yaml) : Namespace `elearning`, `Secret` (`JWT_SECRET`, identifiants DB) et `ConfigMap` (`init-dbs.sql`).
- [01-databases.yaml](file:///home/npe-tech/Projets/projet_elearning_docker/microservices/k8s/01-databases.yaml) : `PersistentVolumeClaim` (`2Gi`), `Deployment` & `Service` PostgreSQL et Redis.
- [02-microservices.yaml](file:///home/npe-tech/Projets/projet_elearning_docker/microservices/k8s/02-microservices.yaml) : `Deployments` à **2 réplicas** avec `readinessProbe` (`/health`) pour `auth-service`, `course-service` et `community-service`.
- [03-frontend-gateway.yaml](file:///home/npe-tech/Projets/projet_elearning_docker/microservices/k8s/03-frontend-gateway.yaml) : `frontend` (2 réplicas) et `gateway` exposé via `NodePort` `30080`.

```bash
kubectl apply -f microservices/k8s/
kubectl get pods -n elearning
```

---

## 7. Pipeline CI/CD GitHub Actions

Le workflow [.github/workflows/ci-cd.yml](file:///home/npe-tech/Projets/projet_elearning_docker/.github/workflows/ci-cd.yml) automatise à chaque `push` ou `pull_request` sur `main` :
1. **`lint-and-test`** : Validation de la syntaxe et des imports FastAPI sur les 3 microservices.
2. **`build-and-push-images`** : Construction des 5 images Docker et publication sur GitHub Container Registry (`ghcr.io`).
3. **`deploy-production`** : Déploiement automatique via SSH sur le Serveur 1 (`77.216.156.186`) si les secrets `SERVER1_HOST` et `SSH_PRIVATE_KEY` sont configurés dans le dépôt GitHub.

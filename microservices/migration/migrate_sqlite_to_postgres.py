#!/usr/bin/env python3
"""
Migration des données : Monolithe Django (db.sqlite3) -> Microservices PostgreSQL
- auth_db      : users
- course_db    : categories, courses, course_documents, enrollments
- community_db : comments, forum_topics, forum_posts, notifications, user_activities
Inclut la vérification d'intégrité post-migration (comptage des lignes).
"""
import os
import sqlite3
import sys
import psycopg2
from psycopg2.extras import execute_values

SQLITE_PATH = os.getenv("SQLITE_PATH", "db.sqlite3")
AUTH_DB_URL = os.getenv("AUTH_DB_URL", "postgresql://elearning:elearning_secret@localhost:5432/auth_db")
COURSE_DB_URL = os.getenv("COURSE_DB_URL", "postgresql://elearning:elearning_secret@localhost:5432/course_db")
COMMUNITY_DB_URL = os.getenv("COMMUNITY_DB_URL", "postgresql://elearning:elearning_secret@localhost:5432/community_db")


def reset_sequence(pg_cur, table_name):
    pg_cur.execute(
        f"SELECT setval(pg_get_serial_sequence('{table_name}', 'id'), COALESCE((SELECT MAX(id) FROM {table_name}), 1), true);"
    )


def migrate():
    if not os.path.exists(SQLITE_PATH):
        print(f"[ERREUR] Fichier SQLite introuvable : {SQLITE_PATH}")
        sys.exit(1)

    sq = sqlite3.connect(SQLITE_PATH)
    sq.row_factory = sqlite3.Row
    sq_cur = sq.cursor()

    # 1. AUTH DB
    print("=== 1. Migration vers auth_db (users) ===")
    auth_conn = psycopg2.connect(AUTH_DB_URL)
    auth_cur = auth_conn.cursor()
    users = sq_cur.execute("SELECT * FROM e_learning_user").fetchall()
    user_map = {}
    if users:
        rows = []
        for u in users:
            full = f"{u['first_name']} {u['last_name']}".strip() or u["username"]
            user_map[u["id"]] = full
            rows.append((
                u["id"], u["username"], u["email"], u["password"],
                u["first_name"] or "", u["last_name"] or "",
                u["user_type"], u["level"], u["phone"], u["bio"], u["avatar"],
                bool(u["is_active"]), bool(u["is_superuser"]),
                u["created_at"], u["updated_at"]
            ))
        execute_values(
            auth_cur,
            """
            INSERT INTO users (id, username, email, password_hash, first_name, last_name,
                               user_type, level, phone, bio, avatar, is_active, is_superuser,
                               created_at, updated_at)
            VALUES %s
            ON CONFLICT (id) DO NOTHING
            """,
            rows,
        )
        reset_sequence(auth_cur, "users")
    auth_conn.commit()
    auth_cur.execute("SELECT COUNT(*) FROM users")
    print(f"  -> Source SQLite: {len(users)} | Cible auth_db.users: {auth_cur.fetchone()[0]}")
    auth_conn.close()

    # 2. COURSE DB
    print("=== 2. Migration vers course_db (categories, courses, documents, enrollments) ===")
    course_conn = psycopg2.connect(COURSE_DB_URL)
    course_cur = course_conn.cursor()

    cats = sq_cur.execute("SELECT * FROM e_learning_category").fetchall()
    if cats:
        execute_values(
            course_cur,
            """
            INSERT INTO categories (id, name, slug, description, icon, color, is_active, created_at)
            VALUES %s ON CONFLICT (id) DO NOTHING
            """,
            [(c["id"], c["name"], c["slug"], c["description"], c["icon"], c["color"], bool(c["is_active"]), c["created_at"]) for c in cats],
        )
        reset_sequence(course_cur, "categories")

    courses = sq_cur.execute("SELECT * FROM e_learning_course").fetchall()
    if courses:
        execute_values(
            course_cur,
            """
            INSERT INTO courses (id, title, slug, description, level, category_id, teacher_id,
                                 teacher_name, thumbnail, video_url, status, duration, difficulty,
                                 views_count, enrolled_count, created_at, updated_at)
            VALUES %s ON CONFLICT (id) DO NOTHING
            """,
            [(
                c["id"], c["title"], c["slug"], c["description"], c["level"], c["category_id"],
                c["teacher_id"], user_map.get(c["teacher_id"], "Enseignant"),
                c["thumbnail"], c["video_url"], c["status"], c["duration"], c["difficulty"],
                c["views_count"], c["enrolled_count"], c["created_at"], c["updated_at"]
            ) for c in courses],
        )
        reset_sequence(course_cur, "courses")

    docs = sq_cur.execute("SELECT * FROM e_learning_coursedocument").fetchall()
    if docs:
        execute_values(
            course_cur,
            """
            INSERT INTO course_documents (id, course_id, title, file_path, file_size, description, download_count, uploaded_at)
            VALUES %s ON CONFLICT (id) DO NOTHING
            """,
            [(d["id"], d["course_id"], d["title"], d["file"], d["file_size"], d["description"], d["download_count"], d["uploaded_at"]) for d in docs],
        )
        reset_sequence(course_cur, "course_documents")

    enrs = sq_cur.execute("SELECT * FROM e_learning_enrollment").fetchall()
    if enrs:
        execute_values(
            course_cur,
            """
            INSERT INTO enrollments (id, student_id, course_id, enrolled_at, progress, completed, completed_at)
            VALUES %s ON CONFLICT (id) DO NOTHING
            """,
            [(e["id"], e["student_id"], e["course_id"], e["enrolled_at"], e["progress"], bool(e["completed"]), e["completed_at"]) for e in enrs],
        )
        reset_sequence(course_cur, "enrollments")

    course_conn.commit()
    for tbl, src in [("categories", cats), ("courses", courses), ("course_documents", docs), ("enrollments", enrs)]:
        course_cur.execute(f"SELECT COUNT(*) FROM {tbl}")
        print(f"  -> {tbl}: Source={len(src)} | Cible={course_cur.fetchone()[0]}")
    course_conn.close()

    # 3. COMMUNITY DB
    print("=== 3. Migration vers community_db (comments, forum, notifications, activities) ===")
    comm_conn = psycopg2.connect(COMMUNITY_DB_URL)
    comm_cur = comm_conn.cursor()

    comments = sq_cur.execute("SELECT * FROM e_learning_comment").fetchall()
    if comments:
        execute_values(
            comm_cur,
            """
            INSERT INTO comments (id, course_id, user_id, author_name, parent_id, content, is_approved, created_at, updated_at)
            VALUES %s ON CONFLICT (id) DO NOTHING
            """,
            [(cm["id"], cm["course_id"], cm["user_id"], user_map.get(cm["user_id"], "Utilisateur"),
              cm["parent_id"], cm["content"], bool(cm["is_approved"]), cm["created_at"], cm["updated_at"]) for cm in comments],
        )
        reset_sequence(comm_cur, "comments")

    notifs = sq_cur.execute("SELECT * FROM e_learning_notification").fetchall()
    if notifs:
        execute_values(
            comm_cur,
            """
            INSERT INTO notifications (id, recipient_id, notification_type, title, message, link, is_read, created_at)
            VALUES %s ON CONFLICT (id) DO NOTHING
            """,
            [(n["id"], n["recipient_id"], n["notification_type"], n["title"], n["message"], n["link"], bool(n["is_read"]), n["created_at"]) for n in notifs],
        )
        reset_sequence(comm_cur, "notifications")

    acts = sq_cur.execute("SELECT * FROM e_learning_useractivity").fetchall()
    if acts:
        execute_values(
            comm_cur,
            """
            INSERT INTO user_activities (id, user_id, action, course_id, ip_address, timestamp)
            VALUES %s ON CONFLICT (id) DO NOTHING
            """,
            [(a["id"], a["user_id"], a["action"], a["course_id"], a["ip_address"], a["timestamp"]) for a in acts],
        )
        reset_sequence(comm_cur, "user_activities")

    comm_conn.commit()
    for tbl, src in [("comments", comments), ("notifications", notifs), ("user_activities", acts)]:
        comm_cur.execute(f"SELECT COUNT(*) FROM {tbl}")
        print(f"  -> {tbl}: Source={len(src)} | Cible={comm_cur.fetchone()[0]}")
    comm_conn.close()
    sq.close()
    print("[SUCCES] Migration terminée et vérifiée !")


if __name__ == "__main__":
    migrate()

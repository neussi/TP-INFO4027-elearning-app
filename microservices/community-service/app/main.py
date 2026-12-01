import os
import re
from typing import List
from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, joinedload

from .database import Base, engine, get_db
from .models import Comment, ForumPost, ForumTopic, Notification, UserActivity
from .schemas import (
    CommentCreate,
    CommentOut,
    ForumPostCreate,
    ForumPostOut,
    ForumTopicCreate,
    ForumTopicOut,
    NotificationOut,
)
from .security import TokenUser, get_current_user, require_teacher_or_admin

Base.metadata.create_all(bind=engine)

NODE_NAME = os.getenv("NODE_NAME", "community-node-1")

app = FastAPI(
    title="E-Learning Community Microservice (Comments, Forum, Notifications)",
    version="1.0.0",
    docs_url="/api/v1/community/docs",
    openapi_url="/api/v1/community/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[-\s]+", "-", text)


@app.middleware("http")
async def add_node_header(request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Service"] = "community-service"
    response.headers["X-Node-Name"] = NODE_NAME
    return response


@app.get("/health")
def health():
    return {"status": "healthy", "service": "community-service", "node": NODE_NAME}


# ==================== COMMENTS ====================
@app.get("/api/v1/comments/course/{course_id}", response_model=List[CommentOut])
def list_course_comments(course_id: int, db: Session = Depends(get_db)):
    return (
        db.query(Comment)
        .filter(Comment.course_id == course_id, Comment.is_approved == True)
        .order_by(Comment.created_at.desc())
        .all()
    )


@app.post("/api/v1/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def create_comment(
    payload: CommentCreate,
    current_user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    comment = Comment(
        course_id=payload.course_id,
        user_id=current_user.id,
        author_name=current_user.full_name or current_user.username,
        parent_id=payload.parent_id,
        content=payload.content,
    )
    db.add(comment)
    db.add(UserActivity(user_id=current_user.id, action="COMMENT", course_id=payload.course_id))
    db.commit()
    db.refresh(comment)
    return comment


@app.patch("/api/v1/comments/{comment_id}/toggle", response_model=CommentOut)
def toggle_comment(
    comment_id: int,
    _: TokenUser = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
):
    comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Commentaire introuvable")
    comment.is_approved = not comment.is_approved
    db.commit()
    db.refresh(comment)
    return comment


# ==================== FORUM ====================
@app.get("/api/v1/forum/topics", response_model=List[ForumTopicOut])
def list_topics(db: Session = Depends(get_db)):
    return (
        db.query(ForumTopic)
        .options(joinedload(ForumTopic.posts))
        .order_by(ForumTopic.is_pinned.desc(), ForumTopic.updated_at.desc())
        .all()
    )


@app.post("/api/v1/forum/topics", response_model=ForumTopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(
    payload: ForumTopicCreate,
    current_user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    base_slug = slugify(payload.title)
    slug = base_slug
    idx = 1
    while db.query(ForumTopic).filter(ForumTopic.slug == slug).first():
        slug = f"{base_slug}-{idx}"
        idx += 1
    topic = ForumTopic(
        title=payload.title,
        slug=slug,
        content=payload.content,
        author_id=current_user.id,
        author_name=current_user.full_name or current_user.username,
        course_id=payload.course_id,
    )
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return topic


@app.get("/api/v1/forum/topics/{topic_ref}", response_model=ForumTopicOut)
def get_topic(topic_ref: str, db: Session = Depends(get_db)):
    query = db.query(ForumTopic).options(joinedload(ForumTopic.posts))
    topic = query.filter(ForumTopic.id == int(topic_ref)).first() if topic_ref.isdigit() else query.filter(ForumTopic.slug == topic_ref).first()
    if not topic:
        raise HTTPException(status_code=404, detail="Sujet introuvable")
    topic.views_count += 1
    db.commit()
    db.refresh(topic)
    return topic


@app.post("/api/v1/forum/topics/{topic_id}/posts", response_model=ForumPostOut, status_code=status.HTTP_201_CREATED)
def create_post(
    topic_id: int,
    payload: ForumPostCreate,
    current_user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    topic = db.query(ForumTopic).filter(ForumTopic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=404, detail="Sujet introuvable")
    if topic.is_locked:
        raise HTTPException(status_code=403, detail="Ce sujet est verrouillé")
    post = ForumPost(
        topic_id=topic_id,
        author_id=current_user.id,
        author_name=current_user.full_name or current_user.username,
        content=payload.content,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


# ==================== NOTIFICATIONS ====================
@app.get("/api/v1/notifications", response_model=List[NotificationOut])
def list_notifications(current_user: TokenUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(Notification)
        .filter(Notification.recipient_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(30)
        .all()
    )


@app.get("/api/v1/notifications/unread-count")
def unread_count(current_user: TokenUser = Depends(get_current_user), db: Session = Depends(get_db)):
    count = (
        db.query(Notification)
        .filter(Notification.recipient_id == current_user.id, Notification.is_read == False)
        .count()
    )
    return {"unread_count": count}


@app.patch("/api/v1/notifications/{notif_id}/read", response_model=NotificationOut)
def mark_read(
    notif_id: int,
    current_user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = db.query(Notification).filter(
        Notification.id == notif_id,
        Notification.recipient_id == current_user.id,
    ).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification introuvable")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif


# ==================== STATS ====================
@app.get("/api/v1/stats/overview")
def stats_overview(db: Session = Depends(get_db)):
    return {
        "total_comments": db.query(Comment).count(),
        "total_forum_topics": db.query(ForumTopic).count(),
        "total_forum_posts": db.query(ForumPost).count(),
        "total_notifications": db.query(Notification).count(),
        "total_activities": db.query(UserActivity).count(),
    }

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class CommentCreate(BaseModel):
    course_id: int
    content: str = Field(..., min_length=1, max_length=2000)
    parent_id: Optional[int] = None


class CommentOut(BaseModel):
    id: int
    course_id: int
    user_id: int
    author_name: str
    parent_id: Optional[int] = None
    content: str
    is_approved: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ForumPostCreate(BaseModel):
    content: str = Field(..., min_length=1)


class ForumPostOut(BaseModel):
    id: int
    topic_id: int
    author_id: int
    author_name: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class ForumTopicCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    content: str = Field(..., min_length=3)
    course_id: Optional[int] = None


class ForumTopicOut(BaseModel):
    id: int
    title: str
    slug: str
    content: str
    author_id: int
    author_name: str
    course_id: Optional[int] = None
    is_pinned: bool
    is_locked: bool
    views_count: int
    created_at: datetime
    posts: List[ForumPostOut] = []

    class Config:
        from_attributes = True


class NotificationOut(BaseModel):
    id: int
    recipient_id: int
    notification_type: str
    title: str
    message: str
    link: Optional[str] = None
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True

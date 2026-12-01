from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class CategoryBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    icon: Optional[str] = "book"
    color: str = "#3B82F6"
    is_active: bool = True


class CategoryOut(CategoryBase):
    id: int
    slug: str
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentOut(BaseModel):
    id: int
    course_id: int
    title: str
    file_path: str
    file_size: Optional[int] = None
    description: Optional[str] = None
    download_count: int
    uploaded_at: datetime

    class Config:
        from_attributes = True


class CourseCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str
    level: str = Field(..., pattern="^(L1|L2|L3)$")
    category_id: Optional[int] = None
    video_url: Optional[str] = None
    status: str = "PUBLISHED"
    duration: Optional[int] = None
    difficulty: str = "BEGINNER"


class CourseUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    level: Optional[str] = None
    category_id: Optional[int] = None
    video_url: Optional[str] = None
    status: Optional[str] = None
    duration: Optional[int] = None
    difficulty: Optional[str] = None


class CourseOut(BaseModel):
    id: int
    title: str
    slug: str
    description: str
    level: str
    category_id: Optional[int] = None
    category: Optional[CategoryOut] = None
    teacher_id: int
    teacher_name: str
    thumbnail: Optional[str] = None
    video_url: Optional[str] = None
    status: str
    duration: Optional[int] = None
    difficulty: str
    views_count: int
    enrolled_count: int
    created_at: datetime
    updated_at: datetime
    documents: List[DocumentOut] = []

    class Config:
        from_attributes = True


class EnrollmentOut(BaseModel):
    id: int
    student_id: int
    course_id: int
    enrolled_at: datetime
    progress: int
    completed: bool
    completed_at: Optional[datetime] = None
    course: Optional[CourseOut] = None

    class Config:
        from_attributes = True


class ProgressUpdate(BaseModel):
    progress: int = Field(..., ge=0, le=100)

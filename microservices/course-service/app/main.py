import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from .database import Base, engine, get_db
from .models import Category, Course, CourseDocument, Enrollment
from .schemas import CategoryBase, CategoryOut, CourseCreate, CourseOut, CourseUpdate, DocumentOut, EnrollmentOut, ProgressUpdate
from .security import TokenUser, get_current_user, get_optional_user, require_admin, require_teacher_or_admin

Base.metadata.create_all(bind=engine)

NODE_NAME = os.getenv("NODE_NAME", "course-node-1")
MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", "/app/media"))
REDIS_URL = os.getenv("REDIS_URL", "")

redis_client = None
if REDIS_URL:
    try:
        import redis
        redis_client = redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=1)
    except Exception:
        redis_client = None

app = FastAPI(
    title="E-Learning Courses & Enrollments Microservice",
    version="1.0.0",
    docs_url="/api/v1/courses/docs",
    openapi_url="/api/v1/courses/openapi.json",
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


def invalidate_course_cache():
    if redis_client:
        try:
            for key in redis_client.scan_iter("courses:*"):
                redis_client.delete(key)
        except Exception:
            pass


@app.middleware("http")
async def add_node_header(request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Service"] = "course-service"
    response.headers["X-Node-Name"] = NODE_NAME
    return response


@app.get("/health")
def health():
    return {"status": "healthy", "service": "course-service", "node": NODE_NAME}


# ==================== CATEGORIES ====================
@app.get("/api/v1/categories", response_model=List[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.query(Category).filter(Category.is_active == True).order_by(Category.name).all()


@app.post("/api/v1/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryBase, _: TokenUser = Depends(require_admin), db: Session = Depends(get_db)):
    slug = slugify(payload.name)
    if db.query(Category).filter(or_(Category.name == payload.name, Category.slug == slug)).first():
        raise HTTPException(status_code=400, detail="Catégorie déjà existante")
    cat = Category(**payload.model_dump(), slug=slug)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@app.delete("/api/v1/categories/{cat_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(cat_id: int, _: TokenUser = Depends(require_admin), db: Session = Depends(get_db)):
    cat = db.query(Category).filter(Category.id == cat_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Catégorie introuvable")
    db.delete(cat)
    db.commit()
    return None


# ==================== COURSES ====================
@app.get("/api/v1/courses", response_model=List[CourseOut])
def list_courses(
    level: Optional[str] = Query(None),
    category_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query("PUBLISHED", alias="status"),
    search: Optional[str] = Query(None),
    teacher_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(Course).options(joinedload(Course.category), joinedload(Course.documents))
    if status_filter and status_filter != "ALL":
        query = query.filter(Course.status == status_filter)
    if level:
        query = query.filter(Course.level == level)
    if category_id:
        query = query.filter(Course.category_id == category_id)
    if teacher_id:
        query = query.filter(Course.teacher_id == teacher_id)
    if search:
        like = f"%{search}%"
        query = query.filter(or_(Course.title.ilike(like), Course.description.ilike(like)))
    return query.order_by(Course.created_at.desc()).all()


@app.get("/api/v1/courses/{course_ref}", response_model=CourseOut)
def get_course(course_ref: str, db: Session = Depends(get_db)):
    query = db.query(Course).options(joinedload(Course.category), joinedload(Course.documents))
    if course_ref.isdigit():
        course = query.filter(Course.id == int(course_ref)).first()
    else:
        course = query.filter(Course.slug == course_ref).first()
    if not course:
        raise HTTPException(status_code=404, detail="Cours introuvable")
    course.views_count += 1
    db.commit()
    db.refresh(course)
    return course


@app.post("/api/v1/courses", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CourseCreate,
    current_user: TokenUser = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
):
    base_slug = slugify(payload.title)
    slug = base_slug
    idx = 1
    while db.query(Course).filter(Course.slug == slug).first():
        slug = f"{base_slug}-{idx}"
        idx += 1

    course = Course(
        **payload.model_dump(),
        slug=slug,
        teacher_id=current_user.id,
        teacher_name=current_user.full_name or current_user.username,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    invalidate_course_cache()
    return course


@app.put("/api/v1/courses/{course_id}", response_model=CourseOut)
def update_course(
    course_id: int,
    payload: CourseUpdate,
    current_user: TokenUser = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Cours introuvable")
    if current_user.user_type != "ADMIN" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Non autorisé à modifier ce cours")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(course, field, value)
    db.commit()
    db.refresh(course)
    invalidate_course_cache()
    return course


@app.delete("/api/v1/courses/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(
    course_id: int,
    current_user: TokenUser = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Cours introuvable")
    if current_user.user_type != "ADMIN" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Non autorisé")
    db.delete(course)
    db.commit()
    invalidate_course_cache()
    return None


# ==================== DOCUMENTS ====================
@app.post("/api/v1/courses/{course_id}/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
def upload_document(
    course_id: int,
    title: str = Form(...),
    description: Optional[str] = Form(None),
    file: UploadFile = File(...),
    current_user: TokenUser = Depends(require_teacher_or_admin),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Cours introuvable")
    if current_user.user_type != "ADMIN" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Non autorisé")

    ext = Path(file.filename).suffix.lower()
    if ext not in {".pdf", ".doc", ".docx", ".ppt", ".pptx"}:
        raise HTTPException(status_code=400, detail="Extension non autorisée (pdf, doc, docx, ppt, pptx)")

    docs_dir = MEDIA_ROOT / "courses" / "documents"
    docs_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{course_id}_{int(datetime.utcnow().timestamp())}_{Path(file.filename).name}"
    dest = docs_dir / safe_name
    with dest.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    doc = CourseDocument(
        course_id=course_id,
        title=title,
        file_path=f"courses/documents/{safe_name}",
        file_size=dest.stat().st_size,
        description=description,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@app.get("/api/v1/documents/{doc_id}/download")
def download_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(CourseDocument).filter(CourseDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document introuvable")
    full_path = MEDIA_ROOT / doc.file_path
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="Fichier physique introuvable sur le stockage")
    doc.download_count += 1
    db.commit()
    return FileResponse(path=str(full_path), filename=full_path.name)


# ==================== ENROLLMENTS ====================
@app.post("/api/v1/courses/{course_id}/enroll", response_model=EnrollmentOut)
def enroll_in_course(
    course_id: int,
    current_user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Cours introuvable")

    existing = db.query(Enrollment).filter(
        Enrollment.student_id == current_user.id,
        Enrollment.course_id == course_id,
    ).first()
    if existing:
        return existing

    enrollment = Enrollment(student_id=current_user.id, course_id=course_id, progress=0)
    db.add(enrollment)
    course.enrolled_count += 1
    db.commit()
    db.refresh(enrollment)
    return enrollment


@app.get("/api/v1/enrollments/my", response_model=List[EnrollmentOut])
def my_enrollments(current_user: TokenUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(Enrollment)
        .options(joinedload(Enrollment.course).joinedload(Course.category))
        .filter(Enrollment.student_id == current_user.id)
        .order_by(Enrollment.enrolled_at.desc())
        .all()
    )


@app.patch("/api/v1/enrollments/{enrollment_id}/progress", response_model=EnrollmentOut)
def update_progress(
    enrollment_id: int,
    payload: ProgressUpdate,
    current_user: TokenUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    enrollment = db.query(Enrollment).filter(
        Enrollment.id == enrollment_id,
        Enrollment.student_id == current_user.id,
    ).first()
    if not enrollment:
        raise HTTPException(status_code=404, detail="Inscription introuvable")
    enrollment.progress = payload.progress
    if payload.progress >= 100:
        enrollment.completed = True
        enrollment.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(enrollment)
    return enrollment


@app.get("/api/v1/courses/stats/summary")
def courses_stats(db: Session = Depends(get_db)):
    return {
        "total_courses": db.query(Course).count(),
        "published_courses": db.query(Course).filter(Course.status == "PUBLISHED").count(),
        "total_categories": db.query(Category).count(),
        "total_documents": db.query(CourseDocument).count(),
        "total_enrollments": db.query(Enrollment).count(),
    }

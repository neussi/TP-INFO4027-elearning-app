from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(150), unique=True, index=True, nullable=False)
    email = Column(String(254), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    first_name = Column(String(150), default="")
    last_name = Column(String(150), default="")
    user_type = Column(String(10), default="STUDENT", nullable=False)  # ADMIN, TEACHER, STUDENT
    level = Column(String(2), nullable=True)  # L1, L2, L3
    phone = Column(String(20), nullable=True)
    bio = Column(Text, nullable=True)
    avatar = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

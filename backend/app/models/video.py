from sqlalchemy import Column, Integer, String, ForeignKey, Text, Float
from sqlalchemy.orm import relationship
from app.db.base_class import Base
from datetime import datetime, timezone, timedelta
from sqlalchemy.types import DateTime
from uuid import uuid4

def get_vn_now():
    return datetime.now(timezone(timedelta(hours=7)))
def get_id():
    return str(uuid4())
class Video(Base):
    __tablename__ = "videos"
    
    id = Column(String, primary_key=True, index=True, default=get_id)
    name = Column(String, index=False, nullable=True)
    title = Column(String, index=False, nullable=True)
    description = Column(Text, index=False, nullable=True)
    url = Column(String, index=False, nullable=False)
    thumbnail_url = Column(String, index=False, nullable=True)
    duration = Column(Float, index=False, nullable=True, comment="Thời lượng video tính bằng giây")
    created_at = Column(DateTime, default=get_vn_now)
    updated_at = Column(DateTime, default=get_vn_now, onupdate=get_vn_now)    
    # Relationships
    pauses = relationship("Pause", back_populates="video", cascade="all, delete-orphan")

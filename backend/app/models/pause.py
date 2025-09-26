from sqlalchemy import Column, Integer, String, ForeignKey, Float, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy import CheckConstraint
from app.db.base_class import Base
from datetime import datetime, timezone, timedelta
from sqlalchemy.types import DateTime
from uuid import uuid4

def get_vn_now():
    return datetime.now(timezone(timedelta(hours=7)))
def get_id():
    return str(uuid4())
class Pause(Base):
    __tablename__ = "pauses"
    
    id = Column(String, primary_key=True, index=True, default=get_id)
    video_id = Column(Integer, ForeignKey("videos.id"), index=True, nullable=False)
    pause_time_formatted = Column(String(20), index=False, nullable=True, comment="Thời điểm dừng định dạng MM:SS")
    created_at = Column(DateTime, default=get_vn_now)
    updated_at = Column(DateTime, default=get_vn_now, onupdate=get_vn_now)
    # Relationships
    video = relationship("Video", back_populates="pauses")
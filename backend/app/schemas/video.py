from pydantic import BaseModel, Field
from typing import List,Optional
from datetime import datetime
class PauseCreate(BaseModel):
    pause_time_formatted: str =""
class PauseResponse(BaseModel):
    id: str
    pause_time_formatted: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
class VideoResponse(BaseModel):
    id: str
    name: Optional[str]=None
    title: Optional[str]=None
    description: Optional[str]=None 
    duration: Optional[float]=None
    url: Optional[str]=None
    thumbnail_url: Optional[str]=None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    pauses: Optional[List[PauseResponse]]=None
class VideoListResponse(BaseModel):
    videos: List[VideoResponse]= None
class GetVideoByIdRequest(BaseModel):
    video_id: str
class UpdateVideoRequest(BaseModel):
    title: Optional[str]=None
    description: Optional[str]=None
    name: Optional[str]=None
    pauses: Optional[List[PauseCreate]]=None    

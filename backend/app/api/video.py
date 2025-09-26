from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List
import json

from app.db.session import get_db
from app.services.video import VideoService
from app.schemas.video import PauseCreate, VideoResponse, VideoListResponse, PauseResponse, UpdateVideoRequest
from app.models.pause import Pause

router = APIRouter()

# filename is string or none
@router.post("/upload", response_model=VideoResponse)
async def upload_glb_file(
    file: UploadFile = File(..., description="File .glb cần upload"),
    thumbnail: UploadFile = File(..., description="File thumbnail cần upload"),
    title: str = Form(None),
    description: str = Form(None),
    pauses: str = Form(None),  # json string
    db: Session = Depends(get_db)
):
    """
    Upload file .glb với các điểm pause
    """
    try:
        # Kiểm tra file extension
        if not file.filename.lower().endswith('.glb'):
            raise HTTPException(
                status_code=400, 
                detail="Chỉ chấp nhận file .glb"
            )
        
        # Kiểm tra kích thước file (giới hạn 100MB)
        file_content = await file.read()
        if len(file_content) > 100 * 1024 * 1024:  # 100MB
            raise HTTPException(
                status_code=400,
                detail="File quá lớn. Kích thước tối đa là 100MB"
            )
        
        # Reset file pointer để đọc lại
        await file.seek(0)
        
        video_service = VideoService()
        video = video_service.upload_glb_file(
            file=file,
            thumbnail=thumbnail,
            title=title,
            description=description,
            pauses=pauses,
            db_session=db
        )
        
        pauses_list = db.query(Pause).filter(Pause.video_id == video.id).all()
        pauses_response = []
        if pauses_list:
            pauses_response = [PauseResponse(
                id=str(pause.id),
                pause_time_formatted=pause.pause_time_formatted,
                created_at=pause.created_at,
                updated_at=pause.updated_at
            ) for pause in pauses_list]
        
        return VideoResponse(
            id=str(video.id),
            name=video.name,
            title=video.title,
            description=video.description or "",
            url=video.url or "",
            thumbnail_url=video.thumbnail_url or "",
            duration=video.duration or 0.0,
            created_at=video.created_at,
            updated_at=video.updated_at,
            pauses=pauses_response
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi server: {str(e)}"
        )

@router.get("/list", response_model=VideoListResponse)
async def get_video_list(
    db: Session = Depends(get_db),
):
    """
    Lấy danh sách tất cả video
    """
    try:
        video_service = VideoService()
        return video_service.get_video_list(db)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi server: {str(e)}"
        )

@router.get("/{video_id}", response_model=VideoResponse)
async def get_video_by_id(
    video_id: str,
    db: Session = Depends(get_db)
):
    """
    Lấy thông tin video theo ID
    """
    try:
        if not video_id:
            raise HTTPException(
                status_code=400,
                detail="Video ID is required"
            )
        video_service = VideoService()
        return video_service.get_video_by_id(db, video_id)
    except Exception as e:
        if "Video not found" in str(e):
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy video"
            )
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi server: {str(e)}"
        )

@router.get("/{video_id}/download")
async def download_video(
    video_id: str,
    db: Session = Depends(get_db)
):
    """
    Download file .glb
    """
    try:
        video_service = VideoService()
        return video_service.download_video(db, video_id)
    except Exception as e:
        if "Video not found" in str(e):
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy video"
            )
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi server: {str(e)}"
        )
@router.delete("/{video_id}")
async def delete_video(
    video_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete video
    """
    try:
        video_service = VideoService()
        return video_service.delete_video(db, video_id) 
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi server: {str(e)}"
        )
@router.put("/update/{video_id}")
async def update_video(
    video_id: str ,
    request: UpdateVideoRequest,
    db: Session = Depends(get_db)
):
    try:
        if not video_id:
            raise HTTPException(
                status_code=400,
                detail="Video ID is required"
            )
        if not request:
            raise HTTPException(
                status_code=400,
                detail="Request is required"
            )   
        video_service = VideoService()
        return video_service.update_video(db, video_id, request)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi server: {str(e)}"
        )
@router.get("/{video_id}/thumbnail")
async def get_thumbnail_content(
    video_id: str,
    db: Session = Depends(get_db)
):
    """
    Get thumbnail content
    """
    try:
        video_service = VideoService()
        return video_service.download_thumbnail(db, video_id)    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi server: {str(e)}"
        )
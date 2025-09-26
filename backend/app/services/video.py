import os
import json
import tempfile
from typing import List, Optional
from app.core.minio_services import delete_file
from fastapi import UploadFile
from fastapi.responses import StreamingResponse
try:
    from pygltflib import GLTF2
    GLTF_AVAILABLE = True
except ImportError:
    GLTF_AVAILABLE = False
    print("Warning: pygltflib not available. GLB duration extraction will be disabled.")

from app.core.minio_services import get_file_content, upload_file, get_file_url, init_minio_bucket
from app.models.video import Video
from app.models.pause import Pause
from app.schemas.video import PauseCreate
from app.core.config import settings
from uuid import uuid4
from app.schemas.video import VideoResponse, VideoListResponse, PauseResponse, UpdateVideoRequest
from sqlalchemy.orm import Session
def get_glb_duration(file_path: str) -> float:
    """Tính thời lượng lớn nhất từ animations trong file .glb"""
    if not GLTF_AVAILABLE:
        return 0.0
    
    try:
        if not GLTF_AVAILABLE:
          raise Exception("GLTF_AVAILABLE is not True") 
        gltf = GLTF2().load(file_path)
        max_time = 0.0
        for anim in gltf.animations or []:
            for channel in anim.channels:
                sampler = anim.samplers[channel.sampler]
                if sampler.input:
                    accessor = gltf.accessors[sampler.input]
                    if accessor.max:
                        max_time = max(max_time, accessor.max[0])
        return max_time
    except Exception as e:
        raise Exception(f"Error getting GLB duration: {e}")

def convert_format_time(time_formatted: str) -> float:
    """
    Convert formatted time (HH:MM:SS or MM:SS) to seconds (float).
    """
    try:
        parts = time_formatted.split(":")
        parts = [float(p) for p in parts]

        if len(parts) == 3:  # HH:MM:SS
            hours, minutes, seconds = parts
            return hours * 3600 + minutes * 60 + seconds
        elif len(parts) == 2:  # MM:SS
            minutes, seconds = parts
            return minutes * 60 + seconds
        elif len(parts) == 1:  # SS
            return parts[0]
        else:
            raise ValueError(f"Invalid time format: {time_formatted}")
    except Exception as e:
        raise ValueError(f"Invalid time format: {e}")

def parse_pauses(pauses: Optional[str]) -> List[PauseCreate]:
    """Parse JSON string thành list PauseCreate"""
    if pauses is None:
        return []
    try:
        pauses_data = json.loads(pauses)
        if not isinstance(pauses_data, list):
            raise ValueError("Pauses must be a list")
        return_list = []
        for pause in pauses_data:
            return_list.append(PauseCreate(pause_time_formatted=pause))
        return return_list
    except Exception as e:
        raise ValueError(f"Invalid pauses format: {e}")

def check_is_glb(file_obj) -> bool:
    """Check if file is GLB format by reading header"""
    try:
        current_pos = file_obj.tell()
        file_obj.seek(0)
        header = file_obj.read(4)
        file_obj.seek(current_pos)  # Reset position
        return header == b'glTF'
    except Exception:
        return False

# --- Service ---
class VideoService:
    def upload_glb_file(
        self,
        file: UploadFile,
        thumbnail: UploadFile,
        title: Optional[str],
        description: Optional[str],
        pauses: Optional[str],
        db_session: Session,
    ) -> Video:
        try:
            # check file is glb
            if not check_is_glb(file.file):
                raise ValueError("File is not a glb file")
            # create tmp folder if not exists
            if not os.path.exists(settings.TMP_FOLDER):
                os.makedirs(settings.TMP_FOLDER)
            # save file to tmp folder
            tmp_path = os.path.join(settings.TMP_FOLDER, str(uuid4()) + ".glb")
            with open(tmp_path, "wb") as f:
                f.write(file.file.read())

            # 2. Tính duration từ file
            glb_duration = get_glb_duration(tmp_path)
            if glb_duration is not None and glb_duration > 0:
                duration = glb_duration
            else:
                duration = 0.0

            # 3. Parse và validate pauses
            if pauses:
                pauses_list = parse_pauses(pauses)
            else:
                pauses_list = []
            for pause in pauses_list:
                pause_time = convert_format_time(pause.pause_time_formatted)
                if pause_time < 0 or (duration > 0 and pause_time > duration):
                    raise ValueError(
                        f"{pause.pause_time_formatted} is out of range (0-{duration})"
                    )
            # extract filename from uploaded file            
            original_filename = file.filename.split(".")[0] if file.filename else "untitled"
            object_name = f"glb_files/{str(uuid4())}_{original_filename}.glb"

            # Upload file to MinIO
            upload_file(tmp_path, object_name)
            # create thumbnail path
            thumbnail_path = os.path.join(settings.TMP_FOLDER, f"thumbnail_{str(uuid4())}.png")
            with open(thumbnail_path, "wb") as f:
                f.write(thumbnail.file.read())
            thumbnail_url = f"glb_files/{str(uuid4())}_{original_filename}_thumbnail.png"
            # upload thumbnail to MinIO
            upload_file(thumbnail_path, thumbnail_url)
            # 5. Lưu Video vào DB
            video = Video(
                name=original_filename,
                title=title,
                description=description,
                duration=duration,
                url=object_name,
                thumbnail_url=thumbnail_url,
            )
            db_session.add(video)
            db_session.commit()
            video = db_session.query(Video).filter(Video.id == video.id).first()

            # 6. Lưu Pauses vào DB
            for pause in pauses_list:
                db_pause = Pause(
                    video_id=video.id,
                    pause_time_formatted=pause.pause_time_formatted,
                )
                db_session.add(db_pause)
            db_session.commit()
            video = db_session.query(Video).filter(Video.id == video.id).first()
            print(video)
            print(video.thumbnail_url)
            video_response = VideoResponse(
                id=str(video.id),
                name=video.name,
                title=video.title,
                description=video.description or "",
                duration=video.duration or 0.0,
                url=video.url or "",
                thumbnail_url=video.thumbnail_url or "",
            )
            pauses_db_call = db_session.query(Pause).filter(Pause.video_id == video.id).all()
            if pauses_db_call:
                video_response.pauses = [PauseResponse(
                    id=str(pause.id),
                    pause_time_formatted=pause.pause_time_formatted,
                    created_at=pause.created_at,
                    updated_at=pause.updated_at
                ) for pause in pauses_db_call]
            return video_response

        except Exception as e:
            import traceback
            traceback.print_exc()
            #rollback db
            db_session.rollback()
            raise Exception(f"Error uploading file: {str(e)}")

        finally:
            # Xoá file tạm
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            if os.path.exists(thumbnail_path):
                os.remove(thumbnail_path)

    def get_video_list(self, db_session: Session):
        try:
            response = VideoListResponse(videos=[])
            videos = db_session.query(Video).all()
            for video in videos:
                pauses = db_session.query(Pause).filter(Pause.video_id == video.id).all()
                if pauses:
                    pauses_response = [PauseResponse(
                        id=str(pause.id),
                        pause_time_formatted=pause.pause_time_formatted,
                        created_at=pause.created_at,
                        updated_at=pause.updated_at
                    ) for pause in pauses]
                else:
                    pauses_response = []
                response.videos.append(VideoResponse(
                    id=str(video.id),
                    name=video.name,
                    title=video.title,
                    description=video.description or "",
                    duration=video.duration or 0.0,
                    url=video.url or "",
                    thumbnail_url=video.thumbnail_url or "",
                    created_at=video.created_at,
                    updated_at=video.updated_at,
                    pauses=pauses_response
                ))
            return response
        except Exception as e:
            raise Exception(f"Error getting video list: {str(e)}")
    def get_video_by_id(self, db_session: Session, video_id: int):
        try:
            video = db_session.query(Video).filter(Video.id == video_id).first()
            if video is None:
                raise Exception(f"Video not found")
            pauses = db_session.query(Pause).filter(Pause.video_id == video.id).all()
            if pauses:
                pauses_response = [PauseResponse(
                    id=str(pause.id),
                    pause_time_formatted=pause.pause_time_formatted,
                    created_at=pause.created_at,
                    updated_at=pause.updated_at
                ) for pause in pauses]
            else:
                pauses_response = []
            return VideoResponse(
                id=str(video.id),
                name=video.name,
                title=video.title,
                description=video.description or "",
                duration=video.duration or 0.0,
                url=video.url or "",
                thumbnail_url=video.thumbnail_url or "",
                created_at=video.created_at,
                updated_at=video.updated_at,
                pauses=pauses_response
            )
            
        except Exception as e:
            raise Exception(f"Error getting video by id: {str(e)}")
    # download video from minio, return video stream
    def download_video(self, db_session: Session, video_id: int):
        try:
            video = db_session.query(Video).filter(Video.id == video_id).first()
            if video is None:
                raise Exception(f"Video not found")
            video_url = video.url
            if not video_url:
                raise Exception(f"Video url not found")
            
            # Extract object name from URL or use video name
            video_content = get_file_content(video_url)
            video_name= video.name
            if not video_name:
                video_name = "untitled"
            if ".glb" not in video_name:
                video_name += ".glb"
            return StreamingResponse(
                iter([video_content]), 
                media_type="model/gltf-binary",
                headers={"Content-Disposition": f"attachment; filename={video_name}"}
            )
        except Exception as e:
            raise Exception(f"Error downloading video: {str(e)}")
    def delete_video(self, db_session: Session, video_id: str):
        try:
            video = db_session.query(Video).filter(Video.id == video_id).first()
            if video is None:
                raise Exception(f"Video not found")
            db_session.delete(video)
            db_session.query(Pause).filter(Pause.video_id == video_id).delete()
            delete_file(video.url)
            db_session.commit()
            return True
        except Exception as e:
            db_session.rollback()
            raise Exception(f"Error deleting video: {str(e)}")
    def update_video(self, db_session: Session, video_id: str, request: UpdateVideoRequest):
        try:
            video = db_session.query(Video).filter(Video.id == video_id).first()
            if video is None:
                raise Exception(f"Video not found")
            if request.title:
                video.title = request.title
            if request.description:
                video.description = request.description
            if request.name:
                video.name = request.name
            if request.pauses:
                db_session.query(Pause).filter(Pause.video_id == video_id).delete()
                for pause in request.pauses:
                    
                    pause_time = convert_format_time(pause.pause_time_formatted)
                    if pause_time < 0 or (video.duration > 0 and pause_time > video.duration):
                        raise Exception(f"{pause.pause_time_formatted} is out of range (0-{video.duration})")
                    db_pause = Pause(
                        video_id=video_id,
                        pause_time_formatted=pause.pause_time_formatted,
                    )
                    db_session.add(db_pause)
            
            db_session.commit()
            db_session.refresh(video)
            pauses = db_session.query(Pause).filter(Pause.video_id == video_id).all()
            pauses_response = [PauseResponse(
                id=str(pause.id),
                pause_time_formatted=pause.pause_time_formatted,
                created_at=pause.created_at,
                updated_at=pause.updated_at
            ) for pause in pauses]
            response = VideoResponse(
                id=str(video.id),
                name=video.name,
                title=video.title,
                description=video.description or "",
                duration=video.duration or 0.0,
                url=video.url or "",
                thumbnail_url=video.thumbnail_url or "",
                pauses=pauses_response
            )
            return response
        except Exception as e:
            db_session.rollback()
            raise Exception(f"Error updating video: {str(e)}")
    def download_thumbnail(self, db_session: Session, video_id: str):
        try:
            video = db_session.query(Video).filter(Video.id == video_id).first()
            if video is None:
                raise Exception(f"Video not found")
            thumbnail_url = video.thumbnail_url
            if not thumbnail_url:
                raise Exception(f"Thumbnail url not found")
            content = get_file_content(thumbnail_url)  
            return StreamingResponse(
                iter([content]),
                media_type="image/png",
                headers={"Content-Disposition": f"attachment; filename={thumbnail_url}"}
            )
        except Exception as e:
            raise Exception(f"Error downloading thumbnail: {str(e)}")
from minio import Minio
from app.core.config import settings
import os
from io import BytesIO
from datetime import timedelta
minio_client = Minio(
    settings.MINIO_ENDPOINT,
    access_key=settings.MINIO_ACCESS_KEY,
    secret_key=settings.MINIO_SECRET_KEY,
    secure=False 
)


def init_minio_bucket():
    """Initialize MinIO bucket if it doesn't exist"""
    if not minio_client.bucket_exists(settings.MINIO_BUCKET_NAME):
        minio_client.make_bucket(settings.MINIO_BUCKET_NAME)


def upload_file(file_path: str, object_name: str) -> str:
    """Upload a file to MinIO"""
    minio_client.fput_object(
        settings.MINIO_BUCKET_NAME,
        object_name,
        file_path
    )
    return object_name


def download_file(object_name: str, file_path: str):
    """Download a file from MinIO"""
    minio_client.fget_object(
        settings.MINIO_BUCKET_NAME,
        object_name,
        file_path
    )


def delete_file(object_name: str):
    """Delete a file from MinIO"""
    minio_client.remove_object(
        settings.MINIO_BUCKET_NAME,
        object_name
    )


def get_file_url(object_name: str) -> str:
    """Get a presigned URL for downloading a file"""
    return minio_client.presigned_get_object(
        settings.MINIO_BUCKET_NAME,
        object_name,
        expires=timedelta(seconds=3600)  # URL expires in 1 hour
    )


def get_file_content(object_name: str) -> bytes:
    """Get file content as bytes from MinIO"""
    if not object_name:
        return None
    try:
        response = minio_client.get_object(
            settings.MINIO_BUCKET_NAME,
            object_name
        )
        return response.read()  # Đọc toàn bộ dữ liệu dưới dạng bytes
    except Exception as e:
        raise Exception(f"Error getting file content: {str(e)}")


def list_files_in_folder(folder_path: str) -> list:
    """List all files in a MinIO folder

    Args:
        folder_path (str): The folder path in MinIO (e.g., 'user@email.com/timestamp/rules/')

    Returns:
        list: List of full object names (paths) in the folder

    Raises:
        Exception: If there's an error listing the files
    """

    try:
        if not folder_path:
            return []
        # Ensure folder path ends with a slash
        if not folder_path.endswith('/'):
            folder_path += '/'

        # List objects with the folder prefix
        objects = minio_client.list_objects(
            settings.MINIO_BUCKET_NAME,
            prefix=folder_path,
            recursive=True
        )

        # Get full object names
        file_paths = [obj.object_name for obj in objects]

        return file_paths
    except Exception as e:
        raise Exception(f"Error listing files in folder: {str(e)}")

def delete_file(object_name: str):
    minio_client.remove_object(settings.MINIO_BUCKET_NAME, object_name)


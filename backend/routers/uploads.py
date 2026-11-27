from fastapi import APIRouter, UploadFile, File, HTTPException, Query
import shutil
import os
import uuid

router = APIRouter(prefix="/uploads", tags=["uploads"])

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_UPLOAD_DIR = os.path.join(BACKEND_DIR, "static", "uploads")

ALLOWED_FOLDERS = {"products", "stores", "documents", "profiles", "misc"}

@router.post("")
async def upload_file(
    file: UploadFile = File(...),
    folder: str = Query(default="misc")
):
    try:
        # Sécurité : forcer un dossier valide
        if folder not in ALLOWED_FOLDERS:
            folder = "misc"

        upload_dir = os.path.join(BASE_UPLOAD_DIR, folder)
        os.makedirs(upload_dir, exist_ok=True)

        file_ext = os.path.splitext(file.filename)[1].lower()
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        file_path = os.path.join(upload_dir, unique_filename)

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        return {"url": f"/static/uploads/{folder}/{unique_filename}"}
    except Exception as e:
        print(f"Upload Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

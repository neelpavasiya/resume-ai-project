from config.settings import MAX_FILE_SIZE_MB

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}

def validate_upload(file_name, file_size):
    import os
    extension = os.path.splitext(file_name)[1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        return False, "Unsupported file type. Please upload PDF, DOCX, or TXT."
    if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
        return False, f"File is too large. Maximum size is {MAX_FILE_SIZE_MB} MB."
    return True, ""

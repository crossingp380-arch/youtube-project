import os
import json
import io
from datetime import datetime, timezone
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload


PARENT_FOLDER_ID = "1-ySYy_8Pb31qsypE2vFUlKHd7Ol0dbte"
SERVICE_ACCOUNT_JSON = os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]


def main():
    info = json.loads(SERVICE_ACCOUNT_JSON)
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/drive"]
    )
    drive = build("drive", "v3", credentials=creds, cache_discovery=False)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    content = f"Hello! Service account works.\nTime: {now}\n"
    filename = f"test_{datetime.now(timezone.utc).strftime('%Y-%m-%d_%H-%M-%S')}.txt"
    media = MediaIoBaseUpload(io.BytesIO(content.encode("utf-8")), mimetype="text/plain", resumable=False)
    drive.files().create(
        body={"name": filename, "parents": [PARENT_FOLDER_ID]},
        media_body=media,
        fields="id"
    ).execute()
    print(f"Created: {filename}")


if __name__ == "__main__":
    main()
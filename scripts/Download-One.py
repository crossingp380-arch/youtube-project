import os
import glob
import json
import yt_dlp
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


HARDCODED_URL = "https://www.youtube.com/watch?v=PASTE_YOUR_LINK_HERE"
PARENT_FOLDER_ID = "1-ySYy_8Pb31qsypE2vFUlKHd7Ol0dbte"
DOWNLOAD_FOLDER = "/tmp/downloads"
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)
SERVICE_ACCOUNT_JSON = os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]


def connect_drive():
    info = json.loads(SERVICE_ACCOUNT_JSON)
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/drive"]
    )
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def main():
    print("Downloading:", HARDCODED_URL)
    outtmpl = os.path.join(DOWNLOAD_FOLDER, "%(title)s [%(id)s].%(ext)s")
    opts = {
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "outtmpl": outtmpl,
        "merge_output_format": "mp4",
        "noplaylist": True,
        "retries": 5,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(HARDCODED_URL, download=True)
        filepath = ydl.prepare_filename(info)
        if not filepath.endswith(".mp4"):
            candidates = glob.glob(os.path.join(DOWNLOAD_FOLDER, "*.mp4"))
            filepath = candidates[0] if candidates else filepath
    print("Downloaded:", filepath)
    filename = os.path.basename(filepath)
    drive = connect_drive()
    media = MediaFileUpload(filepath, mimetype="video/mp4", resumable=True)
    drive.files().create(
        body={"name": filename, "parents": [PARENT_FOLDER_ID]},
        media_body=media,
        fields="id"
    ).execute()
    print("Uploaded to Drive:", filename)
    os.remove(filepath)


if __name__ == "__main__":
    main()

import os
import re
import json
import glob
import unicodedata
import requests
import yt_dlp

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


# =====================================================
# CONFIGURATION
# =====================================================

API_KEY = os.environ["YOUTUBE_API_KEY"]
SERVICE_ACCOUNT_JSON = os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]

CHANNEL_HANDLE = os.environ.get(
    "CHANNEL_HANDLE", "@IglesiadeJesucristoESP"
)

MAX_VIDEOS = int(os.environ.get("MAX_VIDEOS", "50"))

MIN_DURATION = 90
MAX_DURATION = 900

PARENT_FOLDER_ID = "1-ySYy_8Pb31qsypE2vFUlKHd7Ol0dbte"

DOWNLOAD_FOLDER = "/tmp/video_archive"

os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

CATEGORIES = [
    "Leer las Escrituras",
    "Orar",
    "Asistir a la Iglesia",
    "Seguir a Jesucristo",
    "Sin Clasificar"
]


# =====================================================
# SPANISH CATEGORIZATION
# =====================================================

def normalize(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(
        c for c in text if not unicodedata.combining(c)
    )


KEYWORDS = {
    "Leer las Escrituras": [
        "libro de mormon",
        "biblia",
        "escrituras",
        "leer las escrituras",
        "estudio de las escrituras",
        "palabra de dios",
        "doctrina y convenios",
        "perla de gran precio",
        "antiguo testamento",
        "nuevo testamento",
    ],

    "Orar": [
        "oracion",
        "orar",
        "oracion personal",
        "hablar con dios",
        "padre celestial",
        "respuesta a la oracion",
        "comunicacion con dios",
    ],

    "Asistir a la Iglesia": [
        "asistir a la iglesia",
        "sacramento",
        "reunion sacramental",
        "reuniones de la iglesia",
        "domingo",
        "adoracion",
        "congregacion",
        "capilla",
    ],

    "Seguir a Jesucristo": [
        "jesucristo",
        "jesus",
        "cristo",
        "salvador",
        "redentor",
        "expiacion",
        "resurreccion",
        "seguir a cristo",
        "vida de jesus",
        "discipulado",
        "ejemplo de jesucristo",
        "fe en cristo",
    ]
}


def categorize(title, description):

    title = normalize(title)
    description = normalize(description)

    scores = {}

    for category, words in KEYWORDS.items():

        score = 0

        for word in words:

            # Titles are more important than descriptions
            score += title.count(word) * 3
            score += description.count(word)

        scores[category] = score

    ranked = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    highest = ranked[0][1]

    if highest < 2:
        return "Sin Clasificar"

    # Avoid forcing a category when the evidence is tied
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return "Sin Clasificar"

    return ranked[0][0]


# =====================================================
# YOUTUBE API
# =====================================================

def youtube_api(endpoint, params):

    url = f"https://www.googleapis.com/youtube/v3/{endpoint}"

    params["key"] = API_KEY

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    if "error" in data:
        raise RuntimeError(data["error"])

    return data


def get_uploads_playlist():

    data = youtube_api(
        "channels",
        {
            "part": "contentDetails",
            "forHandle": CHANNEL_HANDLE.lstrip("@")
        }
    )

    channels = data.get("items", [])

    if not channels:
        raise RuntimeError(
            f"Channel not found: {CHANNEL_HANDLE}"
        )

    return channels[0]["contentDetails"]["relatedPlaylists"]["uploads"]


def parse_duration(duration):

    match = re.fullmatch(
        r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?",
        duration
    )

    if not match:
        return 0

    hours, minutes, seconds = [
        int(value or 0) for value in match.groups()
    ]

    return hours * 3600 + minutes * 60 + seconds


def get_eligible_videos():

    playlist_id = get_uploads_playlist()

    videos = []
    page_token = None

    print("Reading channel videos:", CHANNEL_HANDLE)

    while len(videos) < MAX_VIDEOS:

        params = {
            "part": "contentDetails",
            "playlistId": playlist_id,
            "maxResults": 50
        }

        if page_token:
            params["pageToken"] = page_token

        page = youtube_api("playlistItems", params)

        ids = [
            item["contentDetails"]["videoId"]
            for item in page.get("items", [])
        ]

        if not ids:
            break

        details = youtube_api(
            "videos",
            {
                "part": "snippet,contentDetails",
                "id": ",".join(ids),
                "maxResults": 50
            }
        )

        detail_map = {
            item["id"]: item
            for item in details.get("items", [])
        }

        # Preserve original channel order
        for video_id in ids:

            video = detail_map.get(video_id)

            if not video:
                continue

            duration = parse_duration(
                video["contentDetails"]["duration"]
            )

            if not MIN_DURATION <= duration <= MAX_DURATION:
                continue

            snippet = video["snippet"]

            videos.append({
                "id": video_id,
                "title": snippet["title"],
                "description": snippet.get("description", ""),
                "duration": duration,
                "url": f"https://www.youtube.com/watch?v={video_id}"
            })

            print(
                f"Eligible {len(videos)}/{MAX_VIDEOS}: "
                f"{snippet['title']} ({duration}s)"
            )

            if len(videos) >= MAX_VIDEOS:
                break

        page_token = page.get("nextPageToken")

        if not page_token:
            break

    return videos


# =====================================================
# GOOGLE DRIVE
# =====================================================

def connect_drive():

    credentials_info = json.loads(SERVICE_ACCOUNT_JSON)

    credentials = service_account.Credentials.from_service_account_info(
        credentials_info,
        scopes=[
            "https://www.googleapis.com/auth/drive"
        ]
    )

    print("Google service account:", credentials_info["client_email"])

    return build(
        "drive",
        "v3",
        credentials=credentials,
        cache_discovery=False
    )


def find_or_create_folder(drive, name, parent_id):

    safe_name = name.replace("\\", "\\\\").replace("'", "\\'")

    query = (
        f"name = '{safe_name}' "
        f"and '{parent_id}' in parents "
        "and mimeType = 'application/vnd.google-apps.folder' "
        "and trashed = false"
    )

    result = drive.files().list(
        q=query,
        fields="files(id,name)",
        pageSize=100
    ).execute()

    existing = result.get("files", [])

    if existing:
        return existing[0]["id"]

    folder = drive.files().create(
        body={
            "name": name,
            "mimeType": "application/vnd.google-apps.folder",
            "parents": [parent_id]
        },
        fields="id"
    ).execute()

    print("Created folder:", name)

    return folder["id"]


def create_folder_structure(drive):

    main_folder = find_or_create_folder(
        drive,
        "Biblioteca Misional",
        PARENT_FOLDER_ID
    )

    folders = {}

    for category in CATEGORIES:

        folders[category] = find_or_create_folder(
            drive,
            category,
            main_folder
        )

    return folders


def upload_video(drive, filepath, filename, folder_id, url):

    safe_name = filename.replace("\\", "\\\\").replace("'", "\\'")

    query = (
        f"name = '{safe_name}' "
        f"and '{folder_id}' in parents "
        "and trashed = false"
    )

    existing = drive.files().list(
        q=query,
        fields="files(id)",
        pageSize=1
    ).execute()

    if existing.get("files"):
        print("Already in Drive, skipping:", filename)
        return True

    media = MediaFileUpload(
        filepath,
        mimetype="video/mp4",
        resumable=True,
        chunksize=8 * 1024 * 1024
    )

    request = drive.files().create(
        body={
            "name": filename,
            "parents": [folder_id],
            "description": f"Original YouTube video: {url}"
        },
        media_body=media,
        fields="id"
    )

    response = None

    while response is None:

        status, response = request.next_chunk()

        if status:
            print(
                f"Upload progress: {int(status.progress() * 100)}%"
            )

    print("Uploaded:", filename)

    return True


# =====================================================
# DOWNLOAD USING YT-DLP
# =====================================================

def download_video(video):

    video_id = video["id"]

    options = {
        "format": (
            "bestvideo[ext=mp4]+bestaudio[ext=m4a]"
            "/best[ext=mp4]/best"
        ),

        "outtmpl": os.path.join(
            DOWNLOAD_FOLDER,
            "%(id)s.%(ext)s"
        ),

        "merge_output_format": "mp4",

        "postprocessors": [
            {
                "key": "FFmpegVideoRemuxer",
                "preferedformat": "mp4"
            }
        ],

        "noplaylist": True,
        "retries": 5,
        "fragment_retries": 5,
        "socket_timeout": 30,
        "quiet": False,
        "no_warnings": False
    }

    print("\nDownloading:", video["title"])

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([video["url"]])

    candidates = glob.glob(
        os.path.join(DOWNLOAD_FOLDER, video_id + ".*")
    )

    candidates = [
        path for path in candidates
        if not path.endswith((".part", ".ytdl"))
    ]

    mp4_files = [
        path for path in candidates
        if path.lower().endswith(".mp4")
    ]

    if mp4_files:
        return mp4_files[0]

    raise RuntimeError(
        f"No MP4 file produced for {video_id}"
    )


# =====================================================
# MAIN
# =====================================================

def main():

    print("\n================================")
    print("BIBLIOTECA MISIONAL ARCHIVER")
    print("================================\n")

    videos = get_eligible_videos()

    print(f"\nEligible videos found: {len(videos)}")

    if not videos:
        print("No videos met the duration requirements.")
        return

    drive = connect_drive()

    folders = create_folder_structure(drive)

    successful = 0
    failed = []

    for index, video in enumerate(videos, start=1):

        print("\n================================")
        print(f"VIDEO {index}/{len(videos)}")
        print(video["title"])
        print("================================")

        category = categorize(
            video["title"],
            video["description"]
        )

        print("Category:", category)

        filepath = None

        try:

            filepath = download_video(video)

            filename = re.sub(
                r'[\\/:*?"<>|]+',
                " ",
                video["title"]
            ).strip()

            filename = filename[:140]

            filename = f"{filename} [{video['id']}].mp4"

            upload_video(
                drive,
                filepath,
                filename,
                folders[category],
                video["url"]
            )

            successful += 1

        except Exception as error:

            print("FAILED:", error)

            failed.append({
                "title": video["title"],
                "url": video["url"],
                "error": str(error)
            })

        finally:

            if filepath and os.path.exists(filepath):
                os.remove(filepath)

            # Clean up leftover fragments
            for leftover in glob.glob(
                os.path.join(DOWNLOAD_FOLDER, video["id"] + ".*")
            ):
                try:
                    os.remove(leftover)
                except OSError:
                    pass

    print("\n================================")
    print("ARCHIVE FINISHED")
    print("================================")
    print("Videos selected:", len(videos))
    print("Successfully uploaded:", successful)
    print("Failed:", len(failed))

    if failed:
        with open("failed_videos.json", "w", encoding="utf-8") as file:
            json.dump(
                failed,
                file,
                indent=2,
                ensure_ascii=False
            )

        print("Failed video report saved.")


if __name__ == "__main__":
    main()

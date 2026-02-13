"""
Configuration for VMAF API
Adjust settings here as needed
"""
import os
from typing import Dict, List

class Config:
    # MongoDB Connection
    MONGO_URI = os.getenv(
        "MONGO_URI",
        "mongodb+srv://chai-shots-prod:wwCuI7ThUjIemQD1@prodcluster.mfhti8.mongodb.net/master?retryWrites=true&w=majority"
    )

    # Database name
    DB_NAME = "master"

    # VMAF Test Bitrates (Mbps) - ADJUST HERE
    BITRATES: Dict[str, List[float]] = {
        "1080p": [5.0, 3.5, 2.0],
        "720p": [2.0, 1.6, 1.0],
        "480p": [1.0, 0.5, 0.4]
    }

    # Codecs to test - ADJUST HERE
    CODECS: List[str] = ["h264", "h265"]

    # Resolutions (portrait format) - ADJUST HERE
    RESOLUTIONS: Dict[str, Dict[str, int]] = {
        "1080p": {"width": 1080, "height": 1920},
        "720p": {"width": 720, "height": 1280},
        "480p": {"width": 480, "height": 854}
    }

    # Video processing paths
    DOWNLOAD_DIR = "/tmp/vmaf_downloads"
    OUTPUT_DIR = "/tmp/vmaf_outputs"

    # FFmpeg settings - ADJUST HERE
    FFMPEG_PRESET = "medium"  # Options: fast, medium, slow, veryslow
    AUDIO_BITRATE = 128000     # 128kbps for audio

    # VMAF settings
    VMAF_MODEL = "vmaf_v0.6.1"

    # API settings
    API_TITLE = "VMAF Testing API"
    API_VERSION = "1.0.0"
    API_DESCRIPTION = """
    API for automated VMAF video quality testing.

    Features:
    - Fetch shows and episodes from MongoDB
    - Display S3 URLs for videos
    - Trigger VMAF tests automatically
    - Track test progress
    - View VMAF results
    """

    # CORS settings (for frontend)
    CORS_ORIGINS = [
        "http://localhost:3000",  # React default
        "http://localhost:8080",  # Vue default
        "http://localhost:5173",  # Vite default
        "*"  # Allow all (for development only)
    ]

# Create singleton instance
config = Config()

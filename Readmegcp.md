# Video Transcoding API Documentation

## Overview

The Video Transcoding API is a FastAPI-based service that provides video file upload capabilities to Google Cloud Storage (GCS) with support for HLS (HTTP Live Streaming) output generation and subtitle management. This service is designed to work with FFmpeg-based video transcoding pipelines.

## Table of Contents

- [Features](#features)
- [API Endpoints](#api-endpoints)
- [Configuration](#configuration)
- [Dependencies](#dependencies)
- [Installation](#installation)
- [Usage Examples](#usage-examples)
- [Error Handling](#error-handling)
- [File Format Support](#file-format-support)
- [Architecture](#architecture)

## Features

- **Video Upload**: Upload video files to Google Cloud Storage
- **HLS Manifest Generation**: Automatic generation of HLS manifest URLs for multiple resolutions
- **Subtitle Management**: Upload and organize subtitle files (.vtt, .srt)
- **File Validation**: Comprehensive file type and extension validation
- **GCS Integration**: Seamless integration with Google Cloud Storage
- **Logging**: Detailed logging for debugging and monitoring
- **Health Monitoring**: Built-in health check endpoint

## API Endpoints

### 1. Health Check

**Endpoint:** `GET /`

**Description:** Simple health check to verify API status

**Response:**
```json
{
  "status": "healthy",
  "message": "GCS File Upload API is running"
}
```

### 2. Video Upload

**Endpoint:** `POST /upload/`

**Description:** Upload video files to Google Cloud Storage with automatic HLS manifest generation

**Parameters:**
- `bucket` (required): GCS bucket name
- `gcs_path` (optional): Destination path in GCS bucket (defaults to timestamped filename)
- `filename` (optional): Custom filename for the uploaded file
- `file` (required): Video file to upload

**Supported Video Formats:**
- `.mp4`, `.avi`, `.mov`, `.mkv`, `.wmv`, `.flv`, `.webm`
- `.m4v`, `.3gp`, `.ogv`, `.ts`, `.mts`, `.m2ts`

**Response:**
```json
{
  "message": "File uploaded to gs://bucket/path/filename",
  "bucket": "bucket_name",
  "gcs_path": "gcs_path",
  "filename": "filename",
  "filename_without_ext": "filename_timestamp",
  "original_filename": "original_filename",
  "full_gcs_path": "gcs_path/filename",
  "expected_hls_output": "https://cdn.chaishots.in/hls/gcs_path/filename.m3u8",
  "resolutions": [
    {
      "480p": "https://cdn.chaishots.in/hls/gcs_path/filename_timestamp_filename-480p.m3u8",
      "720p": "https://cdn.chaishots.in/hls/gcs_path/filename_timestamp_filename-720p.m3u8",
      "1080p": "https://cdn.chaishots.in/hls/gcs_path/filename_timestamp_filename-1080p.m3u8"
    }
  ]
}
```

### 3. Subtitle Upload

**Endpoint:** `POST /upload-subtitles/`

**Description:** Upload subtitle files for videos with language support

**Parameters:**
- `bucket` (optional): Output bucket name (defaults to "sample_test_videos")
- `filename` (optional): Video filename (extracted from subtitle files if not provided)
- `languages` (required): List of language codes (e.g., ["en", "fr", "hi"])
- `subtitles` (required): Multiple subtitle files (.vtt or .srt)

**Supported Subtitle Formats:**
- `.vtt` (WebVTT)
- `.srt` (SubRip)

**Response:**
```json
{
  "message": "Subtitles uploaded successfully",
  "bucket": "bucket_name",
  "subtitle_folder": "subtitle_folder",
  "uploaded_subtitles": [
    {
      "language": "en",
      "subtitle_filename": "filename_en.vtt",
      "subtitle_gcs_uri": "File uploaded to gs://bucket/subtitles/folder/filename_en.vtt"
    }
  ]
}
```

## Configuration

### Environment Variables

- `HOST_URL`: CDN host URL for HLS manifests (default: "https://cdn.chaishots.in")

### Constants

- `ALLOWED_EXTENSIONS`: Set of supported video file extensions
- `ALLOWED_SUBTITLE_EXTENSIONS`: Set of supported subtitle file extensions

## Dependencies

The service requires the following Python packages:

- `fastapi`: Web framework for building APIs
- `google-cloud-storage`: Google Cloud Storage client library
- `aiofiles`: Asynchronous file operations
- `python-multipart`: Form data parsing
- `uvicorn`: ASGI server for running the FastAPI application

## Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd cb_upload
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up Google Cloud authentication:**
   ```bash
   gcloud auth application-default login
   ```

4. **Set environment variables (optional):**
   ```bash
   export HOST_URL="https://your-cdn-domain.com"
   ```

5. **Run the application:**
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

## Usage Examples

### Upload a Video File

```bash
curl -X POST "http://localhost:8000/upload/" \
  -F "bucket=my-video-bucket" \
  -F "gcs_path=movies/action" \
  -F "filename=action_movie.mp4" \
  -F "file=@/path/to/video.mp4"
```

### Upload Subtitles

```bash
curl -X POST "http://localhost:8000/upload-subtitles/" \
  -F "bucket=my-video-bucket" \
  -F "filename=movie.mp4" \
  -F "languages=en" \
  -F "languages=fr" \
  -F "subtitles=@/path/to/english.vtt" \
  -F "subtitles=@/path/to/french.vtt"
```

### Python Client Example

```python
import requests

# Upload video
with open('video.mp4', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/upload/',
        files={'file': f},
        data={
            'bucket': 'my-bucket',
            'gcs_path': 'videos',
            'filename': 'my_video.mp4'
        }
    )
    print(response.json())

# Upload subtitles
with open('english.vtt', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/upload-subtitles/',
        files={'subtitles': f},
        data={
            'bucket': 'my-bucket',
            'filename': 'my_video.mp4',
            'languages': 'en'
        }
    )
    print(response.json())
```

## Error Handling

The API provides comprehensive error handling with appropriate HTTP status codes:

- **400 Bad Request**: Invalid file type, missing parameters, or validation errors
- **500 Internal Server Error**: GCS upload failures or unexpected errors

All errors include detailed error messages and are logged for debugging purposes.

## File Format Support

### Video Formats
The service supports a wide range of video formats commonly used in video production and streaming:

- **MP4** (.mp4): Widely compatible format
- **AVI** (.avi): Traditional Windows video format
- **MOV** (.mov): Apple QuickTime format
- **MKV** (.mkv): Open-source container format
- **WMV** (.wmv): Windows Media format
- **FLV** (.flv): Flash video format
- **WebM** (.webm): Web-optimized format
- **M4V** (.m4v): iTunes video format
- **3GP** (.3gp): Mobile device format
- **OGV** (.ogv): Ogg video format
- **TS** (.ts): MPEG transport stream
- **MTS/M2TS** (.mts, .m2ts): AVCHD formats

### Subtitle Formats
- **VTT** (.vtt): WebVTT format for HTML5 video
- **SRT** (.srt): SubRip format for general video players

## Architecture

### Core Components

1. **FastAPI Application**: Main web framework providing REST API endpoints
2. **Google Cloud Storage Client**: Handles file uploads to GCS
3. **File Validation**: Ensures uploaded files meet format requirements
4. **HLS Manifest Generator**: Creates expected HLS output paths
5. **Subtitle Manager**: Organizes subtitle files by language and video

### Data Flow

1. **Video Upload Flow:**
   - File validation → GCS upload → HLS manifest generation → Response

2. **Subtitle Upload Flow:**
   - Language validation → Filename extraction → GCS upload → Organization

### Security Features

- File type validation prevents malicious file uploads
- Input sanitization for filenames and paths
- Comprehensive error handling and logging
- Google Cloud authentication integration

## Development

### Adding New File Types

To add support for new video or subtitle formats, update the respective constants:

```python
ALLOWED_EXTENSIONS = {
    '.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm', 
    '.m4v', '.3gp', '.ogv', '.ts', '.mts', '.m2ts',
    '.new_format'  # Add new format here
}
```

### Customizing HLS Output

Modify the `generate_output_path` function to change the HLS manifest structure:

```python
def generate_output_path(gcs_path: str, filename: str) -> str:
    # Customize the output path structure
    output_path = f"/custom/hls/{gcs_path}/{filename}.m3u8"
    return output_path
```

## Monitoring and Logging

The service includes comprehensive logging for:

- File upload operations
- GCS interactions
- Error conditions
- API endpoint access
- File validation results

Logs are structured and include relevant context for debugging and monitoring.

## Performance Considerations

- **Async Operations**: Uses FastAPI's async capabilities for non-blocking I/O
- **Memory Management**: Efficient file handling for large video files
- **GCS Optimization**: Direct upload to Google Cloud Storage
- **Batch Processing**: Support for multiple subtitle file uploads

## Troubleshooting

### Common Issues

1. **Authentication Errors**: Ensure `gcloud auth application-default login` is run
2. **File Type Errors**: Verify file extensions are in the allowed list
3. **GCS Upload Failures**: Check bucket permissions and network connectivity
4. **Memory Issues**: Monitor file sizes and server memory usage

### Debug Mode

Enable debug logging by setting the log level in your utility module or environment configuration.

## License

[Add your license information here]

## Contributing

[Add contribution guidelines here]

## Support

[Add support contact information here]
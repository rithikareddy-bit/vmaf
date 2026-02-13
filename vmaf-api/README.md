# VMAF Testing API

FastAPI-based REST API for automated VMAF video quality testing.

## Features

- 📺 **Show & Episode Management**: Fetch shows and episodes from MongoDB
- 🔗 **S3 URL Retrieval**: Get S3 URLs for videos automatically
- 🎯 **Automated Testing**: Run 18 VMAF tests (3 resolutions × 3 bitrates × 2 codecs)
- 📊 **Results Tracking**: View VMAF scores and quality ratings
- 🚀 **Background Jobs**: Tests run asynchronously without blocking

## Architecture

```
Frontend (HTML/React) → FastAPI Backend → MongoDB Atlas
                              ↓
                       FFmpeg + VMAF Tests
                              ↓
                       MongoDB (Results Storage)
```

## Installation

### 1. Install Dependencies

```bash
cd /Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api
pip3 install -r requirements.txt
```

### 2. Configuration

The API uses settings from `config.py`. You can adjust:

```python
# Bitrates to test (in Mbps)
BITRATES = {
    "1080p": [5.0, 3.5, 2.0],
    "720p": [2.0, 1.6, 1.0],
    "480p": [1.0, 0.5, 0.4]
}

# Codecs to test
CODECS = ["h264", "h265"]

# FFmpeg settings
FFMPEG_PRESET = "medium"  # fast, medium, slow
```

### 3. Environment Variables (Optional)

Create `.env` file:

```bash
MONGO_URI=mongodb+srv://your-connection-string
```

Or the API will use the default from `config.py`.

## Running the API

### Start the Server

```bash
cd /Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api
python3 main.py
```

Or use uvicorn directly:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API will be available at: **http://localhost:8000**

### API Documentation

FastAPI auto-generates interactive documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Endpoints

### 1. Health Check

```bash
GET /
```

Response:
```json
{
  "status": "online",
  "message": "VMAF Testing API is running"
}
```

### 2. Get All Shows

```bash
GET /api/shows?skip=0&limit=100
```

Response:
```json
[
  {
    "id": "747bbc82-44be-4e9d-9d0e-44dafa8dd8ac",
    "title": "La La Love Story",
    "description": "...",
    "episode_count": 10
  }
]
```

### 3. Get Episodes for a Show

```bash
GET /api/shows/{show_id}/episodes
```

Response:
```json
[
  {
    "id": "3fb8af8a-2c32-42c7-b560-dc52bc911689",
    "episode_number": 1,
    "title": "Episode 1",
    "show_id": "747bbc82...",
    "show_title": "La La Love Story",
    "duration": 113.176,
    "s3_url": "https://s3.../video.mp4",
    "has_vmaf_data": true
  }
]
```

### 4. Get S3 URL for Episode

```bash
GET /api/episodes/{show_id}/{episode_number}/s3-url
```

Response:
```json
{
  "show_id": "akrama_001",
  "show_title": "Akrama Sambandham",
  "episode_number": 7,
  "s3_url": "https://s3.ap-south-2.amazonaws.com/...",
  "has_vmaf_data": true,
  "vmaf_test_count": 18,
  "message": "S3 URL found. 18 VMAF tests already completed."
}
```

### 5. Run VMAF Tests

```bash
POST /api/vmaf/test
Content-Type: application/json

{
  "show_id": "akrama_001",
  "show_title": "Akrama Sambandham",
  "episode_number": 7,
  "s3_url": "https://s3.../video.mp4"
}
```

Response:
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "VMAF tests started",
  "show_id": "akrama_001",
  "episode_number": 7,
  "estimated_duration_minutes": 30
}
```

### 6. Check Job Status

```bash
GET /api/vmaf/status/{job_id}
```

Response:
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing",
  "progress": 45,
  "message": "Running VMAF tests...",
  "started_at": "2026-02-12T12:00:00",
  "completed_at": null,
  "error": null
}
```

### 7. Get VMAF Results

```bash
GET /api/vmaf/results/{show_id}/{episode_number}
```

Response:
```json
{
  "show_id": "akrama_001",
  "show_title": "Akrama Sambandham",
  "episode_number": 7,
  "s3_url": "https://s3.../video.mp4",
  "total_tests": 18,
  "results": [
    {
      "resolution": "1080x1920",
      "codec": "H264",
      "bitrate_mbps": 5.0,
      "vmaf_score": 100.0,
      "trail_name": "1080p_h264_5mbps",
      "quality_rating": "Excellent"
    }
  ],
  "created_at": "2026-02-12T12:00:00"
}
```

## Frontend Example

Open `frontend_example.html` in your browser to use the web interface:

```bash
open /Users/cstech-05/Desktop/vmaf/vmaf/vmaf-api/frontend_example.html
```

**Features:**
- Select show from dropdown
- Select episode from dropdown
- View S3 URL automatically
- Run VMAF tests with one click
- View results in table format

## Testing with curl

### 1. Get shows

```bash
curl http://localhost:8000/api/shows | jq
```

### 2. Get episodes

```bash
curl http://localhost:8000/api/shows/747bbc82-44be-4e9d-9d0e-44dafa8dd8ac/episodes | jq
```

### 3. Run VMAF test

```bash
curl -X POST http://localhost:8000/api/vmaf/test \
  -H "Content-Type: application/json" \
  -d '{
    "show_id": "akrama_001",
    "show_title": "Akrama Sambandham",
    "episode_number": 7,
    "s3_url": "https://s3.ap-south-2.amazonaws.com/sanity-dev-store/videos/akrama-sambandham/akrama-sambandham-ep-7-1766829131357.mp4"
  }' | jq
```

### 4. Check status

```bash
curl http://localhost:8000/api/vmaf/status/YOUR_JOB_ID | jq
```

## Configuration

### Change Test Bitrates

Edit `config.py`:

```python
BITRATES = {
    "1080p": [6.0, 4.0, 2.5],  # Changed!
    "720p": [3.0, 2.0, 1.2],
    "480p": [1.5, 1.0, 0.6]
}
```

Restart the API for changes to take effect.

### Change Codecs

```python
CODECS = ["h264"]  # Test only H.264
# or
CODECS = ["h265"]  # Test only H.265
```

## MongoDB Collections Used

1. **showcache** - Show and episode metadata
2. **vmaf_scores** - VMAF test results

## Quality Ratings

- **Excellent**: VMAF ≥ 93
- **Good**: VMAF ≥ 85
- **Fair**: VMAF ≥ 70
- **Poor**: VMAF < 70

## Troubleshooting

### API won't start

```bash
# Check if port 8000 is in use
lsof -ti:8000

# Kill process using port 8000
kill -9 $(lsof -ti:8000)
```

### MongoDB connection error

1. Check MongoDB URI in `config.py`
2. Verify network connectivity
3. Check MongoDB Atlas whitelist

### VMAF tests fail

1. Check FFmpeg is installed: `ffmpeg -version`
2. Check disk space: `df -h`
3. Check S3 URL is accessible: `curl -I S3_URL`

## Production Deployment

### Using Docker (Recommended)

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:

```bash
docker build -t vmaf-api .
docker run -p 8000:8000 -e MONGO_URI=$MONGO_URI vmaf-api
```

### Using systemd (Linux)

Create `/etc/systemd/system/vmaf-api.service`:

```ini
[Unit]
Description=VMAF Testing API
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/vmaf-api
ExecStart=/usr/bin/python3 -m uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Start service:

```bash
sudo systemctl enable vmaf-api
sudo systemctl start vmaf-api
```

## Support

For issues or questions, check the API documentation at `/docs` endpoint.

---

**Made with ❤️ for VMAF video quality testing**

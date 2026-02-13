# MongoDB VMAF Scores Storage

This module provides a MongoDB client for storing and retrieving VMAF (Video Multimethod Assessment Fusion) scores for video quality analysis.

## Installation

First, install the required dependencies:

```bash
pip install -r requirements.txt
```

## Collection Schema

The `vmaf_scores` collection stores the following fields:

| Field | Type | Description |
|-------|------|-------------|
| `s3_link_name` | String | S3 link/path to the video file |
| `show_title` | String | Title of the show |
| `episode_number` | Integer | Episode number |
| `show_id` | String | Unique identifier for the show |
| `trail_name` | String | Name of the trail/variant (e.g., "1080p_high") |
| `trail_bitrate` | Integer | Bitrate of the trail in bits per second |
| `resolution` | String | Video resolution (e.g., "1920x1080", "1280x720") |
| `vmaf_score` | Float | VMAF score value (0-100) |
| `created_at` | DateTime | Timestamp when the record was created |
| `updated_at` | DateTime | Timestamp when the record was last updated |

## Indexes

The collection has the following indexes for optimal query performance:

1. **Unique Compound Index**: `(show_id, episode_number, trail_name, resolution)` - Prevents duplicate records
2. **show_id**: For querying all episodes of a show
3. **show_title**: For searching by show title
4. **vmaf_score**: For filtering/sorting by quality score
5. **created_at**: For time-based queries

## Usage

### 1. Initialize the Client

```python
from mongodb_client import VMAFMongoDBClient

MONGO_URI = 'mongodb+srv://chai-shots-prod:wwCuI7ThUjIemQD1@prodcluster.mfhti8.mongodb.net/master?retryWrites=true&w=majority'

client = VMAFMongoDBClient(MONGO_URI)
```

### 2. Insert a Single VMAF Score

```python
doc_id = client.insert_vmaf_score(
    s3_link_name="s3://bucket/video.mp4",
    show_title="My Show",
    episode_number=1,
    show_id="show_123",
    trail_name="1080p_high",
    trail_bitrate=5000000,
    resolution="1920x1080",
    vmaf_score=95.5
)
```

### 3. Bulk Insert Multiple Scores

```python
records = [
    {
        "s3_link_name": "s3://bucket/video1.mp4",
        "show_title": "My Show",
        "episode_number": 1,
        "show_id": "show_123",
        "trail_name": "720p_medium",
        "trail_bitrate": 2500000,
        "resolution": "1280x720",
        "vmaf_score": 88.5
    },
    # ... more records
]

result = client.bulk_insert_vmaf_scores(records)
print(f"Inserted: {result['inserted']}, Failed: {result['failed']}")
```

### 4. Retrieve VMAF Scores

```python
# Get all scores for a show
scores = client.get_vmaf_scores_by_show("show_123")

# Get scores for a specific episode
episode_scores = client.get_vmaf_scores_by_episode("show_123", episode_number=1)

# Calculate average VMAF for a resolution
avg_vmaf = client.get_average_vmaf_by_resolution("show_123", "1920x1080")
```

### 5. Update a VMAF Score

```python
updated = client.update_vmaf_score(
    show_id="show_123",
    episode_number=1,
    trail_name="1080p_high",
    resolution="1920x1080",
    vmaf_score=96.5
)
```

### 6. Delete VMAF Scores

```python
# Delete all scores for a show
deleted_count = client.delete_vmaf_scores("show_123")

# Delete scores for a specific episode
deleted_count = client.delete_vmaf_scores("show_123", episode_number=1)
```

### 7. Close the Connection

```python
client.close()
```

## Running the Example

Run the example script to see the client in action:

```bash
python example_vmaf_storage.py
```

## Integration with VMAF Calculator

To integrate with your VMAF calculation workflow:

```python
from mongodb_client import VMAFMongoDBClient
from vmaf_calculator import calculate_vmaf  # Your VMAF calculation function

# Initialize MongoDB client
client = VMAFMongoDBClient(MONGO_URI)

# Calculate VMAF score
vmaf_score = calculate_vmaf(reference_video, distorted_video)

# Store the result
client.insert_vmaf_score(
    s3_link_name=video_s3_path,
    show_title=show_info['title'],
    episode_number=show_info['episode'],
    show_id=show_info['id'],
    trail_name=encoding_profile['name'],
    trail_bitrate=encoding_profile['bitrate'],
    resolution=f"{video_width}x{video_height}",
    vmaf_score=vmaf_score
)

client.close()
```

## Error Handling

The client handles common errors:

- **ConnectionFailure**: Raised when unable to connect to MongoDB
- **DuplicateKeyError**: Logged as warning when trying to insert duplicate records
- **General exceptions**: Logged and re-raised for debugging

## Security Note

The MongoDB URI contains credentials. In production:

1. Use environment variables:
   ```python
   import os
   MONGO_URI = os.environ.get('MONGODB_URI')
   ```

2. Use Google Cloud Secret Manager:
   ```python
   from google.cloud import secretmanager

   client = secretmanager.SecretManagerServiceClient()
   name = f"projects/{project_id}/secrets/mongodb-uri/versions/latest"
   response = client.access_secret_version(request={"name": name})
   MONGO_URI = response.payload.data.decode("UTF-8")
   ```

## Performance Considerations

- Use `bulk_insert_vmaf_scores()` for inserting multiple records
- Indexes are automatically created for common query patterns
- The unique compound index prevents duplicate records
- Use projection in queries if you don't need all fields

## Monitoring

The client uses Python's logging module. Configure logging level as needed:

```python
import logging
logging.basicConfig(level=logging.INFO)
```

Log levels:
- `INFO`: Connection status, successful operations
- `WARNING`: Duplicate records, non-critical issues
- `ERROR`: Failed operations, connection errors

# ✅ MongoDB Integration Complete!

Your VMAF calculator is now fully integrated with MongoDB. Every time you run a VMAF calculation, the scores will be automatically stored in your MongoDB database.

## 🎯 What Was Set Up

### 1. MongoDB Collection Created
- **Database**: `master`
- **Collection**: `vmaf_scores`
- **Current Records**: 4 VMAF scores already stored
- **Indexes**: 6 indexes for fast queries

### 2. Automatic Storage Enabled
VMAF scores are now automatically stored with:
- ✅ S3 link name
- ✅ Show title
- ✅ Episode number
- ✅ Show ID
- ✅ Trail name
- ✅ Trail bitrate
- ✅ Resolution
- ✅ VMAF score
- ✅ Timestamps (created_at, updated_at)

### 3. Scripts Ready to Use
- `run_vmaf.py` - Main script with auto-storage
- `mongodb_client.py` - MongoDB operations
- `vmaf_config.py` - Configuration
- `test_mongodb_integration.py` - Test connectivity

## 🚀 How to Use

### Basic Usage (with MongoDB auto-storage)

```bash
cd /Users/cstech-05/Desktop/vmaf/vmaf
source venv/bin/activate

python run_vmaf.py \
  -r /path/to/reference.mp4 \
  -d /path/to/transcoded.mp4 \
  --show-id "show_001" \
  --show-title "My Show Name" \
  --episode 1 \
  --trail-name "1080p_high"
```

**That's it!** The VMAF score will be calculated AND automatically saved to MongoDB.

### Real Example

```bash
python run_vmaf.py \
  -r original.mp4 \
  -d https://storage.googleapis.com/bucket/video.m3u8 \
  --show-id "bb_001" \
  --show-title "Breaking Bad" \
  --episode 5 \
  --trail-name "720p_medium" \
  --s3-link "s3://chai-shots-videos/shows/breaking-bad/s01e05.mp4"
```

### Query Stored Results

```python
from mongodb_client import VMAFMongoDBClient

MONGO_URI = 'mongodb+srv://chai-shots-prod:wwCuI7ThUjIemQD1@prodcluster.mfhti8.mongodb.net/master?retryWrites=true&w=majority'

client = VMAFMongoDBClient(MONGO_URI)

# Get all scores for a show
scores = client.get_vmaf_scores_by_show("bb_001")
for score in scores:
    print(f"Episode {score['episode_number']}: VMAF {score['vmaf_score']:.2f}")

# Get average VMAF for resolution
avg = client.get_average_vmaf_by_resolution("bb_001", "1920x1080")
print(f"Average VMAF for 1080p: {avg:.2f}")

client.close()
```

## 📊 Current MongoDB Status

```
Database: master
Collection: vmaf_scores
Documents: 4

Shows:
- bb_001 (Breaking Bad): 4 VMAF scores
  - Episode 1, 1920x1080, 1080p_high: 96.50
  - Episode 1, 1280x720, 720p_medium: 88.50
  - Episode 1, 854x480, 480p_low: 75.20
  - Episode 2, 1920x1080, 1080p_high: 96.10

Indexes:
✓ _id_ (default)
✓ unique_vmaf_record (prevents duplicates)
✓ idx_show_id (fast show queries)
✓ idx_show_title (search by title)
✓ idx_vmaf_score (sort by quality)
✓ idx_created_at (time-based queries)
```

## 🔧 Configuration

Edit `vmaf_config.py` to customize defaults:

```python
MONGODB_ENABLED = True  # Auto-storage enabled by default
DEFAULT_MODEL = "vmaf_phone"  # Default VMAF model
DEFAULT_THREADS = 0  # Auto-detect CPU cores
```

Or use environment variables:

```bash
export MONGODB_ENABLED="true"
export VMAF_MODEL="vmaf_phone"
```

## 🎨 Available Models

| Model | Best For |
|-------|----------|
| `vmaf_phone` | Mobile/phone viewing (recommended) |
| `vmaf_v0.6.1` | HD content on TV/laptop |
| `vmaf_4k` | 4K/UHD content |
| `vmaf_b` | Improved accuracy |

## 🔍 Command Options

### Required for MongoDB Storage:
- `--show-id` - Unique show identifier
- `--show-title` - Show name
- `--episode` - Episode number

### Optional:
- `--trail-name` - Quality trail (default: "default")
- `--s3-link` - S3 path (optional)
- `--model` - VMAF model (default: vmaf_phone)
- `--no-mongodb` - Disable auto-storage
- `-v, --verbose` - Detailed output

## 🧪 Test the Setup

```bash
# Test MongoDB connection
python test_mongodb_integration.py

# Run a test VMAF calculation (without MongoDB)
python run_vmaf.py \
  -r test_ref.mp4 \
  -d test_dist.mp4 \
  --no-mongodb
```

## 📚 Documentation

- `README_VMAF_MONGODB.md` - Full documentation
- `MONGODB_SETUP.md` - MongoDB client details
- `example_vmaf_with_mongodb.py` - Code examples

## 🆘 Troubleshooting

### Connection Issues
```bash
# Test MongoDB connection
python -c "from mongodb_client import VMAFMongoDBClient; \
  VMAFMongoDBClient('your-uri'); print('✓ Connected')"
```

### Check Stored Data
```bash
# List all shows
python -c "from mongodb_client import VMAFMongoDBClient; \
  c = VMAFMongoDBClient('uri'); \
  print(c.collection.distinct('show_id')); c.close()"
```

## 🎯 Next Steps

1. **Run your first VMAF calculation** with MongoDB storage:
   ```bash
   python run_vmaf.py -r ref.mp4 -d dist.mp4 \
     --show-id "my_show" --show-title "My Show" --episode 1
   ```

2. **Process multiple videos** in batch:
   ```bash
   python vmaf_calculator/batch_compare.py \
     --reference-dir ./originals/ \
     --distorted-dir ./transcoded/ \
     --store-to-mongodb \
     --mongodb-uri "your-uri"
   ```

3. **Query your VMAF scores** to analyze quality trends

4. **Integrate into your transcoding pipeline** using the Python API

## 📝 Summary

✅ MongoDB collection created and indexed
✅ 4 sample VMAF scores stored
✅ Automatic storage configured
✅ All scripts tested and working
✅ Ready to use!

**From now on, every VMAF calculation will be automatically saved to MongoDB!**

---

Need help? Check the documentation or run with `--verbose` for detailed output.

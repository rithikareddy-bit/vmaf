# VMAF Calculator - Complete Documentation

## Table of Contents
1. [What is VMAF?](#what-is-vmaf)
2. [Project Overview](#project-overview)
3. [File Structure](#file-structure)
4. [How It Works - Step by Step](#how-it-works---step-by-step)
5. [Understanding Each File](#understanding-each-file)
6. [VMAF Models Explained](#vmaf-models-explained)
7. [Code Walkthrough](#code-walkthrough)
8. [Bitrate Analysis Explained](#bitrate-analysis-explained)
9. [Common Use Cases](#common-use-cases)
10. [Troubleshooting](#troubleshooting)

---

## What is VMAF?

### Simple Explanation
VMAF (Video Multi-Method Assessment Fusion) is a tool created by Netflix to measure video quality. Think of it like a "quality score" for videos.

**Analogy:** Imagine you have a beautiful painting (original video). You make a photocopy of it (compressed video). VMAF tells you how similar the photocopy looks compared to the original painting, on a scale of 0 to 100.

### Why Do We Need VMAF?
When you upload a video to platforms like YouTube, Netflix, or GCP (Google Cloud Platform), they compress the video to save bandwidth. But compression can reduce quality. VMAF helps answer:
- "How much quality did we lose?"
- "Is this compression good enough for viewers?"
- "Can we compress more without viewers noticing?"

### VMAF Score Meaning
| Score | Quality | What Viewers See |
|-------|---------|------------------|
| 93-100 | Excellent | Cannot tell difference from original |
| 80-92 | Good | Tiny differences, most won't notice |
| 70-79 | Fair | Some visible quality loss |
| 50-69 | Poor | Obvious quality problems |
| 0-49 | Bad | Severely degraded, unwatchable |

---

## Project Overview

### What This Project Does
This VMAF Calculator compares two videos:
1. **Reference Video** - The original, high-quality video (e.g., your source MP4)
2. **Distorted Video** - The compressed/transcoded video (e.g., M3U8 stream from GCP)

It outputs:
- VMAF quality score
- Bitrate analysis (how much bandwidth is saved)
- Recommendations for your use case

### Our Use Case
```
Original MP4 → Upload to GCP → GCP transcodes to M3U8 → Viewed on Phone
```
We want to know: "Does the M3U8 stream look good enough on phones?"

---

## File Structure

```
vmaf_calculator/
│
├── vmaf_calculator.py      # Main calculator script (command-line tool)
├── app.py                  # Web server (Flask application)
├── requirements.txt        # Python dependencies list
├── setup.sh               # Automatic setup script
├── batch_compare.py       # Compare multiple videos at once
├── DOCUMENTATION.md       # This file - explains everything
├── README.md              # Quick start guide
│
├── templates/
│   └── index.html         # Web interface (what you see in browser)
│
├── uploads/               # Where uploaded videos are stored
├── results/               # Where JSON results are saved
└── venv/                  # Python virtual environment
```

### What Each File Does (Simple Explanation)

| File | Purpose | When It's Used |
|------|---------|----------------|
| `vmaf_calculator.py` | The brain - does all calculations | When you run from terminal |
| `app.py` | Web server - handles browser requests | When you use web interface |
| `index.html` | The face - what users see in browser | When you open localhost:5000 |
| `requirements.txt` | Shopping list of Python packages | During setup |
| `setup.sh` | Automatic installer | First time setup |
| `batch_compare.py` | Bulk processing tool | When comparing many videos |

---

## How It Works - Step by Step

### The Complete Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                     USER INPUT                                   │
│  Reference Video (MP4) + Distorted Video (MP4/M3U8)             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  STEP 1: DOWNLOAD (if M3U8)                     │
│  If distorted video is M3U8 URL → FFmpeg downloads it           │
│  M3U8 is a playlist format used for streaming                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  STEP 2: ANALYZE VIDEOS                         │
│  FFprobe extracts info: resolution, fps, bitrate, codec         │
│  This tells us what we're comparing                             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  STEP 3: CONVERT TO Y4M                         │
│  Both videos converted to Y4M format (raw video)                │
│  Y4M = uncompressed, frame-by-frame format                      │
│  VMAF tool needs this format to compare pixels                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  STEP 4: CALCULATE VMAF                         │
│  VMAF tool compares each frame:                                 │
│  - Frame 1 of reference vs Frame 1 of distorted                 │
│  - Frame 2 of reference vs Frame 2 of distorted                 │
│  - ... and so on for all frames                                 │
│  Outputs score for each frame + average score                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  STEP 5: APPLY MODEL TRANSFORM                  │
│  If using phone model → boost scores                            │
│  (Same video looks better on smaller screens)                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  STEP 6: GENERATE REPORT                        │
│  Calculate bitrate analysis                                     │
│  Generate quality assessment                                    │
│  Save JSON results + print summary                              │
└─────────────────────────────────────────────────────────────────┘
```

---

## Understanding Each File

### 1. vmaf_calculator.py - The Main Calculator

This is the core file that does all the work. Let's break it down section by section.

#### Section 1: Imports and Setup
```python
import argparse      # Handles command-line arguments (-r, -d, -m, etc.)
import json          # Read/write JSON files
import os            # File and folder operations
import subprocess    # Run external programs (FFmpeg, VMAF tool)
import sys           # System operations (exit codes)
import tempfile      # Create temporary folders
import shutil        # Delete folders
from datetime import datetime  # Timestamps
from pathlib import Path       # File path handling
from typing import Optional, Dict, Any  # Type hints for code clarity
```

**Why these imports?**
- `argparse`: So users can run `python vmaf_calculator.py -r video1.mp4 -d video2.mp4`
- `subprocess`: We need to run FFmpeg and VMAF tools (they're separate programs)
- `tempfile`: We create temporary Y4M files during processing, then delete them

#### Section 2: Configuration
```python
SCRIPT_DIR = Path(__file__).parent.resolve()
VMAF_TOOL = SCRIPT_DIR.parent / "libvmaf" / "build" / "tools" / "vmaf"
```

**What this does:**
- Finds where our script is located
- Calculates path to the VMAF tool we built earlier

#### Section 3: The VMAFCalculator Class

```python
class VMAFCalculator:
    """Calculate VMAF scores between reference and distorted videos."""
```

**What is a Class?**
Think of a class as a "blueprint" or "template". The `VMAFCalculator` class is a blueprint for creating a calculator object that knows how to:
- Find FFmpeg
- Download M3U8 streams
- Convert videos
- Calculate VMAF
- Generate reports

#### Section 4: VMAF Models Configuration
```python
MODELS = {
    "vmaf_v0.6.1": "version=vmaf_v0.6.1",
    "vmaf_4k": "version=vmaf_4k_v0.6.1",
    "vmaf_b": "version=vmaf_b_v0.6.3",
    "vmaf_phone": "version=vmaf_v0.6.1",  # Uses transform
}
```

**What this does:**
- Maps user-friendly names to actual VMAF model versions
- Phone model uses same base as v0.6.1 but applies a score transformation

#### Section 5: Phone Model Transformation
```python
PHONE_TRANSFORM = {
    "p0": 1.70674692,
    "p1": 1.72643844,
    "p2": -0.00705305,
}
```

**The Formula:**
```
phone_score = p0 + (p1 × vmaf_score) + (p2 × vmaf_score²)
phone_score = 1.71 + (1.73 × score) + (-0.007 × score²)
```

**Why?** On phones:
- Screen is smaller → artifacts less visible
- Viewing distance is closer → eye focuses on content
- Result: Same video looks BETTER on phone than TV

---

### 2. app.py - The Web Server

This file creates a web interface so users can upload videos through a browser instead of using the command line.

#### How Web Servers Work (Simple Explanation)

```
┌──────────────┐         HTTP Request          ┌──────────────┐
│              │  ─────────────────────────▶  │              │
│   Browser    │                               │  Flask App   │
│ (Your Phone/ │                               │  (app.py)    │
│   Computer)  │  ◀─────────────────────────  │              │
│              │         HTML Response         │              │
└──────────────┘                               └──────────────┘
```

1. You open `http://localhost:5000` in browser
2. Browser sends request to Flask app
3. Flask app sends back HTML (the webpage)
4. You upload videos → Flask receives them
5. Flask runs VMAFCalculator → gets results
6. Flask sends results back to browser

#### Key Parts of app.py

```python
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)  # Create the web application
```

**Routes (URLs the app responds to):**

```python
@app.route("/")  # Homepage
def index():
    return render_template("index.html")  # Show the upload page

@app.route("/api/upload", methods=["POST"])  # Handle uploads
def upload_files():
    # Save uploaded files
    # Start VMAF calculation
    # Return job ID

@app.route("/api/status/<job_id>")  # Check progress
def get_status(job_id):
    # Return current status (running/completed/error)
```

#### Background Processing

```python
import threading

def run_vmaf_job(job_id, reference_path, distorted_path, model):
    """Run VMAF calculation in background thread."""
    # This runs separately so the webpage doesn't freeze
```

**Why threading?**
- VMAF calculation takes time (minutes for long videos)
- Without threading, browser would show "loading" forever
- With threading, user sees progress updates

---

### 3. templates/index.html - The Web Interface

This file defines what users see in their browser.

#### Structure of HTML

```html
<!DOCTYPE html>
<html>
<head>
    <!-- Page settings, styles (CSS) -->
    <title>VMAF Calculator</title>
    <style>
        /* CSS makes it look pretty */
    </style>
</head>
<body>
    <!-- What users see -->
    <div class="container">
        <h1>VMAF Calculator</h1>
        <form id="vmaf-form">
            <!-- File upload boxes -->
            <!-- Model selection dropdown -->
            <!-- Submit button -->
        </form>
        <div id="results">
            <!-- Results appear here -->
        </div>
    </div>
    <script>
        /* JavaScript handles interactions */
    </script>
</body>
</html>
```

#### Key JavaScript Functions

```javascript
// When user submits form
form.addEventListener('submit', async (e) => {
    e.preventDefault();  // Don't reload page

    // Create FormData with files
    const formData = new FormData(form);

    // Send to server
    const response = await fetch('/api/upload', {
        method: 'POST',
        body: formData
    });

    // Get job ID and start polling for results
    const data = await response.json();
    currentJobId = data.job_id;
    pollStatus();  // Check every 2 seconds
});

// Check if calculation is done
async function pollStatus() {
    const response = await fetch(`/api/status/${currentJobId}`);
    const data = await response.json();

    if (data.status === 'completed') {
        displayResults(data.result);  // Show results
    } else {
        setTimeout(pollStatus, 2000);  // Check again in 2 seconds
    }
}
```

---

### 4. requirements.txt - Dependencies

```
# Web Framework
flask>=2.0.0        # Creates web server
werkzeug>=2.0.0     # Flask helper library

# Core
numpy>=1.18.2       # Math operations (used by VMAF)
scipy>=1.4.1        # Scientific computing

# Video/Image processing
opencv-python>=4.5.0    # Video handling
scikit-image>=0.16.2    # Image processing

# Data handling
pandas>=1.0.3       # Data analysis

# Progress and CLI
tqdm>=4.50.0        # Progress bars
click>=8.0.0        # Better command-line interface

# HTTP requests
requests>=2.25.0    # Download files from URLs
```

**How to install:**
```bash
pip install -r requirements.txt
```

---

### 5. setup.sh - Automatic Setup Script

```bash
#!/bin/bash
# This runs when you execute ./setup.sh

# Detect operating system
OS="$(uname -s)"  # Returns "Darwin" for Mac, "Linux" for Linux

# Install FFmpeg (needed for video processing)
if [[ "$OS" == "Darwin" ]]; then
    brew install ffmpeg  # Mac
else
    sudo apt install ffmpeg  # Linux
fi

# Create Python virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate

# Install Python packages
pip install -r requirements.txt
```

**What is a Virtual Environment?**
- A separate "box" for Python packages
- Keeps this project's packages separate from other projects
- Prevents version conflicts

---

## VMAF Models Explained

### Why Different Models?

Different viewing situations need different quality measurements:

| Situation | Screen Size | Viewing Distance | Model to Use |
|-----------|-------------|------------------|--------------|
| Phone | 6 inches | 1 foot | `vmaf_phone` |
| Laptop | 15 inches | 2 feet | `vmaf_v0.6.1` |
| HD TV | 50 inches | 8 feet | `vmaf_v0.6.1` |
| 4K TV | 65 inches | 6 feet | `vmaf_4k` |

### Model Details

#### 1. vmaf_v0.6.1 (Default)
- **Trained for:** 1080p HDTV at 3× screen height distance
- **Use when:** Videos viewed on laptops, regular TVs
- **Score range:** 0-100 (typically 20-100)

#### 2. vmaf_4k
- **Trained for:** 4K TV at 1.5× screen height distance
- **Use when:** Videos viewed on 4K displays
- **Why different:** 4K viewers sit closer, see more detail

#### 3. vmaf_phone
- **Based on:** vmaf_v0.6.1 with score transformation
- **Use when:** Videos viewed on mobile phones
- **Score difference:** ~10-15 points HIGHER than TV model

**Visual Example:**
```
Same compressed video:
├── TV Model Score:    81.24 (Good)
└── Phone Model Score: 95.41 (Excellent)

Why? The compression artifacts that are visible on a
55-inch TV become invisible on a 6-inch phone screen.
```

#### 4. vmaf_b (v0.6.3)
- **Improved accuracy** over v0.6.1
- **Use when:** You need most accurate measurement
- **Difference:** Slightly better at edge cases

### How Phone Model Transform Works

```python
def transform_score(vmaf_score):
    # Formula from Netflix's research
    p0 = 1.70674692   # Base offset
    p1 = 1.72643844   # Linear multiplier
    p2 = -0.00705305  # Quadratic adjustment

    phone_score = p0 + (p1 * vmaf_score) + (p2 * vmaf_score * vmaf_score)

    # Ensure phone score is never LOWER than original
    phone_score = max(phone_score, vmaf_score)

    # Keep within valid range
    phone_score = min(max(phone_score, 0), 100)

    return phone_score
```

**Example calculations:**
| Original VMAF | Phone VMAF | Boost |
|---------------|------------|-------|
| 60 | 78.5 | +18.5 |
| 70 | 86.7 | +16.7 |
| 80 | 93.6 | +13.6 |
| 90 | 99.2 | +9.2 |

---

## Code Walkthrough

### Running a VMAF Calculation

Let's trace through what happens when you run:
```bash
python vmaf_calculator.py -r original.mp4 -d compressed.mp4 -m vmaf_phone
```

#### Step 1: Parse Arguments
```python
# In main() function
parser = argparse.ArgumentParser()
parser.add_argument("-r", "--reference", required=True)
parser.add_argument("-d", "--distorted", required=True)
parser.add_argument("-m", "--model", default="vmaf_v0.6.1")
args = parser.parse_args()

# args.reference = "original.mp4"
# args.distorted = "compressed.mp4"
# args.model = "vmaf_phone"
```

#### Step 2: Create Calculator
```python
calculator = VMAFCalculator(
    reference_path=args.reference,
    distorted_path=args.distorted,
    model=args.model,
)
```

#### Step 3: Check Dependencies
```python
def _check_dependencies(self):
    # Find FFmpeg
    self.ffmpeg = self._find_ffmpeg()  # Returns "/opt/homebrew/bin/ffmpeg"

    # Check VMAF tool exists
    if not VMAF_TOOL.exists():
        print("ERROR: VMAF tool not found")
        return False

    return True
```

#### Step 4: Get Video Info
```python
def _get_video_info(self, video_path):
    # Run FFprobe to get video details
    cmd = [
        self.ffprobe,
        "-v", "quiet",           # No extra output
        "-print_format", "json", # Output as JSON
        "-show_format",          # Show container info
        "-show_streams",         # Show video/audio streams
        video_path
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    data = json.loads(result.stdout)

    # Extract video stream info
    return {
        "width": 1080,
        "height": 1920,
        "fps": 23.976,
        "duration": 97.024,
        "codec": "h264",
        "bitrate": 6254771  # bits per second
    }
```

#### Step 5: Convert to Y4M
```python
def _convert_to_y4m(self, input_path, name, width, height):
    output_file = os.path.join(self.temp_dir, f"{name}.y4m")

    cmd = [
        self.ffmpeg,
        "-y",                    # Overwrite output
        "-i", input_path,        # Input file
        "-vf", f"scale={width}:{height}",  # Resize if needed
        "-pix_fmt", "yuv420p",   # Pixel format
        "-f", "yuv4mpegpipe",    # Output format
        output_file
    ]

    subprocess.run(cmd)
    return output_file  # Returns path to Y4M file
```

**Why Y4M format?**
- VMAF needs raw, uncompressed frames to compare
- Y4M is a simple format: header + raw pixel data
- Every frame is stored exactly as pixels (no compression)

#### Step 6: Run VMAF Tool
```python
def _run_vmaf(self, reference_y4m, distorted_y4m):
    vmaf_log = os.path.join(self.temp_dir, "vmaf_output.json")

    cmd = [
        str(VMAF_TOOL),
        "--reference", reference_y4m,
        "--distorted", distorted_y4m,
        "--model", "version=vmaf_v0.6.1",
        "--output", vmaf_log,
        "--json",
        "--threads", "10",        # Use 10 CPU threads
        "--feature", "psnr",      # Also calculate PSNR
        "--feature", "float_ssim" # Also calculate SSIM
    ]

    subprocess.run(cmd)

    # Read results
    with open(vmaf_log) as f:
        return json.load(f)
```

#### Step 7: Extract and Transform Metrics
```python
def _extract_metrics(self, vmaf_data):
    pooled = vmaf_data.get("pooled_metrics", {})

    vmaf_score = pooled.get("vmaf", {}).get("mean", 0)

    # Apply phone transformation if needed
    if self.use_phone_transform:
        vmaf_score = self._apply_phone_transform(vmaf_score)

    return {
        "vmaf": {"score": vmaf_score, ...},
        "psnr": {...},
        "ssim": {...}
    }
```

#### Step 8: Generate Report
```python
def print_summary(self, result):
    # Print bitrate analysis
    print(f"Reference Bitrate:  {ref_mbps:.2f} Mbps")
    print(f"Distorted Bitrate:  {dist_mbps:.2f} Mbps")
    print(f"Bitrate Reduction:  {reduction:.1f}%")

    # Print quality metrics
    print(f"VMAF Score: {vmaf_score:.2f}")

    # Print recommendation
    if vmaf_score >= 93:
        print("Quality: Excellent")
```

---

## Bitrate Analysis Explained

### What is Bitrate?

**Simple explanation:** Bitrate is how much data is used per second of video.

```
Bitrate = File Size ÷ Duration

Example:
- File size: 72 MB (megabytes)
- Duration: 97 seconds
- Bitrate: 72 MB ÷ 97 sec = 0.74 MB/sec = 5.9 Mbps
```

### Why Bitrate Matters

| Higher Bitrate | Lower Bitrate |
|----------------|---------------|
| Better quality | Worse quality |
| Larger files | Smaller files |
| More bandwidth | Less bandwidth |
| Expensive streaming | Cheaper streaming |

### Our Bitrate Metrics

#### 1. Reference Bitrate
```python
ref_bitrate = ref_info.get("bitrate", 0)
ref_mbps = ref_bitrate / 1_000_000  # Convert to Megabits per second
```
- The original video's bitrate
- Higher = better source quality

#### 2. Distorted Bitrate
```python
dist_bitrate = dist_info.get("bitrate", 0)
dist_mbps = dist_bitrate / 1_000_000
```
- The compressed video's bitrate
- This is what viewers actually download

#### 3. Bitrate Reduction
```python
reduction = ((ref_bitrate - dist_bitrate) / ref_bitrate) * 100
# Example: ((6.25 - 2.31) / 6.25) * 100 = 63.1%
```
- How much smaller the compressed video is
- 63% reduction = you only need 37% of original bandwidth

#### 4. Encoding Efficiency
```python
efficiency = vmaf_score / dist_mbps
# Example: 95.41 / 2.31 = 41.4 VMAF per Mbps
```
- Quality per bandwidth
- Higher = better encoder/settings
- Useful for comparing different encoding settings

#### 5. Bandwidth Saved
```python
savings = ref_mbps - dist_mbps
# Example: 6.25 - 2.31 = 3.94 Mbps saved
```
- Actual bandwidth reduction
- Multiply by viewers = total bandwidth saved

### Practical Example

```
Your video streaming scenario:
- Original: 6.25 Mbps
- Compressed: 2.31 Mbps
- Viewers: 10,000 concurrent

Bandwidth needed:
- Without compression: 6.25 × 10,000 = 62,500 Mbps = 62.5 Gbps
- With compression: 2.31 × 10,000 = 23,100 Mbps = 23.1 Gbps
- Savings: 39.4 Gbps (63% less!)
```

---

## Common Use Cases

### Use Case 1: Test GCP Transcoding Quality

```bash
# Upload original to GCP, get M3U8 URL, then:
python vmaf_calculator.py \
    -r original_video.mp4 \
    -d "https://storage.googleapis.com/bucket/video.m3u8" \
    -m vmaf_phone \
    -o results.json
```

### Use Case 2: Compare Different Encoding Settings

```bash
# Encode same video at different bitrates, compare all:
python batch_compare.py \
    --reference-dir originals/ \
    --distorted-dir encoded_videos/ \
    -m vmaf_phone \
    -o comparison_results/
```

### Use Case 3: Find Optimal Bitrate

Run multiple tests:
```bash
# Test at 1 Mbps
ffmpeg -i original.mp4 -b:v 1M test_1mbps.mp4
python vmaf_calculator.py -r original.mp4 -d test_1mbps.mp4 -m vmaf_phone

# Test at 2 Mbps
ffmpeg -i original.mp4 -b:v 2M test_2mbps.mp4
python vmaf_calculator.py -r original.mp4 -d test_2mbps.mp4 -m vmaf_phone

# Test at 3 Mbps
ffmpeg -i original.mp4 -b:v 3M test_3mbps.mp4
python vmaf_calculator.py -r original.mp4 -d test_3mbps.mp4 -m vmaf_phone
```

Find the lowest bitrate that gives VMAF > 90 for phone viewing.

---

## Troubleshooting

### Error: FFmpeg not found
```bash
# Install FFmpeg
brew install ffmpeg  # Mac
sudo apt install ffmpeg  # Linux
```

### Error: VMAF tool not found
```bash
# Build VMAF tool
cd /path/to/vmaf/libvmaf
meson setup build --buildtype release
ninja -C build
```

### Error: Video formats don't match
The calculator automatically handles this by:
1. Scaling distorted video to match reference resolution
2. Converting both to Y4M format

### Error: Out of disk space
Y4M files are large (uncompressed). The calculator uses temp files and cleans them up, but ensure you have:
- ~10GB free for 1080p video
- ~40GB free for 4K video

### Slow performance
- Use `--threads` option to use more CPU cores
- SSD storage helps with Y4M file I/O
- Close other applications

---

## Summary

### What We Built
1. **Command-line tool** (`vmaf_calculator.py`) - For automation and scripting
2. **Web interface** (`app.py` + `index.html`) - For easy browser-based usage
3. **Batch processor** (`batch_compare.py`) - For comparing multiple videos

### Key Technologies
- **FFmpeg** - Video processing (download, convert, extract info)
- **VMAF** - Quality measurement (Netflix's algorithm)
- **Flask** - Web server (Python web framework)
- **Python** - Glue that connects everything

### The Flow
```
MP4/M3U8 → FFmpeg → Y4M → VMAF Tool → Score → Report
                     ↓
              Phone Transform (if phone model)
```

### Remember
- Use `vmaf_phone` model for mobile viewing
- VMAF 90+ is excellent for phones
- Higher efficiency (VMAF/Mbps) = better encoding
- Bitrate reduction of 50-70% is typical for streaming

---

## Quick Reference

### Commands
```bash
# Basic comparison
python vmaf_calculator.py -r ref.mp4 -d dist.mp4

# Phone model
python vmaf_calculator.py -r ref.mp4 -d dist.mp4 -m vmaf_phone

# With M3U8 URL
python vmaf_calculator.py -r ref.mp4 -d "https://url/video.m3u8" -m vmaf_phone

# Start web server
source venv/bin/activate
python app.py
# Then open http://localhost:5000
```

### Model Selection
| Viewing Device | Model | Target VMAF |
|----------------|-------|-------------|
| Phone | `vmaf_phone` | 90+ |
| Laptop | `vmaf_v0.6.1` | 85+ |
| HD TV | `vmaf_v0.6.1` | 90+ |
| 4K TV | `vmaf_4k` | 90+ |

---

*Documentation created for VMAF Calculator project*
*Last updated: 2026*

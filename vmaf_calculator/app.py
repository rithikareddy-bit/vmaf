#!/usr/bin/env python3
"""
VMAF Codec Comparison Web Frontend

A Flask-based web application for comparing H.264 vs H.265 video quality using VMAF.
"""

import os
import json
import uuid
import threading
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename

from vmaf_calculator import VMAFCalculator
from history import history_manager
from m3u8_parser import parse_m3u8

# Configuration
UPLOAD_FOLDER = Path(__file__).parent / "uploads"
RESULTS_FOLDER = Path(__file__).parent / "results"
ALLOWED_EXTENSIONS = {"mp4", "mkv", "mov", "avi", "webm"}
MAX_CONTENT_LENGTH = 2 * 1024 * 1024 * 1024  # 2GB max upload

# Create directories
UPLOAD_FOLDER.mkdir(exist_ok=True)
RESULTS_FOLDER.mkdir(exist_ok=True)

# Flask app
app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
app.secret_key = os.urandom(24)

# Job tracking
jobs = {}


def allowed_file(filename):
    """Check if file extension is allowed."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def run_codec_comparison(job_id, reference_path, h264_path, h265_path, model):
    """Run codec comparison in background thread."""
    try:
        jobs[job_id]["status"] = "running"
        result = {
            "timestamp": datetime.now().isoformat(),
            "reference": reference_path,
            "model": model,
            "codecs": {},
            "comparison": {},
        }

        # Run H.264 comparison
        if h264_path:
            jobs[job_id]["message"] = "Analyzing H.264 stream..."
            try:
                h264_output = str(RESULTS_FOLDER / f"{job_id}_h264.json")
                calculator = VMAFCalculator(
                    reference_path=reference_path,
                    distorted_path=h264_path,
                    output_path=h264_output,
                    model=model,
                    verbose=False,
                )
                h264_result = calculator.calculate()

                result["codecs"]["h264"] = {
                    "path": h264_path,
                    "vmaf_score": h264_result["metrics"]["vmaf"]["score"],
                    "vmaf_mean": h264_result["metrics"]["vmaf"].get("mean", h264_result["metrics"]["vmaf"]["score"]),
                    "vmaf_median": h264_result["metrics"]["vmaf"].get("median", 0),
                    "vmaf_harmonic": h264_result["metrics"]["vmaf"].get("harmonic_mean", 0),
                    "vmaf_min": h264_result["metrics"]["vmaf"]["min"],
                    "vmaf_max": h264_result["metrics"]["vmaf"]["max"],
                    "vmaf_segments": h264_result["metrics"]["vmaf"].get("segments", []),
                    "psnr": h264_result["metrics"]["psnr"]["y"],
                    "ssim": h264_result["metrics"]["ssim"],
                    "bitrate_mbps": h264_result.get("bitrate_analysis", {}).get("distorted_mbps", 0),
                    "bpp": h264_result.get("bitrate_analysis", {}).get("distorted_bpp", 0),
                    "bpp_quality": h264_result.get("bitrate_analysis", {}).get("bpp_quality", "N/A"),
                    "resolution": f"{h264_result['distorted']['info'].get('width', 0)}x{h264_result['distorted']['info'].get('height', 0)}",
                }

                # Store reference info
                ref_info = h264_result["reference"]["info"]
                result["reference_info"] = {
                    "resolution": f"{ref_info.get('width', 0)}x{ref_info.get('height', 0)}",
                    "bitrate_mbps": round(ref_info.get("bitrate", 0) / 1_000_000, 2),
                    "codec": ref_info.get("codec", "unknown"),
                }

            except Exception as e:
                result["codecs"]["h264"] = {"error": str(e)}

        # Run H.265 comparison
        if h265_path:
            jobs[job_id]["message"] = "Analyzing H.265 stream..."
            try:
                h265_output = str(RESULTS_FOLDER / f"{job_id}_h265.json")
                calculator = VMAFCalculator(
                    reference_path=reference_path,
                    distorted_path=h265_path,
                    output_path=h265_output,
                    model=model,
                    verbose=False,
                )
                h265_result = calculator.calculate()

                result["codecs"]["h265"] = {
                    "path": h265_path,
                    "vmaf_score": h265_result["metrics"]["vmaf"]["score"],
                    "vmaf_mean": h265_result["metrics"]["vmaf"].get("mean", h265_result["metrics"]["vmaf"]["score"]),
                    "vmaf_median": h265_result["metrics"]["vmaf"].get("median", 0),
                    "vmaf_harmonic": h265_result["metrics"]["vmaf"].get("harmonic_mean", 0),
                    "vmaf_min": h265_result["metrics"]["vmaf"]["min"],
                    "vmaf_max": h265_result["metrics"]["vmaf"]["max"],
                    "vmaf_segments": h265_result["metrics"]["vmaf"].get("segments", []),
                    "psnr": h265_result["metrics"]["psnr"]["y"],
                    "ssim": h265_result["metrics"]["ssim"],
                    "bitrate_mbps": h265_result.get("bitrate_analysis", {}).get("distorted_mbps", 0),
                    "bpp": h265_result.get("bitrate_analysis", {}).get("distorted_bpp", 0),
                    "bpp_quality": h265_result.get("bitrate_analysis", {}).get("bpp_quality", "N/A"),
                    "resolution": f"{h265_result['distorted']['info'].get('width', 0)}x{h265_result['distorted']['info'].get('height', 0)}",
                }

                # Store reference info if not already stored
                if "reference_info" not in result:
                    ref_info = h265_result["reference"]["info"]
                    result["reference_info"] = {
                        "resolution": f"{ref_info.get('width', 0)}x{ref_info.get('height', 0)}",
                        "bitrate_mbps": round(ref_info.get("bitrate", 0) / 1_000_000, 2),
                        "codec": ref_info.get("codec", "unknown"),
                    }

            except Exception as e:
                result["codecs"]["h265"] = {"error": str(e)}

        # Calculate comparison metrics
        jobs[job_id]["message"] = "Generating comparison report..."
        result["comparison"] = calculate_comparison(result["codecs"])

        # Save full results
        with open(str(RESULTS_FOLDER / f"{job_id}_comparison.json"), "w") as f:
            json.dump(result, f, indent=2)

        # Save to history
        try:
            video_name = os.path.basename(reference_path)
            # Remove job ID prefix from filename
            if "_ref_" in video_name:
                video_name = video_name.split("_ref_", 1)[1]

            resolution = result.get("reference_info", {}).get("resolution", "Unknown")

            h264_data = result["codecs"].get("h264", {})
            h265_data = result["codecs"].get("h265", {})

            history_manager.add_comparison(
                video_name=video_name,
                resolution=resolution,
                vmaf_h264=h264_data.get("vmaf_score") if "error" not in h264_data else None,
                vmaf_h265=h265_data.get("vmaf_score") if "error" not in h265_data else None,
                bitrate_h264=h264_data.get("bitrate_mbps") if "error" not in h264_data else None,
                bitrate_h265=h265_data.get("bitrate_mbps") if "error" not in h265_data else None,
                psnr_h264=h264_data.get("psnr") if "error" not in h264_data else None,
                psnr_h265=h265_data.get("psnr") if "error" not in h265_data else None,
                ssim_h264=h264_data.get("ssim") if "error" not in h264_data else None,
                ssim_h265=h265_data.get("ssim") if "error" not in h265_data else None,
                model=model,
                winner=result.get("comparison", {}).get("efficiency_winner"),
                comparison_type="Codec Comparison",
                graph_h264=h264_data.get("vmaf_segments") if "error" not in h264_data else None,
                graph_h265=h265_data.get("vmaf_segments") if "error" not in h265_data else None,
            )
        except Exception as e:
            print(f"Error saving to history: {e}")

        jobs[job_id]["status"] = "completed"
        jobs[job_id]["message"] = "Comparison complete"
        jobs[job_id]["result"] = result

    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["message"] = str(e)
        jobs[job_id]["result"] = None


def calculate_comparison(codecs):
    """Calculate comparison metrics between codecs."""
    comparison = {}

    h264 = codecs.get("h264", {})
    h265 = codecs.get("h265", {})

    if "error" not in h264 and "error" not in h265 and h264 and h265:
        # VMAF comparison
        vmaf_diff = h265.get("vmaf_score", 0) - h264.get("vmaf_score", 0)
        comparison["vmaf_difference"] = round(vmaf_diff, 2)
        comparison["vmaf_winner"] = "H.265" if vmaf_diff > 0 else "H.264" if vmaf_diff < 0 else "Tie"

        # Bitrate comparison
        h264_bitrate = h264.get("bitrate_mbps", 0)
        h265_bitrate = h265.get("bitrate_mbps", 0)
        if h264_bitrate and h265_bitrate:
            bitrate_savings = ((h264_bitrate - h265_bitrate) / h264_bitrate) * 100
            comparison["h265_bitrate_savings_percent"] = round(bitrate_savings, 1)

        # Efficiency comparison (VMAF per Mbps)
        h264_efficiency = h264.get("vmaf_score", 0) / h264_bitrate if h264_bitrate else 0
        h265_efficiency = h265.get("vmaf_score", 0) / h265_bitrate if h265_bitrate else 0
        comparison["h264_efficiency"] = round(h264_efficiency, 1)
        comparison["h265_efficiency"] = round(h265_efficiency, 1)
        comparison["efficiency_winner"] = "H.265" if h265_efficiency > h264_efficiency else "H.264"

        # Overall recommendation
        if h265.get("vmaf_score", 0) >= h264.get("vmaf_score", 0) and h265_bitrate <= h264_bitrate:
            comparison["recommendation"] = "H.265 - Better quality at same or lower bitrate"
        elif h265.get("vmaf_score", 0) >= 90 and bitrate_savings > 20:
            comparison["recommendation"] = "H.265 - Good quality with significant bandwidth savings"
        elif h264.get("vmaf_score", 0) > h265.get("vmaf_score", 0):
            comparison["recommendation"] = "H.264 - Better quality in this encoding"
        else:
            comparison["recommendation"] = "H.265 - Better efficiency overall"

    elif h264 and "error" not in h264:
        comparison["recommendation"] = f"H.264 only: VMAF {h264.get('vmaf_score', 0):.1f} at {h264.get('bitrate_mbps', 0):.2f} Mbps"
    elif h265 and "error" not in h265:
        comparison["recommendation"] = f"H.265 only: VMAF {h265.get('vmaf_score', 0):.1f} at {h265.get('bitrate_mbps', 0):.2f} Mbps"

    return comparison


@app.route("/")
def index():
    """Render the main page."""
    return render_template("index.html")


@app.route("/api/codec-compare", methods=["POST"])
def codec_compare():
    """Handle codec comparison request."""
    try:
        # Get form data
        model = request.form.get("model", "vmaf_phone")
        h264_url = request.form.get("h264_url", "").strip()
        h265_url = request.form.get("h265_url", "").strip()

        # Validate at least one URL
        if not h264_url and not h265_url:
            return jsonify({"error": "At least one codec URL is required"}), 400

        # Validate reference file
        if "reference" not in request.files:
            return jsonify({"error": "No reference file provided"}), 400

        reference_file = request.files["reference"]
        if reference_file.filename == "":
            return jsonify({"error": "No reference file selected"}), 400

        if not allowed_file(reference_file.filename):
            return jsonify({"error": "Invalid reference file type"}), 400

        # Generate job ID
        job_id = str(uuid.uuid4())[:8]

        # Save reference file
        ref_filename = secure_filename(f"{job_id}_ref_{reference_file.filename}")
        reference_path = str(UPLOAD_FOLDER / ref_filename)
        reference_file.save(reference_path)

        # Initialize job
        jobs[job_id] = {
            "id": job_id,
            "status": "queued",
            "message": "Job queued",
            "created_at": datetime.now().isoformat(),
            "reference": reference_path,
            "h264": h264_url or None,
            "h265": h265_url or None,
            "model": model,
            "result": None,
        }

        # Start background thread
        thread = threading.Thread(
            target=run_codec_comparison,
            args=(job_id, reference_path, h264_url or None, h265_url or None, model)
        )
        thread.start()

        return jsonify({
            "job_id": job_id,
            "status": "queued",
            "message": "Comparison started"
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/codec-status/<job_id>")
def codec_status(job_id):
    """Get codec comparison job status."""
    if job_id not in jobs:
        return jsonify({"error": "Job not found"}), 404

    job = jobs[job_id]
    return jsonify({
        "job_id": job_id,
        "status": job["status"],
        "message": job["message"],
        "result": job.get("result"),
    })


@app.route("/api/upload", methods=["POST"])
def upload_files():
    """Handle single file comparison (legacy endpoint)."""
    try:
        model = request.form.get("model", "vmaf_phone")
        distorted_type = request.form.get("distorted_type", "file")
        distorted_url = request.form.get("distorted_url", "")

        if "reference" not in request.files:
            return jsonify({"error": "No reference file provided"}), 400

        reference_file = request.files["reference"]
        if reference_file.filename == "":
            return jsonify({"error": "No reference file selected"}), 400

        if not allowed_file(reference_file.filename):
            return jsonify({"error": "Invalid reference file type"}), 400

        job_id = str(uuid.uuid4())[:8]

        ref_filename = secure_filename(f"{job_id}_ref_{reference_file.filename}")
        reference_path = str(UPLOAD_FOLDER / ref_filename)
        reference_file.save(reference_path)

        if distorted_type == "url":
            if not distorted_url:
                return jsonify({"error": "No distorted URL provided"}), 400
            distorted_path = distorted_url
        else:
            if "distorted" not in request.files:
                return jsonify({"error": "No distorted file provided"}), 400

            distorted_file = request.files["distorted"]
            if distorted_file.filename == "":
                return jsonify({"error": "No distorted file selected"}), 400

            dist_filename = secure_filename(f"{job_id}_dist_{distorted_file.filename}")
            distorted_path = str(UPLOAD_FOLDER / dist_filename)
            distorted_file.save(distorted_path)

        jobs[job_id] = {
            "id": job_id,
            "status": "queued",
            "message": "Job queued",
            "created_at": datetime.now().isoformat(),
            "result": None,
        }

        def run_single_job():
            try:
                jobs[job_id]["status"] = "running"
                jobs[job_id]["message"] = "Analyzing video..."

                calculator = VMAFCalculator(
                    reference_path=reference_path,
                    distorted_path=distorted_path,
                    output_path=str(RESULTS_FOLDER / f"{job_id}.json"),
                    model=model,
                    verbose=False,
                )
                result = calculator.calculate()

                jobs[job_id]["status"] = "completed"
                jobs[job_id]["message"] = "Completed"
                jobs[job_id]["result"] = result

            except Exception as e:
                jobs[job_id]["status"] = "error"
                jobs[job_id]["message"] = str(e)

        thread = threading.Thread(target=run_single_job)
        thread.start()

        return jsonify({
            "job_id": job_id,
            "status": "queued",
            "message": "Job started"
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/status/<job_id>")
def get_status(job_id):
    """Get job status (legacy endpoint)."""
    if job_id not in jobs:
        return jsonify({"error": "Job not found"}), 404

    job = jobs[job_id]
    return jsonify({
        "job_id": job_id,
        "status": job["status"],
        "message": job["message"],
        "result": job.get("result"),
    })


@app.route("/api/parse-m3u8", methods=["POST"])
def parse_m3u8_endpoint():
    """Parse M3U8 URL and return available variants."""
    try:
        data = request.get_json()
        m3u8_url = data.get("url", "").strip()

        if not m3u8_url:
            return jsonify({"error": "No URL provided"}), 400

        variants = parse_m3u8(m3u8_url)

        if not variants:
            return jsonify({"error": "No variants found in M3U8"}), 400

        return jsonify({
            "url": m3u8_url,
            "variants": variants,
            "count": len(variants),
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


def run_multi_resolution_comparison(job_id, reference_path, h264_m3u8_url, other_m3u8_url, model):
    """Run VMAF comparison for all resolutions in both M3U8 playlists."""
    try:
        jobs[job_id]["status"] = "running"

        result = {
            "timestamp": datetime.now().isoformat(),
            "reference": reference_path,
            "h264_m3u8_url": h264_m3u8_url,
            "other_m3u8_url": other_m3u8_url,
            "model": model,
            "h264_resolutions": {},
            "other_resolutions": {},
            "summary": {},
        }

        h264_variants = []
        other_variants = []

        # Parse H.264 M3U8
        if h264_m3u8_url:
            jobs[job_id]["message"] = "Parsing H.264 M3U8 playlist..."
            h264_variants = parse_m3u8(h264_m3u8_url) or []

        # Parse Other M3U8
        if other_m3u8_url:
            jobs[job_id]["message"] = "Parsing Other codec M3U8 playlist..."
            other_variants = parse_m3u8(other_m3u8_url) or []

        if not h264_variants and not other_variants:
            jobs[job_id]["status"] = "error"
            jobs[job_id]["message"] = "No variants found in any M3U8"
            return

        total = len(h264_variants) + len(other_variants)
        current = 0

        # Analyze H.264 variants
        for variant in h264_variants:
            quality = variant.get("quality", f"{variant.get('height', 0)}p")
            variant_url = variant.get("url")
            current += 1

            jobs[job_id]["message"] = f"Analyzing H.264 {quality} ({current}/{total})..."
            jobs[job_id]["result"] = {"progress": {"current": current, "total": total}}

            try:
                output_file = str(RESULTS_FOLDER / f"{job_id}_h264_{quality}.json")
                calculator = VMAFCalculator(
                    reference_path=reference_path,
                    distorted_path=variant_url,
                    output_path=output_file,
                    model=model,
                    verbose=False,
                )
                calc_result = calculator.calculate()

                result["h264_resolutions"][quality] = {
                    "resolution": variant.get("resolution"),
                    "width": variant.get("width"),
                    "height": variant.get("height"),
                    "video_codec": variant.get("video_codec") or "H.264",
                    "expected_bitrate_mbps": variant.get("avg_bandwidth_mbps"),
                    "actual_bitrate_mbps": calc_result.get("bitrate_analysis", {}).get("distorted_mbps", 0),
                    "bpp": calc_result.get("bitrate_analysis", {}).get("distorted_bpp", 0),
                    "bpp_quality": calc_result.get("bitrate_analysis", {}).get("bpp_quality", "N/A"),
                    "vmaf_score": calc_result["metrics"]["vmaf"]["score"],
                    "vmaf_mean": calc_result["metrics"]["vmaf"].get("mean", calc_result["metrics"]["vmaf"]["score"]),
                    "vmaf_median": calc_result["metrics"]["vmaf"].get("median", 0),
                    "vmaf_segments": calc_result["metrics"]["vmaf"].get("segments", []),
                    "psnr": calc_result["metrics"]["psnr"]["y"],
                    "ssim": calc_result["metrics"]["ssim"],
                }

                # Store reference info
                if "reference_info" not in result:
                    ref_info = calc_result["reference"]["info"]
                    result["reference_info"] = {
                        "resolution": f"{ref_info.get('width', 0)}x{ref_info.get('height', 0)}",
                        "bitrate_mbps": round(ref_info.get("bitrate", 0) / 1_000_000, 2),
                        "codec": ref_info.get("codec", "unknown"),
                    }

            except Exception as e:
                result["h264_resolutions"][quality] = {"error": str(e)}

        # Analyze Other codec variants
        for variant in other_variants:
            quality = variant.get("quality", f"{variant.get('height', 0)}p")
            variant_url = variant.get("url")
            current += 1

            jobs[job_id]["message"] = f"Analyzing Other {quality} ({current}/{total})..."
            jobs[job_id]["result"] = {"progress": {"current": current, "total": total}}

            try:
                output_file = str(RESULTS_FOLDER / f"{job_id}_other_{quality}.json")
                calculator = VMAFCalculator(
                    reference_path=reference_path,
                    distorted_path=variant_url,
                    output_path=output_file,
                    model=model,
                    verbose=False,
                )
                calc_result = calculator.calculate()

                result["other_resolutions"][quality] = {
                    "resolution": variant.get("resolution"),
                    "width": variant.get("width"),
                    "height": variant.get("height"),
                    "video_codec": variant.get("video_codec") or "Other",
                    "expected_bitrate_mbps": variant.get("avg_bandwidth_mbps"),
                    "actual_bitrate_mbps": calc_result.get("bitrate_analysis", {}).get("distorted_mbps", 0),
                    "bpp": calc_result.get("bitrate_analysis", {}).get("distorted_bpp", 0),
                    "bpp_quality": calc_result.get("bitrate_analysis", {}).get("bpp_quality", "N/A"),
                    "vmaf_score": calc_result["metrics"]["vmaf"]["score"],
                    "vmaf_mean": calc_result["metrics"]["vmaf"].get("mean", calc_result["metrics"]["vmaf"]["score"]),
                    "vmaf_median": calc_result["metrics"]["vmaf"].get("median", 0),
                    "vmaf_segments": calc_result["metrics"]["vmaf"].get("segments", []),
                    "psnr": calc_result["metrics"]["psnr"]["y"],
                    "ssim": calc_result["metrics"]["ssim"],
                }

                # Store reference info
                if "reference_info" not in result:
                    ref_info = calc_result["reference"]["info"]
                    result["reference_info"] = {
                        "resolution": f"{ref_info.get('width', 0)}x{ref_info.get('height', 0)}",
                        "bitrate_mbps": round(ref_info.get("bitrate", 0) / 1_000_000, 2),
                        "codec": ref_info.get("codec", "unknown"),
                    }

            except Exception as e:
                result["other_resolutions"][quality] = {"error": str(e)}

        # Calculate summary and determine winner
        jobs[job_id]["message"] = "Generating summary..."

        # Calculate average VMAF (Mean) for each codec
        h264_valid = {k: v for k, v in result["h264_resolutions"].items() if "error" not in v}
        other_valid = {k: v for k, v in result["other_resolutions"].items() if "error" not in v}

        h264_avg_vmaf = None
        other_avg_vmaf = None
        winner = None

        if h264_valid:
            h264_scores = [v["vmaf_mean"] for v in h264_valid.values()]
            h264_avg_vmaf = sum(h264_scores) / len(h264_scores)

        if other_valid:
            other_scores = [v["vmaf_mean"] for v in other_valid.values()]
            other_avg_vmaf = sum(other_scores) / len(other_scores)

        # Determine winner based on Mean VMAF
        if h264_avg_vmaf is not None and other_avg_vmaf is not None:
            if other_avg_vmaf > h264_avg_vmaf:
                winner = "Other"
            elif h264_avg_vmaf > other_avg_vmaf:
                winner = "H.264"
            else:
                winner = "Tie"
        elif h264_avg_vmaf is not None:
            winner = "H.264"
        elif other_avg_vmaf is not None:
            winner = "Other"

        result["summary"] = {
            "h264_avg_vmaf": round(h264_avg_vmaf, 2) if h264_avg_vmaf else None,
            "other_avg_vmaf": round(other_avg_vmaf, 2) if other_avg_vmaf else None,
            "winner": winner,
        }

        # Save results
        with open(str(RESULTS_FOLDER / f"{job_id}_multi.json"), "w") as f:
            json.dump(result, f, indent=2)

        # Save to history - one row per resolution comparing both codecs
        try:
            video_name = os.path.basename(reference_path)
            if "_ref_" in video_name:
                video_name = video_name.split("_ref_", 1)[1]

            h264_res = result.get("h264_resolutions", {})
            other_res = result.get("other_resolutions", {})

            # Get all unique quality levels from both codecs
            all_qualities = set(h264_res.keys()) | set(other_res.keys())

            for quality in all_qualities:
                h264_data = h264_res.get(quality, {})
                other_data = other_res.get(quality, {})

                # Skip if both have errors
                h264_valid = h264_data and "error" not in h264_data
                other_valid = other_data and "error" not in other_data

                if not h264_valid and not other_valid:
                    continue

                # Get VMAF Mean scores
                h264_vmaf = round(h264_data.get("vmaf_mean", h264_data.get("vmaf_score", 0)), 2) if h264_valid else None
                other_vmaf = round(other_data.get("vmaf_mean", other_data.get("vmaf_score", 0)), 2) if other_valid else None

                # Determine winner for this resolution
                res_winner = None
                if h264_vmaf is not None and other_vmaf is not None:
                    if other_vmaf > h264_vmaf:
                        res_winner = "Other"
                    elif h264_vmaf > other_vmaf:
                        res_winner = "H.264"
                    else:
                        res_winner = "Tie"
                elif h264_vmaf is not None:
                    res_winner = "H.264"
                elif other_vmaf is not None:
                    res_winner = "Other"

                # Get resolution string (prefer from valid data)
                resolution_str = quality
                if h264_valid and h264_data.get("resolution"):
                    resolution_str = h264_data.get("resolution")
                elif other_valid and other_data.get("resolution"):
                    resolution_str = other_data.get("resolution")

                history_manager.add_comparison(
                    video_name=video_name,
                    resolution=resolution_str,
                    vmaf_h264=h264_vmaf,
                    vmaf_h265=other_vmaf,
                    bitrate_h264=round(h264_data.get("actual_bitrate_mbps", 0), 2) if h264_valid and h264_data.get("actual_bitrate_mbps") else None,
                    bitrate_h265=round(other_data.get("actual_bitrate_mbps", 0), 2) if other_valid and other_data.get("actual_bitrate_mbps") else None,
                    psnr_h264=round(h264_data.get("psnr", 0), 2) if h264_valid and h264_data.get("psnr") else None,
                    psnr_h265=round(other_data.get("psnr", 0), 2) if other_valid and other_data.get("psnr") else None,
                    ssim_h264=round(h264_data.get("ssim", 0), 4) if h264_valid and h264_data.get("ssim") else None,
                    ssim_h265=round(other_data.get("ssim", 0), 4) if other_valid and other_data.get("ssim") else None,
                    model=model,
                    winner=res_winner,
                    comparison_type="Codec Comparison",
                    notes=f"H.264: {h264_data.get('video_codec', 'N/A') if h264_valid else 'N/A'}, Other: {other_data.get('video_codec', 'N/A') if other_valid else 'N/A'}",
                    graph_h264=h264_data.get("vmaf_segments") if h264_valid else None,
                    graph_h265=other_data.get("vmaf_segments") if other_valid else None,
                )

        except Exception as e:
            print(f"Error saving to history: {e}")

        jobs[job_id]["status"] = "completed"
        jobs[job_id]["message"] = "All resolutions analyzed"
        jobs[job_id]["result"] = result

    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["message"] = str(e)
        jobs[job_id]["result"] = None


@app.route("/api/multi-resolution", methods=["POST"])
def multi_resolution_compare():
    """Compare all resolutions in both M3U8 playlists (H.264 and Other) against reference."""
    try:
        model = request.form.get("model", "vmaf_phone")
        h264_m3u8_url = request.form.get("h264_m3u8_url", "").strip()
        other_m3u8_url = request.form.get("other_m3u8_url", "").strip()

        if not h264_m3u8_url and not other_m3u8_url:
            return jsonify({"error": "At least one M3U8 URL is required"}), 400

        if "reference" not in request.files:
            return jsonify({"error": "No reference file provided"}), 400

        reference_file = request.files["reference"]
        if reference_file.filename == "":
            return jsonify({"error": "No reference file selected"}), 400

        if not allowed_file(reference_file.filename):
            return jsonify({"error": "Invalid reference file type"}), 400

        job_id = str(uuid.uuid4())[:8]

        ref_filename = secure_filename(f"{job_id}_ref_{reference_file.filename}")
        reference_path = str(UPLOAD_FOLDER / ref_filename)
        reference_file.save(reference_path)

        jobs[job_id] = {
            "id": job_id,
            "status": "queued",
            "message": "Job queued",
            "created_at": datetime.now().isoformat(),
            "type": "multi_resolution",
            "reference": reference_path,
            "h264_m3u8_url": h264_m3u8_url,
            "other_m3u8_url": other_m3u8_url,
            "model": model,
            "result": None,
        }

        thread = threading.Thread(
            target=run_multi_resolution_comparison,
            args=(job_id, reference_path, h264_m3u8_url, other_m3u8_url, model)
        )
        thread.start()

        return jsonify({
            "job_id": job_id,
            "status": "queued",
            "message": "Codec comparison started"
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/history")
def history_page():
    """Render the history page."""
    return render_template("history.html")


@app.route("/api/history")
def get_history():
    """Get all comparison history."""
    try:
        comparisons = history_manager.get_all_comparisons()
        statistics = history_manager.get_statistics()
        return jsonify({
            "comparisons": comparisons,
            "statistics": statistics,
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/history/<int:comparison_id>", methods=["DELETE"])
def delete_history_item(comparison_id):
    """Delete a single comparison from history."""
    try:
        success = history_manager.delete_comparison(comparison_id)
        if success:
            return jsonify({"success": True, "message": "Comparison deleted"})
        else:
            return jsonify({"error": "Comparison not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/history/clear", methods=["POST"])
def clear_all_history():
    """Clear all comparison history."""
    try:
        history_manager.clear_history()
        return jsonify({"success": True, "message": "History cleared"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    print("=" * 60)
    print("VMAF Codec Comparison Tool")
    print("=" * 60)
    print(f"Upload folder: {UPLOAD_FOLDER}")
    print(f"Results folder: {RESULTS_FOLDER}")
    print("\nStarting server at http://localhost:5000")
    print("=" * 60)
    app.run(debug=True, host="0.0.0.0", port=5000)

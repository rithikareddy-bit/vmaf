#!/usr/bin/env python3
"""
VMAF Calculator - Compare MP4 reference videos against M3U8 transcoded streams.

This script calculates VMAF (Video Multi-Method Assessment Fusion) scores
to measure video quality degradation after transcoding.

Usage:
    python vmaf_calculator.py -r reference.mp4 -d https://example.com/stream.m3u8 -o results.json
    python vmaf_calculator.py -r reference.mp4 -d distorted.mp4 -o results.json
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any

# Try to import MongoDB client (optional)
try:
    sys.path.append(str(Path(__file__).parent.parent))
    from mongodb_client import VMAFMongoDBClient
    MONGODB_AVAILABLE = True
except ImportError:
    MONGODB_AVAILABLE = False
    print("Warning: MongoDB client not available. Install pymongo to enable MongoDB storage.")

# Path to the native VMAF tool (built from this repository)
SCRIPT_DIR = Path(__file__).parent.resolve()
VMAF_TOOL = SCRIPT_DIR.parent / "libvmaf" / "build" / "tools" / "vmaf"

# Fallback to system FFmpeg path
FFMPEG_PATH = os.environ.get("FFMPEG_PATH", "/opt/homebrew/bin/ffmpeg")
FFPROBE_PATH = os.environ.get("FFPROBE_PATH", "/opt/homebrew/bin/ffprobe")


class VMAFCalculator:
    """Calculate VMAF scores between reference and distorted videos."""

    # Available VMAF models
    MODELS = {
        "vmaf_v0.6.1": "version=vmaf_v0.6.1",
        "vmaf_4k": "version=vmaf_4k_v0.6.1",
        "vmaf_b": "version=vmaf_b_v0.6.3",
        "vmaf_phone": "version=vmaf_v0.6.1",  # Uses v0.6.1 with phone transform
    }

    # Phone model transformation parameters (from vmaf_v0.6.1.json)
    # Formula: y_out = p0 + p1 * y_in + p2 * y_in^2
    PHONE_TRANSFORM = {
        "p0": 1.70674692,
        "p1": 1.72643844,
        "p2": -0.00705305,
    }

    def __init__(
        self,
        reference_path: str,
        distorted_path: str,
        output_path: Optional[str] = None,
        model: str = "vmaf_v0.6.1",
        threads: int = 0,
        verbose: bool = False,
        # MongoDB parameters (optional)
        mongodb_uri: Optional[str] = None,
        mongodb_enabled: bool = False,
        show_metadata: Optional[Dict[str, Any]] = None,
    ):
        self.reference_path = reference_path
        self.distorted_path = distorted_path
        self.output_path = output_path or "vmaf_results.json"
        self.model = self.MODELS.get(model, f"version={model}")
        self.model_name = model
        self.use_phone_transform = (model == "vmaf_phone")
        self.threads = threads if threads > 0 else os.cpu_count() or 4
        self.verbose = verbose
        self.temp_dir = None
        self._temp_files = []

        # MongoDB settings
        self.mongodb_enabled = mongodb_enabled and MONGODB_AVAILABLE
        self.mongodb_uri = mongodb_uri
        self.show_metadata = show_metadata or {}
        self.mongo_client = None

        if mongodb_enabled and not MONGODB_AVAILABLE:
            print("Warning: MongoDB storage requested but pymongo not installed.")

    def _find_ffmpeg(self) -> str:
        """Find FFmpeg executable."""
        # Check common locations
        locations = [
            FFMPEG_PATH,
            "/opt/homebrew/bin/ffmpeg",
            "/usr/local/bin/ffmpeg",
            "/usr/bin/ffmpeg",
            "ffmpeg",
        ]
        for loc in locations:
            try:
                result = subprocess.run(
                    [loc, "-version"],
                    capture_output=True,
                    text=True,
                )
                if result.returncode == 0:
                    return loc
            except FileNotFoundError:
                continue
        raise FileNotFoundError("FFmpeg not found. Please install FFmpeg.")

    def _find_ffprobe(self) -> str:
        """Find FFprobe executable."""
        locations = [
            FFPROBE_PATH,
            "/opt/homebrew/bin/ffprobe",
            "/usr/local/bin/ffprobe",
            "/usr/bin/ffprobe",
            "ffprobe",
        ]
        for loc in locations:
            try:
                result = subprocess.run(
                    [loc, "-version"],
                    capture_output=True,
                    text=True,
                )
                if result.returncode == 0:
                    return loc
            except FileNotFoundError:
                continue
        raise FileNotFoundError("FFprobe not found. Please install FFmpeg.")

    def _check_dependencies(self) -> bool:
        """Check if all required tools are available."""
        try:
            self.ffmpeg = self._find_ffmpeg()
            self.ffprobe = self._find_ffprobe()
            print(f"Using FFmpeg: {self.ffmpeg}")
        except FileNotFoundError as e:
            print(f"ERROR: {e}")
            return False

        # Check VMAF tool
        if not VMAF_TOOL.exists():
            print(f"ERROR: VMAF tool not found at {VMAF_TOOL}")
            print("Please build libvmaf first:")
            print("  cd libvmaf && meson setup build --buildtype release && ninja -C build")
            return False

        print(f"Using VMAF tool: {VMAF_TOOL}")
        return True

    def _is_m3u8(self, path: str) -> bool:
        """Check if the path is an M3U8 stream."""
        return path.endswith(".m3u8") or "m3u8" in path.lower()

    def _is_url(self, path: str) -> bool:
        """Check if the path is a URL."""
        return path.startswith("http://") or path.startswith("https://")

    def _get_video_info(self, video_path: str) -> Dict[str, Any]:
        """Get video metadata using FFprobe."""
        cmd = [
            self.ffprobe,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            video_path,
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            data = json.loads(result.stdout)

            # Find video stream
            video_stream = None
            for stream in data.get("streams", []):
                if stream.get("codec_type") == "video":
                    video_stream = stream
                    break

            if not video_stream:
                return {}

            # Parse frame rate safely
            fps_str = video_stream.get("r_frame_rate", "0/1")
            try:
                if "/" in fps_str:
                    num, den = fps_str.split("/")
                    fps = float(num) / float(den) if float(den) != 0 else 0
                else:
                    fps = float(fps_str)
            except (ValueError, ZeroDivisionError):
                fps = 0

            return {
                "width": int(video_stream.get("width", 0)),
                "height": int(video_stream.get("height", 0)),
                "fps": round(fps, 3),
                "duration": float(data.get("format", {}).get("duration", 0)),
                "codec": video_stream.get("codec_name", "unknown"),
                "pix_fmt": video_stream.get("pix_fmt", "unknown"),
                "bitrate": int(data.get("format", {}).get("bit_rate", 0)),
            }
        except (subprocess.CalledProcessError, json.JSONDecodeError, Exception) as e:
            if self.verbose:
                print(f"Warning: Could not get video info: {e}")
            return {}

    def _download_m3u8(self, m3u8_url: str) -> str:
        """Download M3U8 stream to a temporary file."""
        if self.temp_dir is None:
            self.temp_dir = tempfile.mkdtemp(prefix="vmaf_")

        output_file = os.path.join(self.temp_dir, "distorted.mp4")
        self._temp_files.append(output_file)

        print(f"Downloading M3U8 stream: {m3u8_url}")

        cmd = [
            self.ffmpeg,
            "-y",
            "-i", m3u8_url,
            "-c", "copy",
            output_file,
        ]

        if self.verbose:
            print(f"Running: {' '.join(cmd)}")

        try:
            process = subprocess.Popen(
                cmd,
                stderr=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
            )

            # Show progress
            for line in process.stderr:
                if self.verbose:
                    print(line.strip())
                elif "time=" in line:
                    print(f"\r  {line.strip()[:60]}", end="", flush=True)

            process.wait()
            print()

            if process.returncode != 0:
                raise subprocess.CalledProcessError(process.returncode, cmd)

            print(f"Downloaded to: {output_file}")
            return output_file
        except subprocess.CalledProcessError as e:
            print(f"ERROR: Failed to download M3U8 stream: {e}")
            raise

    def _convert_to_y4m(self, input_path: str, name: str, target_width: int, target_height: int) -> str:
        """Convert video to Y4M format for VMAF tool."""
        if self.temp_dir is None:
            self.temp_dir = tempfile.mkdtemp(prefix="vmaf_")

        output_file = os.path.join(self.temp_dir, f"{name}.y4m")
        self._temp_files.append(output_file)

        print(f"Converting {name} to Y4M format...")

        cmd = [
            self.ffmpeg,
            "-y",
            "-i", input_path,
            "-vf", f"scale={target_width}:{target_height}:flags=bicubic",
            "-pix_fmt", "yuv420p",
            "-f", "yuv4mpegpipe",
            output_file,
        ]

        if self.verbose:
            print(f"Running: {' '.join(cmd)}")

        try:
            process = subprocess.Popen(
                cmd,
                stderr=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
            )

            for line in process.stderr:
                if self.verbose:
                    print(line.strip())
                elif "frame=" in line:
                    print(f"\r  {line.strip()[:60]}", end="", flush=True)

            process.wait()
            print()

            if process.returncode != 0:
                raise subprocess.CalledProcessError(process.returncode, cmd)

            return output_file
        except subprocess.CalledProcessError as e:
            print(f"ERROR: Failed to convert video: {e}")
            raise

    def _run_vmaf(self, reference_y4m: str, distorted_y4m: str) -> Dict[str, Any]:
        """Run VMAF comparison using the native VMAF tool."""
        if self.temp_dir is None:
            self.temp_dir = tempfile.mkdtemp(prefix="vmaf_")

        vmaf_log = os.path.join(self.temp_dir, "vmaf_output.json")
        self._temp_files.append(vmaf_log)

        cmd = [
            str(VMAF_TOOL),
            "--reference", reference_y4m,
            "--distorted", distorted_y4m,
            "--model", self.model,
            "--output", vmaf_log,
            "--json",
            "--threads", str(self.threads),
            "--feature", "psnr",
            "--feature", "float_ssim",
        ]

        print(f"\nCalculating VMAF score (using {self.threads} threads)...")
        if self.verbose:
            print(f"Running: {' '.join(cmd)}")

        try:
            process = subprocess.Popen(
                cmd,
                stderr=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
            )

            # Capture output
            stdout, stderr = process.communicate()

            if self.verbose:
                if stdout:
                    print(stdout)
                if stderr:
                    print(stderr)

            if process.returncode != 0:
                print(f"VMAF tool stderr: {stderr}")
                raise subprocess.CalledProcessError(process.returncode, cmd)

            # Read VMAF results
            with open(vmaf_log, "r") as f:
                vmaf_data = json.load(f)

            return vmaf_data

        except subprocess.CalledProcessError as e:
            print(f"ERROR: VMAF calculation failed: {e}")
            raise

    def _apply_phone_transform(self, score: float) -> float:
        """Apply phone model transformation to VMAF score.

        The phone model boosts scores because on smaller screens viewed
        at closer distances, artifacts are less perceptible.

        Formula: y_out = p0 + p1 * y_in + p2 * y_in^2
        With constraint: output >= input (out_gte_in)
        """
        p0 = self.PHONE_TRANSFORM["p0"]
        p1 = self.PHONE_TRANSFORM["p1"]
        p2 = self.PHONE_TRANSFORM["p2"]

        transformed = p0 + p1 * score + p2 * score * score
        # Apply out_gte_in constraint: output must be >= input
        transformed = max(transformed, score)
        # Clip to valid range
        transformed = min(max(transformed, 0), 100)

        return transformed

    def _calculate_median(self, values: list) -> float:
        """Calculate median of a list of values."""
        if not values:
            return 0
        sorted_values = sorted(values)
        n = len(sorted_values)
        mid = n // 2
        if n % 2 == 0:
            return (sorted_values[mid - 1] + sorted_values[mid]) / 2
        else:
            return sorted_values[mid]

    def _calculate_segment_scores(self, frames: list, fps: float, segment_duration: float = 3.0) -> list:
        """Calculate VMAF scores for each time segment (default 3 seconds).

        Returns list of {time_start, time_end, median_score, mean_score, min_score, max_score}
        """
        if not frames or fps <= 0:
            return []

        frames_per_segment = int(fps * segment_duration)
        if frames_per_segment < 1:
            frames_per_segment = 1

        segments = []
        total_frames = len(frames)

        for i in range(0, total_frames, frames_per_segment):
            segment_frames = frames[i:i + frames_per_segment]
            segment_scores = [f.get("metrics", {}).get("vmaf", 0) for f in segment_frames]

            if segment_scores:
                time_start = i / fps
                time_end = min((i + len(segment_frames)) / fps, total_frames / fps)

                # Apply phone transformation if needed
                if self.use_phone_transform:
                    segment_scores = [self._apply_phone_transform(s) for s in segment_scores]

                median_score = self._calculate_median(segment_scores)
                mean_score = sum(segment_scores) / len(segment_scores)

                segments.append({
                    "time_start": round(time_start, 2),
                    "time_end": round(time_end, 2),
                    "time_label": f"{int(time_start)}s",
                    "median": round(median_score, 2),
                    "mean": round(mean_score, 2),
                    "min": round(min(segment_scores), 2),
                    "max": round(max(segment_scores), 2),
                    "frame_count": len(segment_scores),
                })

        return segments

    def _extract_metrics(self, vmaf_data: Dict, fps: float = 30.0) -> Dict[str, Any]:
        """Extract key metrics from VMAF output."""
        pooled = vmaf_data.get("pooled_metrics", {})

        vmaf_mean = pooled.get("vmaf", {}).get("mean", 0)
        vmaf_min = pooled.get("vmaf", {}).get("min", 0)
        vmaf_max = pooled.get("vmaf", {}).get("max", 0)
        vmaf_harmonic = pooled.get("vmaf", {}).get("harmonic_mean", 0)

        # Calculate median from per-frame scores
        frames = vmaf_data.get("frames", [])
        frame_scores = [f.get("metrics", {}).get("vmaf", 0) for f in frames]
        vmaf_median = self._calculate_median(frame_scores)

        # Calculate segment scores (every 3 seconds)
        segment_scores = self._calculate_segment_scores(frames, fps, segment_duration=3.0)

        # Apply phone transformation if using phone model
        if self.use_phone_transform:
            vmaf_mean = self._apply_phone_transform(vmaf_mean)
            vmaf_min = self._apply_phone_transform(vmaf_min)
            vmaf_max = self._apply_phone_transform(vmaf_max)
            vmaf_harmonic = self._apply_phone_transform(vmaf_harmonic)
            vmaf_median = self._apply_phone_transform(vmaf_median)

        metrics = {
            "vmaf": {
                "score": vmaf_median,  # Default score is median (change to vmaf_mean if needed)
                "mean": vmaf_mean,
                "median": vmaf_median,
                "harmonic_mean": vmaf_harmonic,
                "min": vmaf_min,
                "max": vmaf_max,
                "segments": segment_scores,  # 3-second segment scores for graphing
            },
            "psnr": {
                "y": pooled.get("psnr_y", {}).get("mean", 0),
                "cb": pooled.get("psnr_cb", {}).get("mean", 0),
                "cr": pooled.get("psnr_cr", {}).get("mean", 0),
            },
            "ssim": pooled.get("float_ssim", {}).get("mean", 0),
        }

        return metrics

    def _cleanup(self):
        """Clean up temporary files."""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
            self.temp_dir = None

    def _store_to_mongodb(self, result: Dict[str, Any]) -> Optional[str]:
        """Store VMAF results to MongoDB.

        Args:
            result: The VMAF calculation result dictionary

        Returns:
            Document ID if successful, None otherwise
        """
        if not self.mongodb_enabled or not self.mongodb_uri:
            return None

        try:
            # Initialize MongoDB client if not already done
            if self.mongo_client is None:
                self.mongo_client = VMAFMongoDBClient(self.mongodb_uri)
                print(f"Connected to MongoDB")

            # Extract required fields from metadata and result
            s3_link_name = self.show_metadata.get("s3_link_name", self.distorted_path)
            show_title = self.show_metadata.get("show_title", "Unknown")
            episode_number = self.show_metadata.get("episode_number", 0)
            show_id = self.show_metadata.get("show_id", "unknown")
            trail_name = self.show_metadata.get("trail_name", "default")
            m3u8_link = self.show_metadata.get("m3u8_link")
            codec = self.show_metadata.get("codec")

            # Extract bitrate and resolution from result
            dist_info = result.get("distorted", {}).get("info", {})
            trail_bitrate = dist_info.get("bitrate", 0)
            resolution = f"{dist_info.get('width', 0)}x{dist_info.get('height', 0)}"

            # Extract VMAF score
            vmaf_score = result.get("metrics", {}).get("vmaf", {}).get("score", 0)

            # Insert to MongoDB
            doc_id = self.mongo_client.insert_vmaf_score(
                s3_link_name=s3_link_name,
                show_title=show_title,
                episode_number=episode_number,
                show_id=show_id,
                trail_name=trail_name,
                trail_bitrate=trail_bitrate,
                resolution=resolution,
                vmaf_score=vmaf_score,
                m3u8_link=m3u8_link,
                codec=codec
            )

            if doc_id:
                print(f"✓ VMAF score stored to MongoDB (ID: {doc_id})")
            else:
                print("⚠ VMAF score not stored (possible duplicate)")

            return doc_id

        except Exception as e:
            print(f"ERROR storing to MongoDB: {e}")
            if self.verbose:
                import traceback
                traceback.print_exc()
            return None

    def _close_mongodb(self):
        """Close MongoDB connection if open."""
        if self.mongo_client:
            try:
                self.mongo_client.close()
                self.mongo_client = None
            except Exception as e:
                if self.verbose:
                    print(f"Warning: Error closing MongoDB connection: {e}")

    def calculate(self) -> Dict[str, Any]:
        """Run the full VMAF calculation pipeline."""
        try:
            # Check dependencies
            if not self._check_dependencies():
                sys.exit(1)

            # Handle M3U8 streams
            distorted = self.distorted_path
            if self._is_m3u8(distorted) or (self._is_url(distorted) and "m3u8" in distorted):
                distorted = self._download_m3u8(distorted)

            # Get video information
            print("\nAnalyzing videos...")
            ref_info = self._get_video_info(self.reference_path)
            dist_info = self._get_video_info(distorted)

            print(f"  Reference: {ref_info.get('width')}x{ref_info.get('height')} @ {ref_info.get('fps')} fps")
            print(f"  Distorted: {dist_info.get('width')}x{dist_info.get('height')} @ {dist_info.get('fps')} fps")

            if self.verbose:
                print(f"  Reference full info: {ref_info}")
                print(f"  Distorted full info: {dist_info}")

            # Use reference dimensions for comparison
            target_width = ref_info.get("width", 1920)
            target_height = ref_info.get("height", 1080)

            # Convert videos to Y4M format
            print("\nPreparing videos for comparison...")
            ref_y4m = self._convert_to_y4m(self.reference_path, "reference", target_width, target_height)
            dist_y4m = self._convert_to_y4m(distorted, "distorted", target_width, target_height)

            # Run VMAF
            vmaf_data = self._run_vmaf(ref_y4m, dist_y4m)

            # Extract metrics (pass fps for segment calculation)
            fps = ref_info.get("fps", 30.0)
            metrics = self._extract_metrics(vmaf_data, fps=fps)

            # Calculate bitrate analysis
            ref_bitrate = ref_info.get("bitrate", 0)
            dist_bitrate = dist_info.get("bitrate", 0)
            bitrate_analysis = {}

            # Calculate pixels
            ref_pixels = ref_info.get("width", 0) * ref_info.get("height", 0)
            dist_pixels = dist_info.get("width", 0) * dist_info.get("height", 0)
            ref_fps = ref_info.get("fps", 30) or 30
            dist_fps = dist_info.get("fps", 30) or 30

            if ref_bitrate and dist_bitrate:
                ref_mbps = ref_bitrate / 1_000_000
                dist_mbps = dist_bitrate / 1_000_000
                reduction = ((ref_bitrate - dist_bitrate) / ref_bitrate) * 100
                vmaf_score = metrics["vmaf"]["score"]
                efficiency = vmaf_score / dist_mbps if dist_mbps > 0 else 0

                # Calculate BPP (bits per pixel per frame)
                ref_bpp = ref_bitrate / (ref_pixels * ref_fps) if ref_pixels > 0 else 0
                dist_bpp = dist_bitrate / (dist_pixels * dist_fps) if dist_pixels > 0 else 0

                # BPP quality rating
                if dist_bpp >= 0.10:
                    bpp_quality = "High"
                elif dist_bpp >= 0.05:
                    bpp_quality = "Good"
                elif dist_bpp >= 0.03:
                    bpp_quality = "Low"
                else:
                    bpp_quality = "Very Low"

                bitrate_analysis = {
                    "reference_mbps": round(ref_mbps, 2),
                    "distorted_mbps": round(dist_mbps, 2),
                    "reduction_percent": round(reduction, 1),
                    "efficiency_vmaf_per_mbps": round(efficiency, 1),
                    "savings_mbps": round(ref_mbps - dist_mbps, 2),
                    "reference_bpp": round(ref_bpp, 6),
                    "distorted_bpp": round(dist_bpp, 6),
                    "bpp_quality": bpp_quality,
                }

            # Build result
            result = {
                "timestamp": datetime.now().isoformat(),
                "reference": {
                    "path": self.reference_path,
                    "info": ref_info,
                },
                "distorted": {
                    "path": self.distorted_path,
                    "info": dist_info,
                },
                "model": self.model_name,
                "metrics": metrics,
                "bitrate_analysis": bitrate_analysis,
                "frame_count": len(vmaf_data.get("frames", [])),
            }

            # Save results to JSON file
            with open(self.output_path, "w") as f:
                json.dump(result, f, indent=2)

            print(f"\nResults saved to: {self.output_path}")

            # Store to MongoDB if enabled
            if self.mongodb_enabled:
                self._store_to_mongodb(result)

            return result

        finally:
            self._cleanup()
            self._close_mongodb()

    def print_summary(self, result: Dict[str, Any]):
        """Print a summary of the results."""
        metrics = result.get("metrics", {})
        vmaf = metrics.get("vmaf", {})
        psnr = metrics.get("psnr", {})
        ssim = metrics.get("ssim", 0)

        # Get bitrate info
        ref_info = result.get("reference", {}).get("info", {})
        dist_info = result.get("distorted", {}).get("info", {})
        ref_bitrate = ref_info.get("bitrate", 0)
        dist_bitrate = dist_info.get("bitrate", 0)

        print("\n" + "=" * 60)
        print("VMAF QUALITY ASSESSMENT RESULTS")
        print("=" * 60)
        print(f"\nReference: {result['reference']['path']}")
        print(f"Distorted: {result['distorted']['path']}")
        print(f"Model: {result['model']}")
        print(f"Frames analyzed: {result['frame_count']}")

        # Bitrate Analysis Section
        print("\n" + "-" * 60)
        print("BITRATE ANALYSIS")
        print("-" * 60)

        ref_mbps = ref_bitrate / 1_000_000 if ref_bitrate else 0
        dist_mbps = dist_bitrate / 1_000_000 if dist_bitrate else 0

        print(f"Reference Bitrate:  {ref_mbps:.2f} Mbps")
        print(f"Distorted Bitrate:  {dist_mbps:.2f} Mbps")

        if ref_bitrate and dist_bitrate:
            reduction = ((ref_bitrate - dist_bitrate) / ref_bitrate) * 100
            print(f"Bitrate Reduction:  {reduction:.1f}%")

            # Calculate efficiency (VMAF points per Mbps)
            score = vmaf.get("score", 0)
            if dist_mbps > 0:
                efficiency = score / dist_mbps
                print(f"Encoding Efficiency: {efficiency:.1f} VMAF/Mbps")

        # Quality Metrics Section
        print("\n" + "-" * 60)
        print("QUALITY METRICS")
        print("-" * 60)
        print(f"VMAF Score (Median):  {vmaf.get('score', 0):.2f} (0-100, higher is better)")
        print(f"VMAF Mean:            {vmaf.get('mean', 0):.2f}")
        print(f"VMAF Harmonic Mean:   {vmaf.get('harmonic_mean', 0):.2f}")
        print(f"  Min:                {vmaf.get('min', 0):.2f}  ⚠️ Check if too low")
        print(f"  Max:                {vmaf.get('max', 0):.2f}")
        print(f"  Range:              {vmaf.get('max', 0) - vmaf.get('min', 0):.2f}  (high range = inconsistent quality)")
        print(f"PSNR (Y):             {psnr.get('y', 0):.2f} dB  (>40 = excellent, >35 = good)")
        print(f"SSIM:                 {ssim:.4f}  (>0.95 = excellent, >0.90 = good)")

        # Resolution comparison
        print("\n" + "-" * 60)
        print("RESOLUTION ANALYSIS")
        print("-" * 60)
        print(f"Reference:  {ref_info.get('width', 0)}x{ref_info.get('height', 0)} @ {ref_info.get('fps', 0)} fps")
        print(f"Distorted:  {dist_info.get('width', 0)}x{dist_info.get('height', 0)} @ {dist_info.get('fps', 0)} fps")

        # Check for potential issues
        if ref_info.get('fps', 0) != dist_info.get('fps', 0):
            print(f"  ⚠️  FPS MISMATCH - This may affect VMAF accuracy!")

        ref_pixels = ref_info.get('width', 0) * ref_info.get('height', 0)
        dist_pixels = dist_info.get('width', 0) * dist_info.get('height', 0)
        if ref_pixels > 0 and dist_pixels > 0:
            scale_ratio = dist_pixels / ref_pixels
            if scale_ratio < 0.5:
                print(f"  ⚠️  Distorted is {scale_ratio*100:.0f}% of reference resolution - significant downscale")

        # Bits Per Pixel Analysis
        print("\n" + "-" * 60)
        print("BITS PER PIXEL (BPP) ANALYSIS")
        print("-" * 60)

        ref_fps = ref_info.get('fps', 30) or 30
        dist_fps = dist_info.get('fps', 30) or 30

        # Reference BPP
        if ref_pixels > 0 and ref_bitrate > 0:
            ref_bpp = ref_bitrate / (ref_pixels * ref_fps)
            print(f"Reference BPP:   {ref_bpp:.4f} bits/pixel/frame")
        else:
            ref_bpp = 0
            print(f"Reference BPP:   N/A")

        # Distorted BPP
        if dist_pixels > 0 and dist_bitrate > 0:
            dist_bpp = dist_bitrate / (dist_pixels * dist_fps)
            print(f"Distorted BPP:   {dist_bpp:.4f} bits/pixel/frame")

            # BPP Quality Assessment
            print(f"\n  BPP Quality Guide:")
            print(f"    > 0.10 BPP = High quality (minimal compression)")
            print(f"    0.05-0.10 = Good quality (typical streaming)")
            print(f"    0.03-0.05 = Acceptable (aggressive compression)")
            print(f"    < 0.03 BPP = Low quality (very aggressive)")

            if dist_bpp >= 0.10:
                print(f"\n  ✅ BPP is HIGH ({dist_bpp:.4f}) - Good bitrate allocation")
            elif dist_bpp >= 0.05:
                print(f"\n  ✅ BPP is GOOD ({dist_bpp:.4f}) - Typical for streaming")
            elif dist_bpp >= 0.03:
                print(f"\n  ⚠️  BPP is LOW ({dist_bpp:.4f}) - May see artifacts in complex scenes")
            else:
                print(f"\n  ❌ BPP is VERY LOW ({dist_bpp:.4f}) - Quality likely compromised")

            # VMAF per BPP efficiency
            vmaf_score = vmaf.get('score', 0)
            if dist_bpp > 0:
                vmaf_per_bpp = vmaf_score / (dist_bpp * 1000)
                print(f"\n  VMAF Efficiency: {vmaf_per_bpp:.2f} VMAF per 0.001 BPP")
        else:
            print(f"Distorted BPP:   N/A")

        # Quality interpretation
        score = vmaf.get("score", 0)
        if score >= 93:
            quality = "Excellent - Virtually indistinguishable from reference"
            quality_color = "🟢"
        elif score >= 80:
            quality = "Good - Minor perceptible differences"
            quality_color = "🟢"
        elif score >= 70:
            quality = "Fair - Noticeable quality degradation"
            quality_color = "🟡"
        elif score >= 50:
            quality = "Poor - Significant quality loss"
            quality_color = "🟠"
        else:
            quality = "Bad - Severe quality degradation"
            quality_color = "🔴"

        print("\n" + "-" * 60)
        print("ASSESSMENT")
        print("-" * 60)
        print(f"Quality: {quality_color} {quality}")

        # Bitrate recommendation
        if ref_bitrate and dist_bitrate:
            self._print_bitrate_recommendation(score, ref_mbps, dist_mbps, result['model'])

        print("=" * 60)

    def _print_bitrate_recommendation(self, vmaf_score: float, ref_mbps: float, dist_mbps: float, model: str):
        """Print bitrate recommendations based on VMAF score."""
        reduction = ((ref_mbps - dist_mbps) / ref_mbps) * 100 if ref_mbps > 0 else 0

        print(f"\nBitrate Recommendation:")

        # Different thresholds for phone vs TV
        is_phone = "phone" in model.lower()

        if is_phone:
            # Phone viewing - can tolerate lower bitrates
            if vmaf_score >= 93:
                if reduction < 50:
                    print(f"  ✓ Quality is excellent. You could potentially reduce bitrate further")
                    print(f"    for more bandwidth savings while maintaining good phone quality.")
                else:
                    print(f"  ✓ Excellent quality at {reduction:.0f}% bitrate reduction. Optimal encoding!")
            elif vmaf_score >= 80:
                print(f"  ✓ Good quality for phone viewing at {dist_mbps:.2f} Mbps.")
                print(f"    This bitrate is suitable for mobile streaming.")
            elif vmaf_score >= 70:
                print(f"  ⚠ Fair quality. Consider increasing bitrate slightly for better experience.")
            else:
                print(f"  ✗ Quality too low. Increase bitrate to at least {dist_mbps * 1.5:.2f} Mbps.")
        else:
            # TV/Laptop viewing - needs higher quality
            if vmaf_score >= 93:
                print(f"  ✓ Excellent quality! Bitrate of {dist_mbps:.2f} Mbps is sufficient.")
            elif vmaf_score >= 80:
                print(f"  ✓ Good quality. Current bitrate is acceptable for most viewers.")
            elif vmaf_score >= 70:
                print(f"  ⚠ Consider increasing bitrate to ~{dist_mbps * 1.3:.2f} Mbps for better quality.")
            else:
                print(f"  ✗ Quality too low for TV viewing. Recommend at least {dist_mbps * 1.8:.2f} Mbps.")

        # Suggested bitrate ladder for phone streaming
        if is_phone:
            print(f"\n  Suggested Phone Bitrate Ladder (for adaptive streaming):")
            print(f"    1080p: 2.5-4.0 Mbps  (VMAF target: 90+)")
            print(f"    720p:  1.5-2.5 Mbps  (VMAF target: 90+)")
            print(f"    480p:  0.8-1.5 Mbps  (VMAF target: 85+)")
            print(f"    360p:  0.4-0.8 Mbps  (VMAF target: 80+)")


def main():
    parser = argparse.ArgumentParser(
        description="VMAF Calculator - Compare video quality between reference and distorted videos",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Compare local MP4 files
  python vmaf_calculator.py -r original.mp4 -d transcoded.mp4

  # Compare MP4 against M3U8 stream from GCP
  python vmaf_calculator.py -r original.mp4 -d https://storage.googleapis.com/bucket/video.m3u8

  # Use PHONE model for mobile viewing (recommended for phone destinations)
  python vmaf_calculator.py -r ref.mp4 -d dist.mp4 -m vmaf_phone

  # Use 4K model for 4K content
  python vmaf_calculator.py -r ref.mp4 -d dist.mp4 -m vmaf_4k

Model Selection:
  vmaf_v0.6.1  - Default model for HD content on TV/laptop (3H viewing distance)
  vmaf_4k      - Optimized for 4K/UHD content on 4K TV (1.5H viewing distance)
  vmaf_phone   - For mobile phone viewing (closer distance, smaller screen)
  vmaf_b       - Improved accuracy model

Quality Score Interpretation:
  93-100: Excellent (indistinguishable from reference)
  80-92:  Good (minor differences)
  70-79:  Fair (noticeable degradation)
  50-69:  Poor (significant quality loss)
  0-49:   Bad (severe degradation)

Note: Phone model scores are typically HIGHER than TV model for the same video,
because artifacts are less visible on smaller screens at closer viewing distances.
        """,
    )

    parser.add_argument(
        "-r", "--reference",
        required=True,
        help="Path to reference video (original MP4)",
    )
    parser.add_argument(
        "-d", "--distorted",
        required=True,
        help="Path or URL to distorted video (M3U8 stream or MP4)",
    )
    parser.add_argument(
        "-o", "--output",
        default="vmaf_results.json",
        help="Output JSON file path (default: vmaf_results.json)",
    )
    parser.add_argument(
        "-m", "--model",
        choices=["vmaf_v0.6.1", "vmaf_4k", "vmaf_b", "vmaf_phone"],
        default="vmaf_v0.6.1",
        help="VMAF model to use: vmaf_v0.6.1 (default/HD), vmaf_4k (4K content), vmaf_phone (mobile viewing)",
    )
    parser.add_argument(
        "-t", "--threads",
        type=int,
        default=0,
        help="Number of threads (default: 0 = auto)",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output",
    )

    args = parser.parse_args()

    # Validate reference file exists
    if not os.path.exists(args.reference):
        print(f"ERROR: Reference file not found: {args.reference}")
        sys.exit(1)

    # Validate distorted file (if local)
    if not args.distorted.startswith("http") and not os.path.exists(args.distorted):
        print(f"ERROR: Distorted file not found: {args.distorted}")
        sys.exit(1)

    # Run calculator
    calculator = VMAFCalculator(
        reference_path=args.reference,
        distorted_path=args.distorted,
        output_path=args.output,
        model=args.model,
        threads=args.threads,
        verbose=args.verbose,
    )

    result = calculator.calculate()
    calculator.print_summary(result)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Example: VMAF Calculator with MongoDB Integration

This script demonstrates how to calculate VMAF scores and automatically
store them in MongoDB with show metadata.
"""

import sys
from pathlib import Path

# Add vmaf_calculator to path
sys.path.insert(0, str(Path(__file__).parent / "vmaf_calculator"))

from vmaf_calculator import VMAFCalculator

# MongoDB connection URI
MONGO_URI = 'mongodb+srv://chai-shots-prod:wwCuI7ThUjIemQD1@prodcluster.mfhti8.mongodb.net/master?retryWrites=true&w=majority'


def example_with_mongodb():
    """Example: Calculate VMAF and store to MongoDB"""

    # Show metadata for MongoDB storage
    show_metadata = {
        "s3_link_name": "s3://chai-shots-videos/shows/breaking-bad/s01e01.mp4",
        "show_title": "Breaking Bad",
        "episode_number": 1,
        "show_id": "bb_001",
        "trail_name": "1080p_high_quality",
    }

    # Initialize calculator with MongoDB enabled
    calculator = VMAFCalculator(
        reference_path="/path/to/reference_video.mp4",
        distorted_path="/path/to/transcoded_video.mp4",
        output_path="vmaf_results.json",
        model="vmaf_phone",  # Use phone model for mobile viewing
        mongodb_uri=MONGO_URI,
        mongodb_enabled=True,
        show_metadata=show_metadata,
        verbose=True
    )

    # Calculate VMAF - results will be automatically stored in MongoDB
    result = calculator.calculate()

    # Print summary
    calculator.print_summary(result)

    print("\n" + "=" * 60)
    print("MongoDB Storage:")
    print("=" * 60)
    print(f"Show: {show_metadata['show_title']}")
    print(f"Episode: {show_metadata['episode_number']}")
    print(f"Trail: {show_metadata['trail_name']}")
    print(f"VMAF Score: {result['metrics']['vmaf']['score']:.2f}")
    print(f"Resolution: {result['distorted']['info']['width']}x{result['distorted']['info']['height']}")
    print(f"Bitrate: {result['distorted']['info']['bitrate'] / 1_000_000:.2f} Mbps")
    print("=" * 60)


def example_batch_with_metadata():
    """Example: Batch processing with different metadata for each video"""

    videos = [
        {
            "reference": "/path/to/reference1.mp4",
            "distorted": "/path/to/transcoded1.mp4",
            "metadata": {
                "s3_link_name": "s3://bucket/show1/ep1.mp4",
                "show_title": "Show One",
                "episode_number": 1,
                "show_id": "show_001",
                "trail_name": "720p_medium",
            }
        },
        {
            "reference": "/path/to/reference2.mp4",
            "distorted": "/path/to/transcoded2.mp4",
            "metadata": {
                "s3_link_name": "s3://bucket/show1/ep2.mp4",
                "show_title": "Show One",
                "episode_number": 2,
                "show_id": "show_001",
                "trail_name": "720p_medium",
            }
        }
    ]

    print("Processing multiple videos with MongoDB storage...\n")

    for video in videos:
        print(f"\n{'=' * 60}")
        print(f"Processing: {video['metadata']['show_title']} - Episode {video['metadata']['episode_number']}")
        print('=' * 60)

        calculator = VMAFCalculator(
            reference_path=video["reference"],
            distorted_path=video["distorted"],
            output_path=f"vmaf_ep{video['metadata']['episode_number']}.json",
            model="vmaf_phone",
            mongodb_uri=MONGO_URI,
            mongodb_enabled=True,
            show_metadata=video["metadata"]
        )

        try:
            result = calculator.calculate()
            vmaf_score = result['metrics']['vmaf']['score']
            print(f"✓ Episode {video['metadata']['episode_number']} - VMAF: {vmaf_score:.2f}")
        except Exception as e:
            print(f"✗ Episode {video['metadata']['episode_number']} - Error: {e}")


def example_without_mongodb():
    """Example: Calculate VMAF without MongoDB (traditional usage)"""

    calculator = VMAFCalculator(
        reference_path="/path/to/reference.mp4",
        distorted_path="/path/to/distorted.mp4",
        output_path="vmaf_results.json",
        model="vmaf_v0.6.1",
        # MongoDB is disabled by default
    )

    result = calculator.calculate()
    calculator.print_summary(result)


def example_query_stored_results():
    """Example: Query previously stored VMAF results from MongoDB"""
    from mongodb_client import VMAFMongoDBClient

    client = VMAFMongoDBClient(MONGO_URI)

    print("\n=== Querying stored VMAF results ===\n")

    # Get all scores for a show
    show_scores = client.get_vmaf_scores_by_show("bb_001")
    print(f"Found {len(show_scores)} VMAF scores for show 'bb_001':")
    for score in show_scores:
        print(f"  Episode {score['episode_number']} - {score['resolution']} - "
              f"Trail: {score['trail_name']} - VMAF: {score['vmaf_score']:.2f}")

    # Get average VMAF for a specific resolution
    avg_vmaf = client.get_average_vmaf_by_resolution("bb_001", "1920x1080")
    if avg_vmaf:
        print(f"\nAverage VMAF for 1920x1080: {avg_vmaf:.2f}")

    client.close()


if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════╗
║     VMAF Calculator with MongoDB Integration Examples        ║
╚══════════════════════════════════════════════════════════════╝

This script demonstrates different usage patterns:

1. example_with_mongodb() - Single video with MongoDB storage
2. example_batch_with_metadata() - Batch processing with MongoDB
3. example_without_mongodb() - Traditional usage (no MongoDB)
4. example_query_stored_results() - Query stored results

To run these examples, update the file paths in the functions above.
""")

    # Uncomment the example you want to run:
    # example_with_mongodb()
    # example_batch_with_metadata()
    # example_without_mongodb()
    # example_query_stored_results()

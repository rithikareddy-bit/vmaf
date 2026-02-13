"""
Example script demonstrating how to use the VMAFMongoDBClient
to store and retrieve VMAF scores.
"""

from mongodb_client import VMAFMongoDBClient
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# MongoDB connection URI
MONGO_URI = 'mongodb+srv://chai-shots-prod:wwCuI7ThUjIemQD1@prodcluster.mfhti8.mongodb.net/master?retryWrites=true&w=majority'


def main():
    # Initialize MongoDB client
    client = VMAFMongoDBClient(MONGO_URI)

    print("\n=== Example 1: Insert a single VMAF score ===")
    doc_id = client.insert_vmaf_score(
        s3_link_name="s3://chai-shots-videos/shows/breaking-bad/s01e01.mp4",
        show_title="Breaking Bad",
        episode_number=1,
        show_id="bb_001",
        trail_name="1080p_high",
        trail_bitrate=5000000,
        resolution="1920x1080",
        vmaf_score=95.8
    )
    print(f"Inserted document ID: {doc_id}")

    print("\n=== Example 2: Bulk insert multiple VMAF scores ===")
    records = [
        {
            "s3_link_name": "s3://chai-shots-videos/shows/breaking-bad/s01e01.mp4",
            "show_title": "Breaking Bad",
            "episode_number": 1,
            "show_id": "bb_001",
            "trail_name": "720p_medium",
            "trail_bitrate": 2500000,
            "resolution": "1280x720",
            "vmaf_score": 88.5
        },
        {
            "s3_link_name": "s3://chai-shots-videos/shows/breaking-bad/s01e01.mp4",
            "show_title": "Breaking Bad",
            "episode_number": 1,
            "show_id": "bb_001",
            "trail_name": "480p_low",
            "trail_bitrate": 1000000,
            "resolution": "854x480",
            "vmaf_score": 75.2
        },
        {
            "s3_link_name": "s3://chai-shots-videos/shows/breaking-bad/s01e02.mp4",
            "show_title": "Breaking Bad",
            "episode_number": 2,
            "show_id": "bb_001",
            "trail_name": "1080p_high",
            "trail_bitrate": 5000000,
            "resolution": "1920x1080",
            "vmaf_score": 96.1
        }
    ]

    result = client.bulk_insert_vmaf_scores(records)
    print(f"Bulk insert result: {result}")

    print("\n=== Example 3: Retrieve all VMAF scores for a show ===")
    scores = client.get_vmaf_scores_by_show("bb_001")
    for score in scores:
        print(f"  Episode {score['episode_number']} - {score['resolution']} - "
              f"VMAF: {score['vmaf_score']}")

    print("\n=== Example 4: Retrieve VMAF scores for a specific episode ===")
    episode_scores = client.get_vmaf_scores_by_episode("bb_001", 1)
    print(f"Episode 1 has {len(episode_scores)} VMAF scores:")
    for score in episode_scores:
        print(f"  {score['trail_name']} ({score['resolution']}): {score['vmaf_score']}")

    print("\n=== Example 5: Calculate average VMAF for a resolution ===")
    avg_vmaf = client.get_average_vmaf_by_resolution("bb_001", "1920x1080")
    if avg_vmaf:
        print(f"Average VMAF for 1920x1080: {avg_vmaf:.2f}")

    print("\n=== Example 6: Update a VMAF score ===")
    updated = client.update_vmaf_score(
        show_id="bb_001",
        episode_number=1,
        trail_name="1080p_high",
        resolution="1920x1080",
        vmaf_score=96.5
    )
    print(f"Update successful: {updated}")

    print("\n=== Example 7: Delete VMAF scores ===")
    # Uncomment to delete:
    # deleted_count = client.delete_vmaf_scores("bb_001", episode_number=2)
    # print(f"Deleted {deleted_count} records")

    # Close connection
    client.close()
    print("\n=== Connection closed ===")


if __name__ == "__main__":
    main()

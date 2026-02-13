#!/usr/bin/env python3
"""
Quick test to verify MongoDB integration is working
"""

from mongodb_client import VMAFMongoDBClient

MONGO_URI = 'mongodb+srv://chai-shots-prod:wwCuI7ThUjIemQD1@prodcluster.mfhti8.mongodb.net/master?retryWrites=true&w=majority'

def test_connection():
    """Test MongoDB connection and collection setup"""
    print("=" * 60)
    print("MongoDB Integration Test")
    print("=" * 60)

    try:
        # Connect to MongoDB
        print("\n1. Connecting to MongoDB...")
        client = VMAFMongoDBClient(MONGO_URI)
        print("   ✓ Connected successfully")

        # Check collection
        print("\n2. Checking vmaf_scores collection...")
        count = client.collection.count_documents({})
        print(f"   ✓ Collection exists with {count} documents")

        # Check indexes
        print("\n3. Checking indexes...")
        indexes = list(client.collection.list_indexes())
        print(f"   ✓ Found {len(indexes)} indexes:")
        for idx in indexes:
            print(f"     - {idx['name']}")

        # Query existing data
        print("\n4. Querying existing VMAF scores...")
        sample = list(client.collection.find().limit(3))
        if sample:
            print(f"   ✓ Found {len(sample)} sample records:")
            for doc in sample:
                print(f"     - {doc['show_title']} Ep{doc['episode_number']} "
                      f"({doc['resolution']}) - VMAF: {doc['vmaf_score']:.2f}")
        else:
            print("   ℹ No records found yet")

        # Test insert (will fail if duplicate, which is fine)
        print("\n5. Testing insert operation...")
        doc_id = client.insert_vmaf_score(
            s3_link_name="s3://test/video.mp4",
            show_title="Test Show",
            episode_number=999,
            show_id="test_001",
            trail_name="test_trail",
            trail_bitrate=5000000,
            resolution="1920x1080",
            vmaf_score=95.0
        )
        if doc_id:
            print(f"   ✓ Test insert successful (ID: {doc_id})")
            # Clean up test record
            client.collection.delete_one({"_id": doc_id})
            print("   ✓ Test record cleaned up")
        else:
            print("   ℹ Insert skipped (duplicate)")

        # Test query methods
        print("\n6. Testing query methods...")
        shows = client.collection.distinct("show_id")
        print(f"   ✓ Found {len(shows)} unique shows:")
        for show_id in shows[:5]:  # Show first 5
            scores = client.get_vmaf_scores_by_show(show_id)
            print(f"     - {show_id}: {len(scores)} VMAF scores")

        client.close()

        print("\n" + "=" * 60)
        print("✓ All tests passed! MongoDB integration is ready.")
        print("=" * 60)
        print("\nYou can now run:")
        print("  python run_vmaf.py -r ref.mp4 -d dist.mp4 \\")
        print("    --show-id 'show_001' --show-title 'My Show' --episode 1")
        print("\nVMAF scores will be automatically stored in MongoDB!")
        print("=" * 60)

        return True

    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    test_connection()

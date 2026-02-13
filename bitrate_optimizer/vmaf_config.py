"""
VMAF Calculator Configuration
Configure MongoDB and default settings for VMAF calculations
"""

import os

# MongoDB Configuration
MONGODB_URI = os.environ.get(
    'MONGODB_URI',
    'mongodb+srv://chai-shots-prod:wwCuI7ThUjIemQD1@prodcluster.mfhti8.mongodb.net/master?retryWrites=true&w=majority'
)

# Enable MongoDB storage by default
MONGODB_ENABLED = os.environ.get('MONGODB_ENABLED', 'true').lower() == 'true'

# Default VMAF model
DEFAULT_MODEL = os.environ.get('VMAF_MODEL', 'vmaf_phone')

# Default number of threads (0 = auto-detect)
DEFAULT_THREADS = int(os.environ.get('VMAF_THREADS', '0'))

# Verbose output
VERBOSE = os.environ.get('VMAF_VERBOSE', 'false').lower() == 'true'

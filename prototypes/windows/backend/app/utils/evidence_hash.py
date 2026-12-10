import hashlib
import json
import os
import tempfile
from typing import Optional, Dict, Any
from datetime import datetime

from ..analytics.event_engine import EvidenceHasher  # noqa: E402 F401


def generate_sha256(data: bytes) -> str:
    """Generate SHA-256 hash from bytes data."""
    return hashlib.sha256(data).hexdigest()


def save_evidence_metadata(image_path: str, metadata: Dict[str, Any]) -> str:
    """Save evidence metadata JSON file alongside image."""
    # Use tempdir if image_path doesn't exist, otherwise derive dir
    if os.path.exists(image_path):
        image_dir = os.path.dirname(image_path)
    else:
        image_dir = tempfile.mkdtemp()

    # Ensure .meta suffix for metadata file
    base_name = os.path.splitext(os.path.basename(image_path))[0]
    meta_path = os.path.join(image_dir, f"{base_name}_metadata.json")

    # Compute hash if image exists and has bytes
    evidence_hash = ""
    if os.path.exists(image_path):
        try:
            with open(image_path, 'rb') as f:
                evidence_hash = generate_sha256(f.read())
        except Exception:
            evidence_hash = ""

    metadata_copy = dict(metadata)
    metadata_copy["evidence_hash"] = evidence_hash
    metadata_copy["created_at"] = datetime.utcnow().isoformat()

    with open(meta_path, 'w') as f:
        json.dump(metadata_copy, f, indent=2)

    return meta_path
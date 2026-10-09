import pytest
import os
import json
import tempfile
from app.utils.evidence_hash import generate_sha256, save_evidence_metadata

def test_sha256_hash_consistency():
    data = b"image_data_mock_123"
    hash1 = generate_sha256(data)
    hash2 = generate_sha256(data)
    assert hash1 == hash2
    assert len(hash1) == 64

def test_sha256_hash_different():
    hash1 = generate_sha256(b"data1")
    hash2 = generate_sha256(b"data2")
    assert hash1 != hash2

def test_evidence_metadata_saved():
    with tempfile.TemporaryDirectory() as tmpdir:
        image_path = os.path.join(tmpdir, "event_1.jpg")
        with open(image_path, "wb") as f:
            f.write(b"mock_image_bytes")
            
        metadata = {
            "event_id": "evt_123",
            "camera_id": "cam_01",
            "timestamp": "2026-10-08T10:00:00Z"
        }
        
        meta_path = save_evidence_metadata(image_path, metadata)
        
        assert os.path.exists(meta_path)
        with open(meta_path, "r") as f:
            saved_data = json.load(f)
            
        assert saved_data["event_id"] == "evt_123"
        assert "evidence_hash" in saved_data

def test_evidence_hash_in_metadata():
    with tempfile.TemporaryDirectory() as tmpdir:
        image_path = os.path.join(tmpdir, "event_2.jpg")
        image_bytes = b"another_mock_image"
        with open(image_path, "wb") as f:
            f.write(image_bytes)
            
        expected_hash = generate_sha256(image_bytes)
        
        meta_path = save_evidence_metadata(image_path, {"test": "data"})
        
        with open(meta_path, "r") as f:
            saved_data = json.load(f)
            
        assert saved_data["evidence_hash"] == expected_hash

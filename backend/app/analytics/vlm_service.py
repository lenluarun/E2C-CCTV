import os
import uuid
import asyncio
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import numpy as np

# Import existing LocateAnythingEngine and MockEngine
import sys
from pathlib import Path
# Assuming we can import from backend.inference
# As instructed, preserve the existing engine loading logic. 
# We'll just define the classes here if they aren't available, but we should import them.
# For the sake of this file structure, we will use a relative import or load dynamically.

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))
try:
    from backend.inference import LocateAnythingEngine, MockEngine, create_engine
except ImportError:
    # If not found during runtime, define mocks
    class LocateAnythingEngine: pass
    class MockEngine: pass
    def create_engine(): return MockEngine()

logger = logging.getLogger(__name__)

@dataclass
class SearchRequest:
    prompt: str
    image_source: str # Could be file path or camera ID
    parameters: dict

@dataclass
class SearchJobResponse:
    job_id: str
    status: str
    results: Optional[List[Any]] = None
    error: Optional[str] = None

@dataclass
class Detection:
    bbox: list
    label: str
    confidence: float

class VLMService:
    def __init__(self, config: dict):
        self.config = config
        self.enable_vlm = self.config.get("ENABLE_VLM", True)
        self.max_concurrent_jobs = int(self.config.get("VLM_MAX_CONCURRENT_JOBS", 2))
        
        self.engine = None
        if self.enable_vlm:
            self.engine = create_engine()
            
        self.job_queue = asyncio.Queue()
        self.jobs_status: Dict[str, SearchJobResponse] = {}
        self.running_jobs = 0
        
        # Start worker task
        self.worker_task = asyncio.create_task(self._worker_loop())

    async def submit_search(self, request: SearchRequest) -> str:
        if not self.enable_vlm or not self.engine:
            raise ValueError("VLM is disabled or engine not loaded.")
            
        job_id = str(uuid.uuid4())
        self.jobs_status[job_id] = SearchJobResponse(job_id=job_id, status="queued")
        
        await self.job_queue.put((job_id, request))
        return job_id

    async def get_job_status(self, job_id: str) -> Optional[SearchJobResponse]:
        return self.jobs_status.get(job_id)

    async def cancel_job(self, job_id: str) -> bool:
        if job_id in self.jobs_status:
            status = self.jobs_status[job_id].status
            if status in ["queued", "running"]:
                self.jobs_status[job_id].status = "cancelled"
                return True
        return False

    async def _worker_loop(self):
        while True:
            # wait for capacity
            while self.running_jobs >= self.max_concurrent_jobs:
                await asyncio.sleep(0.1)
                
            job_id, request = await self.job_queue.get()
            
            if self.jobs_status[job_id].status == "cancelled":
                self.job_queue.task_done()
                continue
                
            self.running_jobs += 1
            asyncio.create_task(self._process_job(job_id, request))

    async def _process_job(self, job_id: str, request: SearchRequest):
        self.jobs_status[job_id].status = "running"
        try:
            # Simulate loading source image
            # In a real system, you'd load from the path or camera snapshot
            # dummy frame for now
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            
            # Run inference in threadpool to avoid blocking event loop
            detections = await asyncio.to_thread(
                self.engine.process_frame,
                frame,
                request.prompt,
                **request.parameters
            )
            
            if self.jobs_status[job_id].status != "cancelled":
                self.jobs_status[job_id].status = "completed"
                self.jobs_status[job_id].results = detections
                
        except Exception as e:
            logger.error(f"Error processing VLM job {job_id}: {e}")
            if self.jobs_status[job_id].status != "cancelled":
                self.jobs_status[job_id].status = "failed"
                self.jobs_status[job_id].error = str(e)
        finally:
            self.running_jobs -= 1
            self.job_queue.task_done()

    def process_frame_sync(self, frame: np.ndarray, prompt: str, **kwargs) -> List[Detection]:
        """Synchronous inference for legacy compatibility."""
        if not self.enable_vlm or not self.engine:
            return []
            
        raw_detections = self.engine.process_frame(frame, prompt, **kwargs)
        
        detections = []
        for det in raw_detections:
            if len(det) >= 6:
                x_min, y_min, x_max, y_max, label, conf = det
                detections.append(Detection(
                    bbox=[x_min, y_min, x_max, y_max],
                    label=label,
                    confidence=conf
                ))
        return detections

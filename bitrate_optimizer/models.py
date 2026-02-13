from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class OptimizeRequest(BaseModel):
    episode_number: int
    show_id: str
    show_title: str
    s3_url: str = Field(..., description="Direct S3 URL to the source video")


class JobStatus(str, Enum):
    PENDING = "pending"
    DOWNLOADING = "downloading"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class TrialResult(BaseModel):
    bitrate_kbps: int
    vmaf_score: float
    meets_target: bool


class ResolutionResult(BaseModel):
    resolution: str
    width: int
    height: int
    vmaf_target: float
    optimal_bitrate_kbps: Optional[int] = None
    final_vmaf_score: Optional[float] = None
    trials: List[TrialResult] = []
    status: str = "pending"  # pending, in_progress, completed, failed
    error: Optional[str] = None


class OptimizeResponse(BaseModel):
    job_id: str
    status: str
    poll_url: str


class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    created_at: str
    show_id: str
    show_title: str
    episode_number: int
    s3_url: str
    progress: Optional[str] = None
    resolutions: Dict[str, ResolutionResult] = {}
    error: Optional[str] = None
    completed_at: Optional[str] = None

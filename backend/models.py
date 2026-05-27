"""FastCull 数据模型"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class FileStatus(str, Enum):
    ALIVE = "alive"
    ELIMINATED = "eliminated"


class VerdictType(str, Enum):
    KEEP_LEFT = "keep_left"
    KEEP_RIGHT = "keep_right"
    KEEP_BOTH = "keep_both"
    ELIMINATE_BOTH = "eliminate_both"


class TrashCategory(str, Enum):
    BLURRY_AND_BAD = "1_blurry_and_bad"
    DUPLICATE_OUT = "2_duplicate_out"
    MANUAL_DELETE = "3_manual_delete"


@dataclass
class FileInfo:
    path: str
    filename: str
    format: str  # jpg, raw, heic, png
    size: int
    timestamp: float = 0.0
    phash: str = ""
    is_blurry: bool = False
    is_bad_exposure: bool = False
    blur_score: float = 0.0
    status: FileStatus = FileStatus.ALIVE
    group_id: int = -1
    preview_cache_path: str = ""


@dataclass
class ScanProgress:
    status: str = "idle"  # idle, scanning, processing, grouping, ready, error
    percent: int = 0
    total_files: int = 0
    processed: int = 0
    current_file: str = ""
    blurry_count: int = 0
    bad_exposure_count: int = 0
    similar_groups: int = 0
    raw_count: int = 0
    message: str = ""

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "percent": self.percent,
            "total_files": self.total_files,
            "processed": self.processed,
            "current_file": self.current_file,
            "blurry_count": self.blurry_count,
            "bad_exposure_count": self.bad_exposure_count,
            "similar_groups": self.similar_groups,
            "raw_count": self.raw_count,
            "message": self.message,
        }


@dataclass
class Group:
    id: int
    files: list[FileInfo] = field(default_factory=list)
    is_standalone: bool = False


@dataclass
class Pair:
    left: FileInfo
    right: FileInfo
    group_id: int
    group_index: int  # 1-based index of the group
    total_groups: int

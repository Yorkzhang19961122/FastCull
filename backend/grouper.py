"""FastCull 相似图聚类服务 - 基于 EXIF 时间戳 + 感知哈希的连拍聚类"""
from __future__ import annotations

import os
from typing import List

from models import FileInfo, Group
from processor import ImageProcessor


class Grouper:
    """
    相似图聚类器

    双重条件聚类（AND）：
    1. EXIF 拍摄时间差 < 2 秒
    2. pHash 汉明距离 < 阈值
    """

    def __init__(
        self,
        time_threshold: float = 2.0,
        hash_threshold: int = 20,
    ):
        self.time_threshold = time_threshold
        self.hash_threshold = hash_threshold
        self.processor = ImageProcessor()

    def group_files(self, files: List[FileInfo]) -> List[Group]:
        """将文件列表聚类为相似组"""
        if not files:
            return []

        # 按时间戳排序
        sorted_files = sorted(files, key=lambda f: f.timestamp if f.timestamp else 0)

        groups: List[Group] = []

        for file_info in sorted_files:
            placed = False
            for group in groups:
                if self._should_group(file_info, group):
                    group.files.append(file_info)
                    placed = True
                    break

            if not placed:
                new_group = Group(
                    id=len(groups),
                    files=[file_info],
                )
                groups.append(new_group)

        # 重排序组（按最早文件时间）
        groups.sort(key=lambda g: min(f.timestamp for f in g.files) if g.files else 0)

        # 重新编号 + 标记单张组
        for i, group in enumerate(groups):
            group.id = i
            group.is_standalone = len(group.files) <= 1

        # 更新文件的 group_id
        for group in groups:
            for f in group.files:
                f.group_id = group.id

        return groups

    def _should_group(self, file_info: FileInfo, group: Group) -> bool:
        """判断文件是否应归入该组"""
        if not group.files:
            return False

        # 检查与组内所有文件的时间/哈希相似度
        for existing in group.files:
            # 时间差检查
            if file_info.timestamp and existing.timestamp:
                time_diff = abs(file_info.timestamp - existing.timestamp)
                if time_diff > self.time_threshold:
                    continue

                # 哈希相似度检查
                if file_info.phash and existing.phash:
                    dist = self.processor.hamming_distance(file_info.phash, existing.phash)
                    if dist <= self.hash_threshold:
                        return True

        return False

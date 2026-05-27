"""FastCull 安全文件操作服务 - 分类软删除（MOVE 至 .trash）"""
from __future__ import annotations

import os
import shutil
from typing import List

from models import TrashCategory


class FileOps:
    """安全文件操作：软删除 + 全家桶联动 + 防覆盖"""

    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        self.trash_dir = os.path.join(base_dir, '.trash')
        # 确保三级分类目录存在
        for cat in TrashCategory:
            os.makedirs(os.path.join(self.trash_dir, cat.value), exist_ok=True)

    def get_base_name(self, filepath: str) -> str:
        """获取文件主名（不含扩展名）"""
        return os.path.splitext(os.path.basename(filepath))[0]

    def find_related_files(self, filepath: str) -> List[str]:
        """查找同目录下同名不同格式的所有文件（全家桶联动）"""
        dir_path = os.path.dirname(filepath)
        base_name = self.get_base_name(filepath)
        related: List[str] = []

        for f in os.listdir(dir_path):
            f_base = os.path.splitext(f)[0]
            if f_base == base_name:
                full_path = os.path.join(dir_path, f)
                if os.path.isfile(full_path):
                    related.append(full_path)

        return related

    def move_to_trash(
        self,
        filepath: str,
        category: TrashCategory,
        move_related: bool = True,
    ) -> List[str]:
        """
        将文件移入分类垃圾桶

        返回成功移动的文件路径列表
        """
        moved: List[str] = []
        dest_dir = os.path.join(self.trash_dir, category.value)

        files_to_move = [filepath]
        if move_related:
            files_to_move = self.find_related_files(filepath)

        for src in files_to_move:
            if not os.path.exists(src):
                continue

            filename = os.path.basename(src)
            dest = os.path.join(dest_dir, filename)

            # 防覆盖处理
            dest = self._resolve_conflict(dest)

            try:
                shutil.move(src, dest)
                moved.append(src)
            except Exception as e:
                print(f"[FileOps] Error moving {src}: {e}")

        return moved

    def _resolve_conflict(self, dest: str) -> str:
        """目标存在时追加 _conflict 后缀"""
        if not os.path.exists(dest):
            return dest

        base, ext = os.path.splitext(dest)
        counter = 1
        while os.path.exists(f"{base}_conflict{ext}"):
            base = f"{base.rsplit('_conflict', 1)[0]}_conflict"
            counter += 1

        return f"{base}_conflict{ext}"

    def get_trash_stats(self) -> dict:
        """统计垃圾桶中各类的文件数"""
        stats = {}
        for cat in TrashCategory:
            cat_dir = os.path.join(self.trash_dir, cat.value)
            if os.path.exists(cat_dir):
                stats[cat.value] = len([
                    f for f in os.listdir(cat_dir)
                    if os.path.isfile(os.path.join(cat_dir, f))
                ])
            else:
                stats[cat.value] = 0
        return stats

    def get_trash_dir(self) -> str:
        return self.trash_dir

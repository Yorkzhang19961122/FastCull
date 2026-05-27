"""FastCull 文件扫描服务 - 递归扫描目录查找支持的图像格式"""
import os
from typing import List


SUPPORTED_FORMATS = {
    # 常规格式
    '.jpg', '.jpeg', '.png',
    # Apple 高通格式
    '.heic', '.heif',
    # RAW 格式
    '.cr2', '.cr3', '.dng',
    # 其他 RAW 格式
    '.nef', '.arw', '.raf', '.orf', '.rw2', '.pef', '.srw',
}


def scan_folder(folder: str) -> List[str]:
    """递归扫描目录，返回所有支持的图像文件路径列表"""
    files: List[str] = []
    for root, _dirs, filenames in os.walk(folder):
        for f in filenames:
            ext = os.path.splitext(f)[1].lower()
            if ext in SUPPORTED_FORMATS:
                files.append(os.path.join(root, f))
    files.sort()
    return files


def get_format_type(filepath: str) -> str:
    """返回格式类型: standard / heic / raw"""
    ext = os.path.splitext(filepath)[1].lower()
    if ext in ('.jpg', '.jpeg', '.png'):
        return 'standard'
    elif ext in ('.heic', '.heif'):
        return 'heic'
    elif ext in ('.cr2', '.cr3', '.dng', '.nef', '.arw', '.raf', '.orf', '.rw2', '.pef', '.srw'):
        return 'raw'
    return 'unknown'

"""FastCull 图像处理服务 - 预览提取、模糊检测、曝光检测、感知哈希"""
from __future__ import annotations

import io
import os
import struct
from typing import Optional, Tuple

import numpy as np
from PIL import Image, ImageFilter

from models import FileInfo
from scanner import get_format_type


class ImageProcessor:
    """图像处理核心：预览提取 + 质量检测 + 哈希计算"""

    def __init__(self, preview_size: Tuple[int, int] = (1920, 1080)):
        self.preview_size = preview_size

    # ─── 预览提取 ───────────────────────────────────────

    def extract_preview(self, filepath: str) -> Optional[Image.Image]:
        """从图像文件提取预览图（降维读取策略）"""
        fmt_type = get_format_type(filepath)

        if fmt_type == 'standard':
            return self._load_standard(filepath)
        elif fmt_type == 'heic':
            return self._load_heic(filepath)
        elif fmt_type == 'raw':
            return self._load_raw(filepath)
        return None

    def _load_standard(self, filepath: str) -> Optional[Image.Image]:
        """直接读取常规格式 (JPG/PNG)"""
        try:
            img = Image.open(filepath)
            return img.convert('RGB')
        except Exception:
            return None

    def _load_heic(self, filepath: str) -> Optional[Image.Image]:
        """通过 pillow-heif 读取 HEIC/HEIF"""
        try:
            from pillow_heif import register_heif_opener
            register_heif_opener()
            img = Image.open(filepath)
            return img.convert('RGB')
        except Exception:
            return None

    def _load_raw(self, filepath: str) -> Optional[Image.Image]:
        """从 RAW 文件提取内嵌预览图（禁止全量解码）"""
        # 策略1: 尝试读取嵌入的 JPEG 预览
        preview = self._extract_embedded_jpeg(filepath)
        if preview is not None:
            return preview

        # 策略2: 使用 rawpy 提取缩略图
        try:
            import rawpy
            with rawpy.imread(filepath) as raw:
                # 尝试获取内嵌缩略图
                try:
                    thumb = raw.extract_thumb()
                    img = Image.open(io.BytesIO(thumb))
                    return img.convert('RGB')
                except Exception:
                    pass

                # 最后手段：快速后处理（降级尺寸）
                try:
                    rgb = raw.postprocess(
                        half_size=True,
                        no_auto_bright=True,
                        output_bps=8,
                    )
                    return Image.fromarray(rgb)
                except Exception:
                    pass
        except Exception:
            pass

        return None

    def _extract_embedded_jpeg(self, filepath: str) -> Optional[Image.Image]:
        """尝试从 RAW 文件中提取嵌入的 JPEG 预览"""
        try:
            with open(filepath, 'rb') as f:
                data = f.read()
            # 查找 JPEG SOI 和 EOI 标记
            soi = data.find(b'\xff\xd8\xff')
            if soi == -1:
                return None
            eoi = data.find(b'\xff\xd9', soi + 3)
            if eoi == -1:
                return None
            jpeg_data = data[soi:eoi + 2]
            # 只接受足够大的 JPEG（排除小图标）
            if len(jpeg_data) < 50_000:
                return None
            img = Image.open(io.BytesIO(jpeg_data))
            return img.convert('RGB')
        except Exception:
            return None

    # ─── 预览缓存 ──────────────────────────────────────

    def generate_preview_bytes(
        self, img: Image.Image, max_size: Tuple[int, int] = (1920, 1080), quality: int = 85
    ) -> bytes:
        """将 PIL Image 生成缩放后的 JPEG 字节流"""
        img = img.copy()
        img.thumbnail(max_size, Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=quality)
        return buf.getvalue()

    def save_preview_cache(self, filepath: str, img: Image.Image, cache_dir: str) -> str:
        """保存预览图到缓存目录，返回缓存路径"""
        os.makedirs(cache_dir, exist_ok=True)
        safe_name = os.path.basename(filepath).replace('.', '_') + '.jpg'
        cache_path = os.path.join(cache_dir, safe_name)
        preview = img.copy()
        preview.thumbnail(self.preview_size, Image.LANCZOS)
        preview.save(cache_path, format='JPEG', quality=80)
        return cache_path

    # ─── 模糊检测 ──────────────────────────────────────

    def check_blur(self, img: Image.Image, threshold: float = 100.0) -> Tuple[bool, float]:
        """
        拉普拉斯方差法检测模糊
        返回 (is_blurry, blur_score)
        """
        gray = img.convert('L')
        # 缩小以加速计算
        gray = gray.resize((640, 480), Image.LANCZOS)
        pixels = np.array(gray, dtype=np.float64)

        # 拉普拉斯卷积核 [[0,1,0],[1,-4,1],[0,1,0]]
        laplacian = (
            pixels[:-2, 1:-1] +   # 上
            pixels[2:, 1:-1] +    # 下
            pixels[1:-1, :-2] +   # 左
            pixels[1:-1, 2:] -    # 右
            4 * pixels[1:-1, 1:-1]  # 中心
        )

        variance = float(np.var(laplacian))
        return variance < threshold, variance

    # ─── 曝光检测 ──────────────────────────────────────

    def check_exposure(self, img: Image.Image) -> Tuple[bool, dict]:
        """
        检测极端曝光（死黑 / 过曝）
        返回 (is_bad_exposure, stats)
        """
        gray = img.convert('L')
        gray = gray.resize((640, 480), Image.LANCZOS)
        pixels = np.array(gray, dtype=np.float64).flatten()

        total = len(pixels)
        dark_ratio = float(np.sum(pixels < 15) / total)
        bright_ratio = float(np.sum(pixels > 240) / total)
        mean_brightness = float(np.mean(pixels))

        is_bad = False
        # 死黑：>95% 像素极暗
        if dark_ratio > 0.95:
            is_bad = True
        # 过曝：>95% 像素极亮
        if bright_ratio > 0.95:
            is_bad = True

        stats = {
            'dark_ratio': round(dark_ratio, 4),
            'bright_ratio': round(bright_ratio, 4),
            'mean_brightness': round(mean_brightness, 2),
        }
        return is_bad, stats

    # ─── 感知哈希 ──────────────────────────────────────

    def compute_phash(self, img: Image.Image, hash_size: int = 8) -> str:
        """
        计算感知哈希 (pHash) - DCT 方式
        返回 16 进制字符串
        """
        # 缩放到 hash_size*4 的正方形，便于 DCT
        highfreq_factor = 4
        img_size = hash_size * highfreq_factor
        resized = img.convert('L').resize((img_size, img_size), Image.LANCZOS)
        pixels = np.array(resized, dtype=np.float64)

        # 二维 DCT
        dct = self._dct2d(pixels)

        # 取左上角 hash_size × hash_size 低频分量
        dct_low = dct[:hash_size, :hash_size]

        # 以中位数为阈值生成二进制哈希
        median = np.median(dct_low)
        diff = dct_low > median

        # 转换为十六进制字符串
        hash_bits = diff.flatten()
        hash_int = 0
        for bit in hash_bits:
            hash_int = (hash_int << 1) | int(bit)
        hex_len = (hash_size * hash_size + 3) // 4  # 向上取整
        return format(hash_int, f'0{hex_len}x')

    def _dct2d(self, block: np.ndarray) -> np.ndarray:
        """简易二维 DCT 变换（基于 FFT）"""
        # 使用 numpy 实现快速 DCT
        N = block.shape[0]
        M = block.shape[1]

        # 行方向 DCT
        result = np.zeros_like(block)
        for i in range(N):
            row = block[i]
            result[i] = self._dct1d(row)

        # 列方向 DCT
        final = np.zeros_like(result)
        for j in range(M):
            col = result[:, j]
            final[:, j] = self._dct1d(col)

        return final

    def _dct1d(self, signal: np.ndarray) -> np.ndarray:
        """一维 DCT-II 变换"""
        N = len(signal)
        n = np.arange(N)
        result = np.zeros(N)
        for k in range(N):
            result[k] = np.sum(signal * np.cos(np.pi * (2 * n + 1) * k / (2 * N)))
        return result

    def hamming_distance(self, hash1: str, hash2: str) -> int:
        """计算两个哈希的汉明距离"""
        if not hash1 or not hash2:
            return 999
        if len(hash1) != len(hash2):
            return 999
        try:
            xor = int(hash1, 16) ^ int(hash2, 16)
            return bin(xor).count('1')
        except ValueError:
            return 999

    # ─── EXIF 时间戳 ──────────────────────────────────

    def extract_timestamp(self, filepath: str) -> float:
        """从 EXIF 提取拍摄时间戳"""
        try:
            img = Image.open(filepath)
            exif = img.getexif()
            # DateTimeOriginal
            dt_str = exif.get(0x9003) or exif.get(0x0132) or exif.get(0x9004)
            if dt_str:
                from datetime import datetime
                dt = datetime.strptime(dt_str, '%Y:%m:%d %H:%M:%S')
                return dt.timestamp()
        except Exception:
            pass
        # 回退：文件修改时间
        return os.path.getmtime(filepath)

    # ─── 占位图 ───────────────────────────────────────

    def create_placeholder(self, width: int = 800, height: int = 600) -> Image.Image:
        """生成灰色占位图"""
        img = Image.new('RGB', (width, height), color=(80, 80, 80))
        return img

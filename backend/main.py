"""FastCull 主应用 - FastAPI 入口 + 路由 + 会话管理"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import threading
from typing import Dict, List, Optional

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from models import (
    FileInfo, FileStatus, Group, Pair, ScanProgress,
    TrashCategory, VerdictType,
)
from scanner import scan_folder, get_format_type, SUPPORTED_FORMATS
from processor import ImageProcessor
from grouper import Grouper
from file_ops import FileOps


def get_resource_path(relative_path: str) -> str:
    """获取资源路径 - 兼容开发环境和 PyInstaller 打包环境"""
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller 打包模式：资源在 _MEIPASS 临时目录中
        return os.path.join(sys._MEIPASS, relative_path)
    # 开发模式：相对于项目根目录
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), relative_path)

# ─── FastAPI 应用 ──────────────────────────────────────

app = FastAPI(title="FastCull", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── 全局状态 ─────────────────────────────────────────

processor = ImageProcessor()
grouper = Grouper()
scan_progress = ScanProgress()
groups: List[Group] = []
all_files: List[FileInfo] = []
file_ops: Optional[FileOps] = None
ws_connections: List[WebSocket] = []

# 对比会话状态
comparison_groups: List[dict] = []
current_group_idx: int = 0
current_pair_idx: int = 0
scan_folder_path: str = ""
preview_cache_dir: str = ""


# ─── 辅助函数 ─────────────────────────────────────────

def _file_info_to_dict(f: FileInfo) -> dict:
    return {
        "path": f.path,
        "filename": f.filename,
        "format": f.format,
        "size": f.size,
        "timestamp": f.timestamp,
        "is_blurry": f.is_blurry,
        "is_bad_exposure": f.is_bad_exposure,
        "blur_score": round(f.blur_score, 2),
        "status": f.status.value,
        "group_id": f.group_id,
    }


def _get_current_pair() -> Optional[Pair]:
    """获取当前对比对"""
    if not comparison_groups:
        return None
    if current_group_idx >= len(comparison_groups):
        return None

    cg = comparison_groups[current_group_idx]
    if current_pair_idx >= len(cg["pairs"]):
        return None

    pair_indices = cg["pairs"][current_pair_idx]
    group = groups[cg["group_id"]]
    alive = [f for f in group.files if f.status == FileStatus.ALIVE]

    left_idx = pair_indices[0]
    right_idx = pair_indices[1]

    if left_idx >= len(alive) or right_idx >= len(alive):
        return None

    return Pair(
        left=alive[left_idx],
        right=alive[right_idx],
        group_id=cg["group_id"],
        group_index=current_group_idx + 1,
        total_groups=len(comparison_groups),
    )


def _build_comparison_pairs():
    """为每个非独立组构建对比对列表"""
    global comparison_groups, current_group_idx, current_pair_idx
    comparison_groups = []

    for group in groups:
        # 首先：自动淘汰所有模糊/曝光异常的文件（无论是否独立组）
        for f in group.files:
            if f.status == FileStatus.ALIVE and (f.is_blurry or f.is_bad_exposure):
                f.status = FileStatus.ELIMINATED
                if file_ops:
                    file_ops.move_to_trash(f.path, TrashCategory.BLURRY_AND_BAD)

        if group.is_standalone:
            continue

        pairs = []
        alive = [f for f in group.files if f.status == FileStatus.ALIVE]
        for i in range(len(alive)):
            for j in range(i + 1, len(alive)):
                pairs.append((i, j))

        if pairs:
            comparison_groups.append({
                "group_id": group.id,
                "pairs": pairs,
                "current_pair": 0,
            })

    current_group_idx = 0
    current_pair_idx = 0


def _advance_pair():
    """前进到下一对比对"""
    global current_pair_idx, current_group_idx
    current_pair_idx += 1
    if current_group_idx < len(comparison_groups):
        cg = comparison_groups[current_group_idx]
        if current_pair_idx >= len(cg["pairs"]):
            current_pair_idx = 0
            current_group_idx += 1


# ─── 异步广播 ─────────────────────────────────────────

async def broadcast_progress():
    """向所有 WebSocket 客户端广播扫描进度"""
    msg = json.dumps({"type": "scan_progress", **scan_progress.to_dict()})
    disconnected = []
    for ws in ws_connections:
        try:
            await ws.send_text(msg)
        except Exception:
            disconnected.append(ws)
    for ws in disconnected:
        ws_connections.remove(ws)


# ─── 扫描线程 ─────────────────────────────────────────

def _run_scan(folder: str, loop: asyncio.AbstractEventLoop):
    """在独立线程中执行扫描（阻塞式）"""
    global groups, all_files, file_ops, scan_folder_path, preview_cache_dir

    scan_folder_path = folder
    preview_cache_dir = os.path.join(folder, '.fastcull_cache')
    os.makedirs(preview_cache_dir, exist_ok=True)

    file_ops = FileOps(folder)

    try:
        # 阶段1：扫描文件
        scan_progress.status = "scanning"
        scan_progress.message = "扫描文件中..."
        loop.call_soon_threadsafe(asyncio.create_task, broadcast_progress())

        file_paths = scan_folder(folder)
        scan_progress.total_files = len(file_paths)
        loop.call_soon_threadsafe(asyncio.create_task, broadcast_progress())

        # 阶段2：处理每个文件
        scan_progress.status = "processing"
        all_files = []

        for i, filepath in enumerate(file_paths):
            scan_progress.processed = i + 1
            scan_progress.current_file = os.path.basename(filepath)
            scan_progress.percent = int((i + 1) / max(len(file_paths), 1) * 80)

            filename = os.path.basename(filepath)
            fmt_type = get_format_type(filepath)

            if fmt_type == 'raw':
                scan_progress.raw_count += 1

            file_info = FileInfo(
                path=filepath,
                filename=filename,
                format=fmt_type,
                size=os.path.getsize(filepath),
            )

            # 提取预览图
            preview = processor.extract_preview(filepath)
            if preview is None:
                preview = processor.create_placeholder()

            # 保存预览缓存
            try:
                cache_path = processor.save_preview_cache(
                    filepath, preview, preview_cache_dir
                )
                file_info.preview_cache_path = cache_path
            except Exception:
                pass

            # 模糊检测
            is_blurry, blur_score = processor.check_blur(preview)
            file_info.is_blurry = is_blurry
            file_info.blur_score = blur_score
            if is_blurry:
                scan_progress.blurry_count += 1

            # 曝光检测
            is_bad, _ = processor.check_exposure(preview)
            file_info.is_bad_exposure = is_bad
            if is_bad:
                scan_progress.bad_exposure_count += 1

            # 感知哈希
            file_info.phash = processor.compute_phash(preview)

            # EXIF 时间戳
            file_info.timestamp = processor.extract_timestamp(filepath)

            all_files.append(file_info)

            # 每 5 个文件广播一次进度
            if (i + 1) % 5 == 0 or i == len(file_paths) - 1:
                loop.call_soon_threadsafe(asyncio.create_task, broadcast_progress())

        # 阶段3：聚类分组
        scan_progress.status = "grouping"
        scan_progress.message = "聚类分组中..."
        scan_progress.percent = 85
        loop.call_soon_threadsafe(asyncio.create_task, broadcast_progress())

        # 按时间排序
        all_files.sort(key=lambda f: f.timestamp if f.timestamp else 0)

        groups = grouper.group_files(all_files)
        scan_progress.similar_groups = sum(1 for g in groups if not g.is_standalone)

        # 构建对比对
        _build_comparison_pairs()

        # 完成
        scan_progress.status = "ready"
        scan_progress.percent = 100
        scan_progress.message = f"扫描完成！共 {len(all_files)} 个文件，{scan_progress.similar_groups} 个相似组"
        loop.call_soon_threadsafe(asyncio.create_task, broadcast_progress())

    except Exception as e:
        scan_progress.status = "error"
        scan_progress.message = str(e)
        loop.call_soon_threadsafe(asyncio.create_task, broadcast_progress())


# ─── API 路由 ─────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.post("/api/scan")
async def start_scan(body: dict):
    """启动目录扫描"""
    folder = body.get("folder", "")
    if not folder or not os.path.isdir(folder):
        return {"error": "无效的目录路径"}

    # 重置状态
    global groups, all_files, comparison_groups, current_group_idx, current_pair_idx
    groups = []
    all_files = []
    comparison_groups = []
    current_group_idx = 0
    current_pair_idx = 0
    scan_progress.__init__()
    scan_progress.status = "scanning"

    # 在后台线程中启动扫描
    loop = asyncio.get_event_loop()
    t = threading.Thread(target=_run_scan, args=(folder, loop), daemon=True)
    t.start()

    return {"status": "scanning", "folder": folder}


@app.get("/api/status")
async def get_status():
    return scan_progress.to_dict()


@app.get("/api/groups")
async def get_groups():
    return [
        {
            "id": g.id,
            "files": [_file_info_to_dict(f) for f in g.files],
            "is_standalone": g.is_standalone,
        }
        for g in groups
    ]


@app.get("/api/pair/current")
async def get_current_pair():
    pair = _get_current_pair()
    if pair is None:
        return {"done": True, "message": "所有对比已完成"}

    return {
        "done": False,
        "left": _file_info_to_dict(pair.left),
        "right": _file_info_to_dict(pair.right),
        "group_id": pair.group_id,
        "group_index": pair.group_index,
        "total_groups": pair.total_groups,
    }


@app.get("/api/preview")
async def get_preview(path: str = Query(...), size: str = Query("large")):
    """返回图像预览（JPEG）"""
    max_sizes = {
        "large": (1920, 1080),
        "medium": (1280, 720),
        "thumb": (400, 300),
    }
    max_size = max_sizes.get(size, (1920, 1080))

    # 尝试从缓存读取
    if preview_cache_dir:
        safe_name = os.path.basename(path).replace('.', '_') + '.jpg'
        cache_path = os.path.join(preview_cache_dir, safe_name)
        if os.path.exists(cache_path):
            with open(cache_path, 'rb') as f:
                data = f.read()
            # 如果需要更小尺寸，实时缩放
            if size != "large":
                from PIL import Image
                import io
                img = Image.open(io.BytesIO(data))
                img.thumbnail(max_size, Image.LANCZOS)
                buf = io.BytesIO()
                img.save(buf, format='JPEG', quality=85)
                data = buf.getvalue()
            return Response(content=data, media_type="image/jpeg")

    # 直接从原始文件生成
    img = processor.extract_preview(path)
    if img is None:
        img = processor.create_placeholder()
    data = processor.generate_preview_bytes(img, max_size)
    return Response(content=data, media_type="image/jpeg")


@app.post("/api/pair/verdict")
async def submit_verdict(body: dict):
    """提交对比判定结果"""
    verdict_str = body.get("verdict", "")
    try:
        verdict = VerdictType(verdict_str)
    except ValueError:
        return {"error": f"无效判定: {verdict_str}"}

    pair = _get_current_pair()
    if pair is None:
        return {"error": "无当前对比对"}

    # 处理判定
    if verdict == VerdictType.KEEP_LEFT:
        pair.right.status = FileStatus.ELIMINATED
        if file_ops:
            file_ops.move_to_trash(pair.right.path, TrashCategory.DUPLICATE_OUT)

    elif verdict == VerdictType.KEEP_RIGHT:
        pair.left.status = FileStatus.ELIMINATED
        if file_ops:
            file_ops.move_to_trash(pair.left.path, TrashCategory.DUPLICATE_OUT)

    elif verdict == VerdictType.KEEP_BOTH:
        pass  # 双保

    elif verdict == VerdictType.ELIMINATE_BOTH:
        pair.left.status = FileStatus.ELIMINATED
        pair.right.status = FileStatus.ELIMINATED
        if file_ops:
            file_ops.move_to_trash(pair.left.path, TrashCategory.MANUAL_DELETE)
            file_ops.move_to_trash(pair.right.path, TrashCategory.MANUAL_DELETE)

    # 前进到下一对
    _advance_pair()

    # 检查是否全部完成
    next_pair = _get_current_pair()
    done = next_pair is None

    result = {
        "done": done,
        "status": scan_progress.to_dict(),
    }

    if not done:
        result["next_pair"] = {
            "left": _file_info_to_dict(next_pair.left),
            "right": _file_info_to_dict(next_pair.right),
            "group_id": next_pair.group_id,
            "group_index": next_pair.group_index,
            "total_groups": next_pair.total_groups,
        }

    return result


@app.get("/api/results")
async def get_results():
    """获取扫描结果汇总"""
    alive = [f for f in all_files if f.status == FileStatus.ALIVE]
    eliminated = [f for f in all_files if f.status == FileStatus.ELIMINATED]
    blurry = [f for f in eliminated if f.is_blurry]
    bad_exp = [f for f in eliminated if f.is_bad_exposure]

    trash_stats = file_ops.get_trash_stats() if file_ops else {}

    return {
        "total": len(all_files),
        "alive": len(alive),
        "eliminated": len(eliminated),
        "blurry": len(blurry),
        "bad_exposure": len(bad_exp),
        "similar_groups": scan_progress.similar_groups,
        "raw_count": scan_progress.raw_count,
        "trash_stats": trash_stats,
        "alive_files": [_file_info_to_dict(f) for f in alive[:100]],
        "eliminated_files": [_file_info_to_dict(f) for f in eliminated[:100]],
    }


@app.get("/api/folders")
async def list_folders(path: str = Query("")):
    """列出目录内容（用于文件夹选择）"""
    if not path:
        path = os.path.expanduser("~")

    if not os.path.isdir(path):
        return {"error": "目录不存在"}

    items = []
    try:
        for name in sorted(os.listdir(path)):
            full_path = os.path.join(path, name)
            is_dir = os.path.isdir(full_path)
            if is_dir and not name.startswith('.'):
                items.append({
                    "name": name,
                    "path": full_path,
                    "is_dir": True,
                })
    except PermissionError:
        pass

    return {
        "current": path,
        "parent": os.path.dirname(path) if path != '/' else None,
        "items": items,
    }


# ─── WebSocket ────────────────────────────────────────

@app.websocket("/ws/scan")
async def websocket_scan(ws: WebSocket):
    await ws.accept()
    ws_connections.append(ws)
    try:
        # 发送当前状态
        await ws.send_text(json.dumps({
            "type": "scan_progress",
            **scan_progress.to_dict(),
        }))
        # 保持连接
        while True:
            data = await ws.receive_text()
            # 客户端可以发送心跳或指令
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        if ws in ws_connections:
            ws_connections.remove(ws)


# ─── 静态文件挂载（生产环境）─────────────────────────

def mount_frontend():
    """挂载前端静态文件（构建后的 dist 目录）"""
    frontend_dist = get_resource_path(os.path.join("frontend", "dist"))
    if os.path.isdir(frontend_dist):
        app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
        print(f"[FastCull] 前端已挂载: {frontend_dist}")
    else:
        print(f"[FastCull] 前端目录不存在，请先构建: {frontend_dist}")


# ─── 入口 ─────────────────────────────────────────────

def _open_browser(url: str) -> None:
    """跨平台打开浏览器（兼容 WSL / Linux / macOS）"""
    import subprocess, shutil, platform
    try:
        # WSL 环境：调用 Windows 侧浏览器
        if os.path.exists('/proc/version'):
            with open('/proc/version') as f:
                version = f.read().lower()
            if 'microsoft' in version or 'wsl' in version:
                # 尝试多个 Windows 启动器
                for launcher in [
                    '/mnt/c/Windows/System32/cmd.exe',
                    'cmd.exe',
                ]:
                    if shutil.which(launcher) or os.path.exists(launcher):
                        subprocess.Popen(
                            [launcher, '/c', 'start', url],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                        )
                        return
        # macOS
        if platform.system() == 'Darwin':
            subprocess.Popen(['open', url])
            return
        # 普通 Linux
        if shutil.which('xdg-open'):
            subprocess.Popen(['xdg-open', url])
            return
    except Exception as e:
        print(f"[FastCull] 无法自动打开浏览器，请手动访问: {url}")
        print(f"         错误: {e}")


if __name__ == "__main__":
    mount_frontend()
    port = int(os.environ.get("PORT", 8000))
    url = f"http://localhost:{port}"
    print(f"[FastCull] 服务启动: {url}")
    print(f"[FastCull] 浏览器将在 1.5 秒后自动打开")
    print(f"[FastCull] 如未自动打开，请手动访问: {url}")

    # 延迟 1.5 秒后自动打开浏览器
    threading.Timer(1.5, lambda: _open_browser(url)).start()

    uvicorn.run(app, host="0.0.0.0", port=port)

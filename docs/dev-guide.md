# FastCull 极速选片助手 - 开发文档

## 1. 项目概述

FastCull 是一款本地化运行的极客选片工具，面向长途自驾游等场景下产生的海量照片素材。通过"提取 RAW 内置预览图"、"算法预筛"、"全键盘 A/B 对比"大幅提升选片效率，并通过"分类软删除"保障文件安全。

### 核心技术指标
- **扫描速度**：使用降维读取策略（提取预览图而非全量解码），确保万张照片分钟级扫描
- **交互延迟**：A/B 对比切换 < 100ms，同步放大无延迟
- **安全性**：零硬删除，所有淘汰文件移入隐藏 `.trash` 目录

---

## 2. 技术架构

### 2.1 整体架构

```
┌─────────────────────────────────────────────────┐
│                   Browser UI                     │
│  React + TypeScript + Vite (SPA)                │
│  暗色主题 | 全键盘控制 | WebSocket 实时通信       │
└───────────────────┬─────────────────────────────┘
                    │ REST API + WebSocket
┌───────────────────┴─────────────────────────────┐
│                FastAPI Backend                   │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │ Scanner  │ │Processor │ │     Grouper      │ │
│  │ 文件扫描  │ │ 图像分析  │ │   相似聚类       │ │
│  └──────────┘ └──────────┘ └──────────────────┘ │
│  ┌──────────────────┐ ┌───────────────────────┐ │
│  │   FileOps        │ │    SessionManager     │ │
│  │ 安全删除/移动     │ │   对比会话管理         │ │
│  └──────────────────┘ └───────────────────────┘ │
└─────────────────────────────────────────────────┘
                    │
         ┌──────────┴──────────┐
         │   Local Filesystem  │
         │  .trash/ 分类垃圾桶  │
         └─────────────────────┘
```

### 2.2 技术选型

| 层级 | 技术 | 理由 |
|------|------|------|
| 前端框架 | React 18 + TypeScript | 组件化开发，类型安全 |
| 构建工具 | Vite | 极速 HMR，开箱即用 |
| 后端框架 | FastAPI | 异步支持，WebSocket 内置 |
| 图像处理 | Pillow + numpy | 轻量高效，预览提取 |
| RAW 处理 | rawpy (libraw) | 提取内嵌预览/缩略图 |
| HEIC 处理 | pillow-heif | Apple 格式支持 |
| 实时通信 | WebSocket | 双向通信，高频状态推送 |

### 2.3 目录结构

```
FastCull/
├── docs/                       # 文档
│   └── dev-guide.md            # 本文档
├── backend/                    # Python 后端
│   ├── main.py                 # FastAPI 应用入口 + 路由
│   ├── models.py               # Pydantic 数据模型
│   ├── scanner.py              # 文件扫描服务
│   ├── processor.py            # 图像处理服务（预览提取、模糊/曝光检测）
│   ├── grouper.py              # 相似图聚类服务
│   ├── file_ops.py             # 安全文件操作服务
│   └── requirements.txt        # Python 依赖
├── frontend/                   # React 前端
│   ├── package.json
│   ├── vite.config.ts
│   ├── index.html
│   ├── src/
│   │   ├── main.tsx            # 入口
│   │   ├── App.tsx             # 主组件（视图路由）
│   │   ├── App.css             # 全局样式
│   │   ├── types.ts            # TypeScript 类型定义
│   │   ├── api.ts              # REST API 封装
│   │   ├── hooks/
│   │   │   └── useScanWebSocket.ts  # WebSocket Hook
│   │   └── components/
│   │       ├── FolderSelector.tsx   # 文件夹选择
│   │       ├── ScanProgress.tsx     # 扫描进度
│   │       ├── ABTestStage.tsx      # A/B 对比台
│   │       ├── ImageCompare.tsx     # 图像对比 + 同步放大
│   │       ├── GroupIndicator.tsx   # 组内状态指示器
│   │       └── Results.tsx          # 结果汇总
│   └── dist/                   # 构建产物（生产环境）
└── .trash/                     # 隐藏垃圾桶（运行时生成）
    ├── 1_blurry_and_bad/       # 算法检测废片
    ├── 2_duplicate_out/        # A/B 淘汰片
    └── 3_manual_delete/        # 手动双杀片
```

---

## 3. 数据模型

### 3.1 文件信息 (FileInfo)

```python
class FileInfo:
    path: str              # 完整文件路径
    filename: str          # 文件名
    format: str            # 文件格式（jpg/raw/heic等）
    size: int              # 文件大小（字节）
    timestamp: float       # EXIF 拍摄时间戳
    phash: str             # 感知哈希（16进制）
    is_blurry: bool        # 是否失焦
    is_bad_exposure: bool  # 是否曝光异常
    blur_score: float      # 清晰度分数（拉普拉斯方差）
    status: str            # 状态：alive / eliminated
    group_id: int          # 所属相似组ID
```

### 3.2 扫描进度 (ScanProgress)

通过 WebSocket 实时推送，字段包括：

| 字段 | 类型 | 说明 |
|------|------|------|
| status | str | scanning / processing / grouping / ready / error |
| percent | int | 总进度百分比 0-100 |
| total_files | int | 扫描到的文件总数 |
| processed | int | 已处理文件数 |
| current_file | str | 当前处理的文件名 |
| blurry_count | int | 检测到模糊照片数 |
| bad_exposure_count | int | 曝光异常数 |
| similar_groups | int | 相似组数 |
| raw_count | int | RAW 文件数 |

### 3.3 对比组 (Group)

```python
class Group:
    id: int                # 组ID
    files: list[FileInfo]  # 组内所有文件
    is_standalone: bool    # 单张（非对比组）
```

### 3.4 对比对 (Pair)

```python
class Pair:
    left: FileInfo         # 左侧图片
    right: FileInfo        # 右侧图片
    group_id: int          # 所属组ID
    group_index: int       # 当前组序号（从1开始）
    total_groups: int      # 总组数
```

---

## 4. 后端 API 设计

### 4.1 REST API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/scan` | 启动扫描，body: `{"folder": "/path"}` |
| GET | `/api/status` | 获取当前状态 |
| GET | `/api/groups` | 获取所有相似组 |
| GET | `/api/pair/current` | 获取当前对比对 |
| GET | `/api/pair/preview` | 获取预览图，query: `path`, `size` |
| POST | `/api/pair/verdict` | 提交判定结果 |
| POST | `/api/execute` | 执行文件移动（移入垃圾桶） |
| GET | `/api/results` | 获取扫描结果汇总 |
| GET | `/api/folders` | 列出可访问的目录 |

### 4.2 WebSocket

**端点：** `ws://host/ws/scan`

**消息格式：** JSON

```json
{
  "type": "scan_progress",
  "status": "processing",
  "percent": 45,
  "total_files": 1200,
  "processed": 540,
  "current_file": "DJI_0547.DNG",
  "blurry_count": 23,
  "bad_exposure_count": 5,
  "similar_groups": 0,
  "raw_count": 180
}
```

### 4.3 判定操作

**请求：** `POST /api/pair/verdict`

```json
{
  "verdict": "keep_left" | "keep_right" | "keep_both" | "eliminate_both"
}
```

**判定逻辑：**

| 判定 | 保留 | 淘汰 | 淘汰分类 |
|------|------|------|----------|
| keep_left | 左图 | 右图 → `2_duplicate_out` | 竞争淘汰 |
| keep_right | 右图 | 左图 → `2_duplicate_out` | 竞争淘汰 |
| keep_both | 双图 | - | - |
| eliminate_both | - | 双图 → `3_manual_delete` | 手动淘汰 |

---

## 5. 核心算法

### 5.1 预览提取策略（降维读取）

| 格式类型 | 扩展名 | 提取方式 |
|----------|--------|----------|
| 常规格式 | JPG, JPEG, PNG | PIL 直接读取 |
| Apple 高通 | HEIC, HEIF | pillow-heif 解码 |
| RAW 数据 | CR2, CR3, DNG | rawpy 提取内嵌预览/缩略图 |

**关键约束：** 绝对禁止 RAW 全量解码。仅提取内嵌的高分辨率预览图。

### 5.2 失焦检测（拉普拉斯方差）

```
1. 将预览图转为灰度图
2. 应用拉普拉斯卷积核:
   [[0,  1, 0],
    [1, -4, 1],
    [0,  1, 0]]
3. 计算卷积结果的方差
4. 方差 < 阈值(100) → 标记为 blurry
```

### 5.3 曝光检测

```
1. 计算亮度直方图 (256 bins)
2. 统计暗区像素占比 (< 15): > 95% → bad_exposure (死黑)
3. 统计亮区像素占比 (> 240): > 95% → bad_exposure (过曝)
```

### 5.4 感知哈希 (pHash)

```
1. 图像缩放至 32×32
2. 转灰度
3. 二维 DCT 变换
4. 取左上角 8×8 低频分量
5. 以均值为阈值生成 64-bit 哈希
```

### 5.5 相似组聚类

**双重条件（AND）：**
1. **时间维度：** EXIF 拍摄时间差 < 2 秒
2. **视觉维度：** pHash 汉明距离 < 20

**算法：** 按时间排序后顺序扫描，每张照片尝试归入已有组，不满足则创建新组。

---

## 6. 前端交互设计

### 6.1 视图流程

```
FolderSelector → ScanProgress → ABTestStage → Results
     ↑                                            │
     └────────────────────────────────────────────┘
```

### 6.2 扫描进度界面

- 居中显示宏观百分比进度条
- 三个实时数字翻页器：模糊片数 | 相似组数 | RAW文件数
- 底部文件处理流水日志
- 暗色主题，沉浸式

### 6.3 A/B 对比台

- 顶部：极细进度条（当前组 / 总组数）
- 中部：左右并排图像，支持同步放大
- 底部：微观指示器（圆点反映组内状态）
- 右下角：快捷键提示

### 6.4 全键盘控制

| 按键 | 动作 | 视觉反馈 |
|------|------|----------|
| ← | 保留左图，淘汰右图 | 右图变暗，下一张滑入右侧 |
| → | 保留右图，淘汰左图 | 左图变暗，下一张滑入左侧 |
| ↑ | 双保（均保留） | 切换至下一相似组 |
| ↓ | 双杀（均淘汰） | 两图变暗，切换下一组 |
| Space | 同步局部放大 200% | 按住放大，松开恢复 |

### 6.5 同步放大 (Sync-Zoom)

- 按住空格键触发
- 左右两图基于相同坐标同步缩放（200%）
- 鼠标拖拽平移
- 松开空格恢复全图

---

## 7. 安全文件操作

### 7.1 软删除机制

全局禁用 `DELETE`，使用 `MOVE` 转移至隐藏目录 `.trash`。

### 7.2 三级分类目录

```
.trash/
├── 1_blurry_and_bad/      # 算法检测废片（失焦、死黑、过曝）
├── 2_duplicate_out/        # A/B 竞争淘汰的优质片
└── 3_manual_delete/        # 双杀或主观淘汰
```

### 7.3 全家桶联动

基于主文件名无差别清理。淘汰 `DJI_008.JPG` 时自动检索并合并移动：
- `DJI_008.DNG`
- `DJI_008.CR2`
- 其他同名不同格式文件

### 7.4 防覆盖

移入垃圾桶遇同名文件时，自动追加 `_conflict` 后缀：
```
DJI_008.JPG → DJI_008_conflict.JPG
```

---

## 8. 运行与部署

### 8.1 开发环境

```bash
# 后端
cd backend
pip install -r requirements.txt
python main.py

# 前端（另一个终端）
cd frontend
npm install
npm run dev
```

### 8.2 生产环境

```bash
# 构建前端
cd frontend && npm run build

# 后端自动挂载 frontend/dist 为静态文件
cd ../backend && python main.py
```

访问 `http://localhost:8000` 即可使用。

### 8.3 环境依赖

- Python >= 3.10
- Node.js >= 18
- pip 包：fastapi, uvicorn, pillow, numpy, rawpy, pillow-heif
- npm 包：react, react-dom, typescript, vite

---

## 9. 已知限制与后续规划

### 当前版本限制
1. RAW 预览提取依赖 rawpy（libraw），部分相机型号可能不支持
2. 感知哈希使用简化实现（DCT），精度略低于 ImageHash 库
3. exiftool 未安装时，RAW 元数据提取能力有限

### 后续规划
1. PyInstaller 单文件打包，实现零依赖部署
2. GPU 加速预览提取
3. 人脸识别辅助分组
4. 多语言支持

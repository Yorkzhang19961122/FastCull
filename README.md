# FastCull - 极速选片助手

本地化运行的极客选片工具。通过 RAW 预览提取、算法预筛、全键盘 A/B 对比大幅提升选片效率，分类软删除保障资产安全。

## 快速启动

### 方式一：使用打包好的可执行文件（推荐）

已打包为单文件可执行程序，无需安装任何依赖：

```bash
# 直接运行
./dist/FastCull

# 或使用启动脚本
./run.sh

# 指定端口
PORT=9000 ./dist/FastCull
```

程序启动后会自动打开浏览器访问 `http://localhost:8000`。

详细使用说明请参考 [用户指南](USER_GUIDE.md)。

### 方式二：从源码运行（开发环境）

#### 1. 安装依赖

```bash
# 后端
cd backend
python3 -m venv ../.venv
source ../.venv/bin/activate
pip install -r requirements.txt

# 前端
cd ../frontend
npm install
```

### 2. 构建前端

```bash
cd frontend
npm run build
```

### 3. 启动服务

```bash
source .venv/bin/activate
cd backend
python3 main.py
```

访问 http://localhost:8000

## 使用流程

1. **选择目录** — 浏览或直接输入照片文件夹路径
2. **静默扫描** — 后台提取预览、检测模糊/曝光、聚类相似组
3. **A/B 对比** — 全键盘操作决断去留
4. **查看结果** — 淘汰文件已移入 `.trash/` 隐藏目录

## 键盘控制

| 按键 | 动作 |
|------|------|
| `←` | 保留左图，淘汰右图 |
| `→` | 保留右图，淘汰左图 |
| `↑` | 双保（均保留） |
| `↓` | 双杀（均淘汰） |
| `Space` | 同步局部放大 200% |

## 支持格式

- **常规**: JPG, JPEG, PNG
- **Apple**: HEIC, HEIF
- **RAW**: CR2, CR3, DNG, NEF, ARW, RAF, ORF, RW2, PEF, SRW

## 垃圾桶分类

淘汰文件移入 `.trash/` 隐藏目录（软删除，可恢复）：

| 目录 | 说明 |
|------|------|
| `1_blurry_and_bad/` | 算法检测废片（失焦、死黑、过曝） |
| `2_duplicate_out/` | A/B 竞争淘汰的相似片 |
| `3_manual_delete/` | 双杀或主观淘汰 |

## 技术栈

- **后端**: Python + FastAPI + Pillow + rawpy + numpy
- **前端**: React + TypeScript + Vite
- **通信**: WebSocket 实时推送扫描进度
- **打包**: PyInstaller 单文件可执行

## 重新打包

如需重新打包为可执行文件：

```bash
# 安装 PyInstaller
source .venv/bin/activate
pip install pyinstaller

# 构建前端
cd frontend && npm run build && cd ..

# 打包
pyinstaller FastCull.spec --noconfirm
```

打包后的文件位于 `dist/FastCull`，大小约 53MB。

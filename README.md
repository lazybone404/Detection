# 医学影像检测平台

基于深度学习的医学影像目标检测与分类 Web 平台，支持 YOLO 目标检测（胸部 X 光、脑部 MRI）和 ResNet 分类（肺炎、脑肿瘤、肾脏疾病）。

## 功能特性

- **模型推理**：支持 YOLO 目标检测和 ResNet 分类，分类模型可选 GradCAM 热力图可视化
- **模型训练**：YOLO 模型训练，支持完整的超参数自定义（学习率、批量大小、数据增强等），训练日志实时推送
- **模型管理**：上传自定义 `.pt` 权重文件，自动注册到模型注册表，支持模型列表查看和删除
- **数据集管理**：支持 ZIP 压缩包和 YAML 配置文件上传，自动解压并识别数据集结构
- **训练分析**：多实验指标对比面板，ECharts 可视化（Loss / Precision / Recall / mAP 曲线）
- **视频流**：摄像头实时采集 + YOLO 推理，MJPEG 流推送

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Flask + Flask-CORS |
| 前端（主） | Vue 3 + TypeScript + Vite + Tailwind CSS + ECharts（`frontend-vue/`，构建产物由 Flask 托管） |
| 前端（旧版） | 原生 JavaScript (ES Modules) + Tailwind CSS (CDN) + ECharts（`frontend/`，保留参考，不再是入口） |
| 目标检测 | Ultralytics YOLO11 |
| 分类模型 | PyTorch (torchvision ResNet18/50) |
| 图像处理 | OpenCV + Pillow |
| 模板引擎 | Jinja2 |

## 项目结构

```
Detection/
├── run.py                          # 应用入口
├── app/
│   ├── app.py                      # Flask 工厂函数，蓝图注册，页面路由
│   ├── config/
│   │   └── settings.py             # 路径、模型、默认训练参数配置
│   ├── routes/
│   │   ├── infer_routes.py         # POST /api/infer/upload
│   │   ├── train_routes.py         # POST /api/train/train, /stop, /logs
│   │   ├── model_routes.py         # POST /api/model/upload, /list, /delete
│   │   ├── dataset_routes.py       # CRUD /api/dataset/*
│   │   ├── metrics_routes.py       # GET /api/metrics/*
│   │   └── stream_routes.py        # GET /api/stream/video
│   ├── services/                   # 业务逻辑层
│   │   ├── inference_service.py    # 推理分流（YOLO 检测 / ResNet 分类）
│   │   ├── train_service.py        # YOLO 训练（multiprocessing.Process）
│   │   ├── model_service.py        # 模型上传、注册表持久化
│   │   ├── dataset_service.py      # 数据集上传、解压、元数据管理
│   │   ├── metrics_service.py      # 训练指标读取（results.csv）
│   │   ├── stream_service.py       # OpenCV 摄像头采集 + 推理循环
│   │   └── train_log_service.py    # 训练日志（线程安全文件写入）
│   ├── models/                     # ML 模型加载器
│   │   ├── model_registry.py       # LRU 缓存（最多3个），装饰器注册，线程安全
│   │   ├── model_loader.py         # 自动发现并导入 models/ 下所有模块
│   │   ├── yolo_models.py          # YOLO 胸部 / 脑部检测模型
│   │   └── resnet_models.py        # 肺炎 / 脑肿瘤 / 肾脏分类模型
│   ├── utils/
│   │   ├── exceptions.py           # 自定义异常体系
│   │   ├── error_handler.py        # Flask errorhandler 全局异常拦截
│   │   ├── response.py             # 统一 JSON 响应格式
│   │   ├── logger.py               # RotatingFileHandler 日志（5MB × 5）
│   │   ├── gradcam.py              # GradCAM 热力图生成与叠加
│   │   ├── image_utils.py          # ImageNet 归一化预处理
│   │   └── file_utils.py           # ZIP 安全解压（Zip Slip 防护）
│   ├── core/
│   │   ├── train_queue.py          # 训练进程间通信队列
│   │   └── page_renderer.py        # Jinja2 页面布局组合
│   └── weights_models/             # 模型权重文件（Git 忽略，需自行获取）
├── frontend-vue/                   # 主前端（Vue 3 + TypeScript）
│   ├── src/
│   │   ├── views/                  # 5 个页面：Train / Infer / Dataset / ModelManage / Metrics
│   │   ├── components/             # 图表、通用组件、布局
│   │   ├── composables/            # useChart、usePolling
│   │   ├── api/                    # 按模块拆分的请求层
│   │   ├── router/index.ts         # hash 路由
│   │   └── styles/theme.css
│   ├── vite.config.ts
│   └── dist/                       # 构建产物（Git 忽略），由 Flask 托管
├── frontend/                       # 旧版前端（Jinja2 + 原生 JS，保留参考）
│   ├── layout/
│   │   └── base.html               # 公共布局（左侧导航 + Tailwind CSS CDN）
│   ├── pages/                      # 各页面 HTML
│   │   ├── train.html              # 模型训练页
│   │   ├── infer.html              # 模型推理页
│   │   ├── dataset.html            # 数据集管理页
│   │   ├── model_manage.html       # 模型管理页
│   │   └── metrics.html            # 训练指标分析页
│   └── js/
│       ├── pages/                  # 页面逻辑（ES Modules）
│       ├── services/               # 业务逻辑层（参数校验、编排）
│       ├── api/                    # 底层 HTTP 请求
│       └── utils/                  # fetch 封装、DOM/状态/图表工具
└── uploaded_datasets/              # 用户上传的数据集（Git 忽略）
```

## 快速开始

### 环境要求

- Python 3.8+
- Node.js 18+（构建 `frontend-vue` 时需要）
- CUDA 兼容 GPU（可选，无 GPU 时自动回退到 CPU）

### 安装依赖

```bash
pip install flask flask-cors ultralytics torch torchvision opencv-python pillow pandas pyyaml
```

### 获取模型权重

模型权重文件位于 `app/weights_models/`，因体积较大已加入 `.gitignore`，需自行获取：

| 文件 | 用途 |
|------|------|
| `yl_chest.pt` | YOLO 胸部 X 光检测 |
| `yl_brain.pt` | YOLO 脑部 MRI 检测 |
| `pneumonia_model.pth` | ResNet50 肺炎二分类 |
| `brain_tumor_model.pth` | ResNet18 脑肿瘤四分类 |
| `kidney_model.pth` | ResNet18 肾脏疾病四分类 |

YOLO 基础权重（`yolo11n.pt` ~ `yolo11x.pt`）由 Ultralytics 在首次使用时自动下载。

### 构建前端

仓库不含构建产物，首次运行前先构建：

```bash
cd frontend-vue
npm install
npm run build
```

### 启动

```bash
python run.py
```

服务默认运行在 `http://localhost:5050`，Debug 模式开启，Flask 托管 `frontend-vue/dist`。

### 前端开发模式

需要热更新时开两个终端：

```bash
# 终端 1
python run.py                    # 5050

# 终端 2
cd frontend-vue && npm run dev   # 5173，/api 已代理到 5050
```

## 前端页面

路由为 hash 模式，实际访问形如 `http://localhost:5050/#/train`。

| 路由 | 页面 | 功能 |
|------|------|------|
| `/` 或 `/train` | 模型训练 | YOLO 训练任务配置与启动，支持数据集选择、模型规模、全部超参数调整，实时日志输出 |
| `/infer` | 模型推理 | 上传医学影像，选择预置模型进行检测或分类，支持 GradCAM 热力图 |
| `/dataset` | 数据集管理 | 上传数据集（ZIP/YAML），查看已上传数据集列表 |
| `/model_manage` | 模型管理 | 上传自定义 `.pt` 模型文件，查看/删除已上传模型 |
| `/metrics` | 指标分析 | 多实验指标对比，ECharts 图表展示 Loss/Precision/Recall/mAP，支持文件浏览 |

## API 端点

成功响应格式：`{"code": 200, "msg": "success", "data": {...}}`；异常响应通过 `error_handler` 统一拦截，格式：`{"status": "error", "message": "...", "code": 400, "error_code": 1001}`

### 推理

| 方法 | 端点 | 说明 |
|------|------|------|
| POST | `/api/infer/upload?model=<name>&heatmap=<bool>` | 上传图片进行推理，支持 form-data 上传 |

### 训练

| 方法 | 端点 | 说明 |
|------|------|------|
| POST | `/api/train/train` | 启动训练任务（JSON body 传入参数） |
| POST | `/api/train/stop` | 停止当前训练 |
| GET | `/api/train/logs` | 获取训练日志（前端每3秒轮询） |
| GET | `/api/train/status` | 获取当前训练状态 |
| GET | `/api/train/history` | 获取历史训练任务列表 |

### 模型管理

| 方法 | 端点 | 说明 |
|------|------|------|
| POST | `/api/model/upload` | 上传自定义模型（.pt 文件） |
| GET | `/api/model/list` | 获取模型列表 |
| POST | `/api/model/delete` | 删除指定模型（JSON body: `{"name": "..."}`） |

### 数据集

| 方法 | 端点 | 说明 |
|------|------|------|
| POST | `/api/dataset/upload` | 上传数据集（ZIP/YAML） |
| GET | `/api/dataset/list` | 获取数据集列表 |
| DELETE | `/api/dataset/<id>` | 删除指定数据集 |

### 指标

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/metrics/projects` | 获取项目列表 |
| GET | `/api/metrics/experiments?project=` | 获取实验列表 |
| GET | `/api/metrics/metrics?project=&exp=` | 获取 results.csv 指标数据 |
| GET | `/api/metrics/files?project=&exp=` | 浏览训练输出文件 |
| GET | `/api/metrics/file?project=&exp=&path=` | 获取指定文件内容 |

### 视频流

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/stream/video` | 摄像头实时 MJPEG 视频流（YOLO 推理叠加） |

## 预置模型

| 注册名 | 类型 | 架构 | 任务 | 类别 |
|--------|------|------|------|------|
| `yolo` | 检测 | YOLO11 | 胸部 X 光病灶检测 | — |
| `yolo_brain` | 检测 | YOLO11 | 脑部 MRI 病灶检测 | — |
| `pneumonia` | 分类 | ResNet50 | 肺炎分类 | 2（正常 / 肺炎） |
| `brain_tumor` | 分类 | ResNet18 | 脑肿瘤分类 | 4（胶质瘤 / 脑膜瘤 / 无肿瘤 / 垂体腺瘤） |
| `kidney` | 分类 | ResNet18 | 肾脏疾病分类 | 4（囊肿 / 正常 / 结石 / 肿瘤） |

自定义上传的模型以 `yolo_<时间戳>_<文件名>` 格式自动注册。

## 配置说明

主要配置项位于 [app/config/settings.py](app/config/settings.py)：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `DEVICE` | `cuda:0` / `cpu` | 推理设备，自动检测 CUDA |
| `MODEL_SIZES` | n/s/m/l/x | YOLO11 可用模型规模 |
| `DEFAULT_TRAIN_CONFIG.epochs` | 50 | 默认训练轮数 |
| `DEFAULT_TRAIN_CONFIG.batch` | 16 | 默认批量大小 |
| `DEFAULT_TRAIN_CONFIG.imgsz` | 640 | 默认输入图像尺寸 |
| `DEFAULT_TRAIN_CONFIG.optimizer` | SGD | 默认优化器 |

服务端口在 [run.py](run.py) 中配置，默认为 `5050`。

## 模型注册表机制

模型通过装饰器注册，首次调用时懒加载，并缓存在 LRU `OrderedDict` 中（最多 3 个模型，线程安全）：

```python
@register_model("pneumonia")
def load_pneumonia_model():
    return _load_resnet("resnet50", num_classes=1, weight_path=...)
```

启动时 `auto_load_models()` 自动发现并导入 `app/models/` 下的所有模块，触发装饰器注册。

## 训练架构

训练在独立的 `multiprocessing.Process` 中运行，通过 `multiprocessing.Queue` 将结构化日志（start/batch/end/error）传回主进程。前端每 3 秒轮询 `/api/train/logs` 消费日志。

## 安全措施

- **Zip Slip 防护**：[app/utils/file_utils.py](app/utils/file_utils.py) 中解压时校验路径，防止目录穿越攻击
- **路径穿越检查**：[app/services/metrics_service.py](app/services/metrics_service.py) 中验证文件访问路径
- **文件名过滤**：模型上传使用 `werkzeug.utils.secure_filename` 过滤恶意文件名

## API 异常响应

```json
{
  "status": "error",
  "message": "错误描述",
  "code": 400,
  "error_code": 1001
}
```

异常体系定义在 [app/utils/exceptions.py](app/utils/exceptions.py)，全局拦截器在 [app/utils/error_handler.py](app/utils/error_handler.py)。

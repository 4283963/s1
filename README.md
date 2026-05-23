# 古籍残卷修复系统 - 启动说明

## 系统架构

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Vue 前端 (5173) │────▶│ Java 后端 (8081) │────▶│ Python 后端(8000)│
│  对比工作台       │     │  元数据管理       │     │  图像处理         │
└─────────────────┘     └─────────────────┘     └─────────────────┘
       │                        │                        │
       └──────── REST API ──────┴──────── REST API ───────┘
```

## 端口说明

| 服务 | 端口 | 说明 |
|------|------|------|
| Vue 前端 | 5173 | 对比工作台界面 |
| Java 后端 | 8081 | 元数据管理 API |
| Python 后端 | 8000 | 图像处理 API |
| H2 控制台 | 8081/api/h2-console | 数据库管理 |

## 快速启动

### 方式一：Docker Compose（推荐）

```bash
cd /Users/kl/Documents/trae_projects/s1
docker-compose up -d
```

启动后访问：http://localhost:5173

### 方式二：本地开发启动

#### 1. 启动 Python 图像处理后端

```bash
cd python-backend
pip install -r requirements.txt
python run.py
```

服务地址：http://localhost:8000

#### 2. 启动 Java 业务管理后端

```bash
cd java-backend
mvn spring-boot:run
```

服务地址：http://localhost:8081/api

#### 3. 启动 Vue 前端

```bash
cd vue-frontend
npm install
npm run dev
```

访问地址：http://localhost:5173

## API 接口文档

### Python 图像处理服务

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/image/upload | 上传图片 |
| POST | /api/image/process/{imageId} | 处理图片（对比度增强+去底色） |
| GET | /api/image/tile/{imageId}/{level}/{row}/{col} | 获取瓦片 |
| GET | /api/image/tiles-meta/{imageId} | 获取瓦片元数据 |
| GET | /api/image/download/{imageId} | 下载处理后图片 |
| DELETE | /api/image/{imageId} | 删除图片 |

### Java 业务管理服务

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/images/upload | 上传图片（含元数据） |
| POST | /api/images/{imageId}/process | 触发图像处理 |
| GET | /api/images | 获取图片列表 |
| GET | /api/images/{imageId} | 获取图片详情 |
| GET | /api/images/status/{status} | 按状态查询 |
| PATCH | /api/images/{imageId}/metadata | 更新元数据 |
| DELETE | /api/images/{imageId} | 删除图片 |

## 处理状态说明

| 状态 | 说明 |
|------|------|
| UPLOADED | 已上传，待处理 |
| PROCESSING | 处理中 |
| PROCESSED | 处理完成 |
| FAILED | 处理失败 |

## 支持的图片格式

JPG, JPEG, PNG, TIFF, BMP

## 瓦片加载说明

系统采用瓦片金字塔（Tiled Pyramid）策略：

- 基础瓦片大小：256×256 像素
- 多级金字塔：每上一级尺寸减半
- 视口渲染：仅渲染可视区域内的瓦片
- 支持缩放和平移操作

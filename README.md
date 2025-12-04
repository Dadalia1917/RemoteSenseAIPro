# 基于计算机图像检测与大模型反馈的遥感卫星系统

这是一个基于计算机视觉和大语言模型的遥感卫星图像分析系统，用于检测和识别遥感图像中的目标，并提供智能分析反馈。

## 🏗️ 系统架构

### 📋 架构概览

```mermaid
graph TD
    %% 前端层
    subgraph Frontend["🖥️ 前端层 (Vue.js)"]
        direction TB
        UI[用户界面]
        ImagePage[图像检测页面]
        MonitorPage[实时监控页面]
        AnalysisPage[分析报告页面]
        UserPage[用户管理页面]
        
        UI --- ImagePage
        UI --- MonitorPage
        UI --- AnalysisPage
        UI --- UserPage
    end

    %% 业务逻辑层
    subgraph Backend["⚙️ 业务逻辑层 (Spring Boot)"]
        direction TB
        subgraph Controllers["控制器层"]
            PredController[预测控制器]
            UserController[用户控制器]
            ImageController[图像控制器]
            AnalysisController[分析控制器]
        end
        
        subgraph Services["服务层"]
            DetectionService[检测服务]
            UserService[用户服务]
            ImageService[图像服务]
            ReportService[报告服务]
        end
        
        subgraph Mappers["数据访问层"]
            UserMapper[用户映射器]
            DetectionMapper[检测记录映射器]
            ImageMapper[图像记录映射器]
        end
        
        Controllers --- Services
        Services --- Mappers
    end

    %% AI推理层
    subgraph AILayer["🤖 AI推理层 (FastAPI)"]
        direction TB
        FastAPIApp[FastAPI应用]
        
        subgraph ModelEngine["模型引擎"]
            YOLOModel[YOLO模型]
            ObjectDetector[目标检测器]
            FeatureExtractor[特征提取器]
        end
        
        subgraph AIAssistant["AI助手服务"]
            ChatAPI[ChatAPI]
            DeepSeek[DeepSeek API]
            Qwen[Qwen API]
            LocalModels[本地模型服务]
        end
        
        FastAPIApp --- ModelEngine
        FastAPIApp --- AIAssistant
    end

    %% 数据存储层
    subgraph Storage["💾 数据存储层"]
        direction LR
        MySQL[(MySQL数据库)]
        FileStorage[(文件存储)]
        
        subgraph Tables["数据表"]
            UserTable[用户表]
            DetectionTable[检测记录表]
            ImageTable[图像记录表]
            ObjectTable[目标类别表]
        end
        
        MySQL --- Tables
    end

    %% 外部服务
    subgraph External["🌐 外部服务"]
        direction TB
        OnlineAI[在线AI服务]
        LMStudio[本地LM-Studio]
        LANAI[局域网AI服务]
        SatelliteAPI[卫星数据API]
    end

    %% 连接关系
    Frontend -.-> Backend
    Backend -.-> AILayer
    Backend -.-> Storage
    AILayer -.-> External
    AILayer -.-> Storage
    
    %% 样式
    classDef frontendStyle fill:#e3f2fd,stroke:#1976d2,stroke-width:2px
    classDef backendStyle fill:#e8f5e8,stroke:#388e3c,stroke-width:2px
    classDef aiStyle fill:#fce4ec,stroke:#c2185b,stroke-width:2px
    classDef storageStyle fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px
    classDef externalStyle fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    
    class Frontend,UI,ImagePage,MonitorPage,AnalysisPage,UserPage frontendStyle
    class Backend,Controllers,Services,Mappers,PredController,UserController,ImageController,AnalysisController,DetectionService,UserService,ImageService,ReportService,UserMapper,DetectionMapper,ImageMapper backendStyle
    class AILayer,FastAPIApp,ModelEngine,AIAssistant,YOLOModel,ObjectDetector,FeatureExtractor,ChatAPI,DeepSeek,Qwen,LocalModels aiStyle
    class Storage,MySQL,FileStorage,Tables,UserTable,DetectionTable,ImageTable,ObjectTable storageStyle
    class External,OnlineAI,LMStudio,LANAI,SatelliteAPI externalStyle
```

---

## 🗄️ 数据模型设计

### 📊 实体关系图

```mermaid
classDiagram
    %% 实体类
    class User {
        +Integer id
        +String username
        +String password
        +String name
        +String email
        +String role
        +Date createTime
    }
    
    class DetectionRecord {
        +Integer id
        +String recordId
        +String imagePath
        +String resultPath
        +String detectedObjects
        +String coordinates
        +Double confidence
        +String username
        +DateTime detectionTime
        +String aiModel
        +String suggestion
    }
    
    class SatelliteImage {
        +Integer id
        +String imageId
        +String originalPath
        +String processedPath
        +String resolution
        +String captureTime
        +String location
        +String satellite
        +String weather
        +DateTime uploadTime
    }
    
    class ObjectCategory {
        +Integer id
        +String categoryName
        +String description
        +String color
        +Boolean isActive
    }
    
    %% 控制器类
    class PredictionController {
        -DetectionService detectionService
        -RestTemplate restTemplate
        +detectObjects() Result
        +uploadImage() Result
        +getDetectionHistory() Result
    }
    
    %% 服务类
    class FastAPIService {
        -YOLOModel model
        -LangChainChatAPI chatAPI
        +detectSatelliteObjects() Dict
        +generateAnalysis() String
        +extractFeatures() Array
        +analyzeTerrain() Dict
    }
    
    %% 关系定义
    User "1" --> "*" DetectionRecord : creates
    SatelliteImage "1" --> "*" DetectionRecord : analyzed_in
    ObjectCategory "1" --> "*" DetectionRecord : contains
    
    PredictionController --> FastAPIService : calls
    FastAPIService --> SatelliteImage : processes
```

---

## 🔄 系统流程设计

### ⏱️ 遥感图像检测流程时序图

```mermaid
sequenceDiagram
    participant U as 🛰️ 分析师
    participant V as 💻 Vue前端
    participant S as ⚙️ Spring Boot
    participant F as 🤖 FastAPI AI服务
    participant Y as 🎯 RT-DETR模型
    participant A as 🧠 AI助手
    participant D as 💾 数据库
    
    Note over U,D: 📤 卫星图像上传阶段
    U->>V: 1. 上传遥感图像
    V->>S: 2. POST /api/satellite/upload
    S->>D: 3. 保存图像信息
    
    Note over U,A: 🔍 目标检测阶段
    U->>V: 4. 开始目标检测
    V->>S: 5. POST /api/satellite/detect
    S->>F: 6. 转发检测请求
    F->>Y: 7. 加载模型并分析
    Y->>Y: 8. 目标检测处理
    Y-->>F: 9. 返回检测结果
    
    Note over F,A: 🧠 智能分析阶段
    alt 分析师选择AI助手
        F->>A: 10. 发送检测结果
        A->>A: 11. 生成地理分析
        A-->>F: 12. 返回分析报告
    end
    
    Note over S,D: 💾 结果保存阶段
    F-->>S: 13. 返回完整结果
    S->>D: 14. 保存检测记录
    S-->>V: 15. 返回检测结果
    V-->>U: 16. 展示目标检测结果
```

---

本项目采用前后端分离架构，包含三个主要组件：

1. **前端(Vue)**：基于Vue3+TypeScript构建的用户界面，提供图像上传、检测结果展示和历史记录查询等功能。
2. **后端(SpringBoot)**：负责用户管理、数据存储和请求转发的Java服务。
3. **AI模型服务(FastAPI)**：基于FastAPI+LangChain构建的高性能Python服务，支持异步处理和高并发，提供图像分析和智能诊断功能。

## 主要功能

- 遥感图像目标检测与识别（支持20种目标类别）
- 目标检测结果可视化
- 实时摄像头监控模式
- 基于大语言模型的智能分析与建议
- 历史记录管理与查询
- 用户权限管理系统

## 技术栈

- **前端**：Vue 3.5、TypeScript 5.7、Element Plus 2.9、Vite 6.0
- **后端**：Spring Boot 4.0.0、MyBatis-Plus 3.5.15、MySQL
- **AI服务**：FastAPI、LangChain、YOLOv8、SocketIO
- **Java版本**：JDK 25 + Lombok 1.18.40
- **Python版本**：Python 3.11+
- **部署**：Docker (可选)

## 🚀 最新更新

### 版本升级 (2025年12月)

#### 🔥 高并发性能优化
- **AI服务重构**：从Flask迁移到FastAPI
  - 支持异步处理，显著提升并发性能
  - 集成LangChain进行AI模型调用
  - 使用SocketIO实现实时通信
  - 线程池优化DETR模型推理
- **前端优化**：
  - 请求队列和并发控制
  - 防抖节流机制
  - WebSocket消息队列和重连机制
- **后端优化**：
  - Tomcat线程池配置优化
  - 虚拟线程支持（JDK 25）
  - 异步任务执行器配置

#### ⬆️ 技术栈升级
- **JDK升级**：JDK 24 → JDK 25
  - Lombok 1.18.40 支持 JDK 25
- **Spring Boot升级**：3.5.4 → 4.0.0
  - MyBatis-Plus 3.5.15 (spring-boot4-starter)
- **前端升级**：
  - Vue 3.5.13、Vite 6.0.5
  - Element Plus 2.9.1
  - TypeScript 5.7.2

#### 🤖 AI模型更新
- **Qwen3模型优化**：
  - 非思考模式：qwen/qwen3-4b-2507
  - 思考模式：qwen/qwen3-4b-thinking-2507
- **Qwen-VL升级**：Qwen2.5-VL → Qwen3-VL

## 快速开始

### 前提条件

- **JDK 25** (最新版本，支持虚拟线程和性能优化)
- Node.js 16+
- Python 3.11+
- MySQL 8.0+
- CUDA支持的GPU (推荐用于模型推理)
- LM-Studio (用于本地部署大模型)

### 数据库配置

1. 创建名为`ai`的数据库
2. 运行`database.sql`脚本初始化数据库结构

### 后端服务启动

1. 进入springboot目录
2. 使用Maven构建项目：`mvn clean package`
3. 运行生成的jar文件：`java -jar target/Kcsj-0.0.1-SNAPSHOT.jar`

### AI服务启动

1. 进入fastapi目录
2. 安装依赖：`pip install -r requirements.txt`
3. 启动FastAPI服务：
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 5000 --reload
   ```

### 前端启动

1. 进入vue目录
2. 安装依赖：`npm install`
3. 启动开发服务器：`npm run dev`
4. 构建生产版本：`npm run build`

## 大模型部署与使用

本系统支持多种大模型部署方式，用于生成遥感图像分析报告和建议：

### 支持的模型

- **云端API模型**
  - Deepseek-R1
  - Qwen

- **局域网部署模型**
  - Deepseek-R1-LAN
  - Qwen3-LAN
  - Qwen3-VL-LAN
  - Qwen2.5-Omni-LAN
  - Gemma3-LAN

- **本地部署模型**
  - Deepseek-R1-Local
  - Qwen3-Local
  - Qwen3-VL-Local
  - Qwen2.5-Omni-Local
  - Gemma3-Local

### 使用LM-Studio进行本地部署

1. 下载并安装 [LM-Studio](https://lmstudio.ai/)
2. 从Hugging Face或其他来源下载所需模型（如Deepseek-R1、Qwen等）
3. 在LM-Studio中加载模型
4. 启动本地API服务器（通常在http://localhost:1234）
5. 在系统设置中选择对应的"本地"模型选项

### 思考模式

系统支持开启思考模式（thinkMode），启用后大模型会提供更详细的分析过程和检测依据，适合科学研究和详细分析使用。

## 系统访问

- 前端页面：http://localhost:3000
- Spring Boot 后端：http://localhost:9999
- FastAPI AI 服务：http://localhost:5000

### 默认登录账号

- **管理员账号**：admin
- **密码**：admin123

## 使用说明

1. 访问系统前端界面
2. 使用默认管理员账号登录：admin/admin123
3. 进入系统后可以进行遥感图像的目标检测和分析
4. 选择合适的大模型进行智能分析和反馈

## 实现目标检测的类别

系统目前支持以下20种遥感目标的检测：

1. 港口 (Harbor)
2. 船舶 (Ship)
3. 储油罐 (Storage tank)
4. 烟囱 (Chimney)
5. 水坝 (Dam)
6. 火车站 (Train station)
7. 篮球场 (Basketball court)
8. 机场 (Airport)
9. 高速服务区 (Expressway service area)
10. 飞机 (Airplane)
11. 棒球场 (Baseball field)
12. 高速收费站 (Expressway toll station)
13. 车辆 (Vehicle)
14. 高尔夫场 (Golf field)
15. 桥梁 (Bridge)
16. 田径场 (Track field)
17. 立交桥 (Overpass)
18. 风车 (Windmill)
19. 网球场 (Tennis court)
20. 体育场 (Stadium)

## 模型信息

### 遥感图像检测模型

本系统主要使用RT-DETR模型对遥感图像进行目标检测和识别，同时支持YOLOv8模型。预训练模型存储在`fastapi/weights/`目录下。

### 大语言模型

支持多种大语言模型，既可以通过API密钥访问云端模型，也可以通过LM-Studio在本地部署运行。系统会根据选定的模型自动配置请求参数。

## 许可证

MIT

## 贡献

欢迎提交问题和贡献代码，请通过创建Issue或Pull Request参与项目开发。

## 致谢

感谢所有为本项目提供支持和贡献的人员。
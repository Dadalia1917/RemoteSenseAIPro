# -*- coding: utf-8 -*-
"""
FastAPI + LangChain 遥感卫星检测系统
支持高并发处理，WebSocket实时通信
"""
import json
import os
import subprocess
import asyncio
from typing import Optional
from contextlib import asynccontextmanager

import cv2
import httpx
import aiofiles
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import socketio
from pydantic import BaseModel
from ultralytics import YOLO

from utils.predict_img import ImagePredictor
from utils.chat_langchain import LangChainChatAPI


# Pydantic模型定义
class PredictImgRequest(BaseModel):
    username: str
    weight: str
    conf: float
    startTime: str
    inputImg: str
    ai: Optional[str] = None
    thinkMode: Optional[bool] = False


class TestThinkModeRequest(BaseModel):
    thinkMode: Optional[bool] = False


# 全局配置
class AppConfig:
    DEEPSEEK_API_KEY = 'sk-e81dacdd9f93432b831de696176df1a6'
    QWEN_API_KEY = 'sk-lluefpkltgpoobuybmjbsjfpqmrngxpaqfpkesbqwwmhgykz'
    PATHS = {
        'download': './runs/video/download.mp4',
        'output': './runs/video/output.mp4',
        'camera_output': "./runs/video/camera_output.avi",
        'video_output': "./runs/video/camera_output.avi"
    }


# Socket.IO 服务器
sio = socketio.AsyncServer(async_mode='asgi', cors_allowed_origins='*')


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    os.makedirs('./runs/video', exist_ok=True)
    os.makedirs('./runs', exist_ok=True)
    print("FastAPI + LangChain 遥感卫星检测系统启动...")
    yield
    # 关闭时清理
    print("系统关闭...")


# FastAPI应用
app = FastAPI(
    title="遥感卫星检测系统API",
    description="基于FastAPI + LangChain的高并发遥感目标检测与AI分析系统",
    version="2.0.0",
    lifespan=lifespan
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Socket.IO挂载
socket_app = socketio.ASGIApp(sio, app)


# 全局状态
class AppState:
    recording = False
    data = {}


state = AppState()


# Socket.IO事件处理
@sio.event
async def connect(sid, environ):
    print(f"WebSocket connected: {sid}")
    await sio.emit('message', {'data': 'Connected to WebSocket server!'}, to=sid)


@sio.event
async def disconnect(sid):
    print(f"WebSocket disconnected: {sid}")


# 工具函数
def get_file_names(directory: str) -> list:
    """获取指定文件夹中的所有文件名"""
    try:
        return [f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory, f))]
    except Exception as e:
        print(f"发生错误: {e}")
        return []


def process_list(input_list: list) -> list:
    """去重并处理标签列表"""
    unique_list = []
    seen = set()
    for item in input_list:
        if item not in seen:
            seen.add(item)
            unique_list.append(item)
    if '正常' in unique_list and len(unique_list) > 1:
        unique_list = [item for item in unique_list if item != '正常']
    return unique_list


async def upload_file(file_path: str) -> Optional[str]:
    """异步上传文件"""
    upload_url = "http://localhost:9999/files/upload"
    try:
        async with aiofiles.open(file_path, 'rb') as f:
            content = await f.read()
        
        async with httpx.AsyncClient() as client:
            files = {'file': (os.path.basename(file_path), content)}
            response = await client.post(upload_url, files=files, timeout=60.0)
            if response.status_code == 200:
                print("文件上传成功！")
                return response.json()['data']
            else:
                print("文件上传失败！")
                return None
    except Exception as e:
        print(f"上传文件时发生错误: {e}")
        return None


async def save_data(data: dict, path: str):
    """异步保存数据到服务器"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                path,
                json=data,
                headers={'Content-Type': 'application/json'},
                timeout=30.0
            )
            if response.status_code == 200:
                print("记录上传成功！")
            else:
                print(f"记录上传失败，状态码: {response.status_code}")
    except Exception as e:
        print(f"上传记录时发生错误: {e}")


async def download_file(url: str, save_path: str) -> bool:
    """异步下载文件"""
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    try:
        async with httpx.AsyncClient() as client:
            async with client.stream('GET', url) as response:
                response.raise_for_status()
                async with aiofiles.open(save_path, 'wb') as f:
                    async for chunk in response.aiter_bytes(chunk_size=8192):
                        await f.write(chunk)
        print(f"文件已成功下载并保存到 {save_path}")
        return True
    except Exception as e:
        print(f"下载失败: {e}")
        return False


def cleanup_files(file_paths: list):
    """清理文件"""
    for path in file_paths:
        if os.path.exists(path):
            os.remove(path)


def get_video_duration(path: str) -> float:
    """获取视频总时长（秒）"""
    try:
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            return 0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        cap.release()
        return total_frames / fps if fps > 0 else 0
    except Exception:
        return 0


# API路由
@app.get("/file_names")
async def file_names():
    """模型列表接口"""
    weight_items = [{'value': name, 'label': name} for name in get_file_names("./weights")]
    return {'weight_items': weight_items}


@app.post("/predictImg")
async def predict_img(request: PredictImgRequest):
    """图片预测接口"""
    print(f"接收到的请求数据: {request}")
    print(f"thinkMode值: {request.thinkMode}, 类型: {type(request.thinkMode)}")
    
    # 执行预测
    predictor = ImagePredictor(
        weights_path=f'./weights/{request.weight}',
        img_path=request.inputImg,
        save_path='./runs/result.jpg',
        conf=request.conf
    )
    results = await predictor.predict()
    
    # 上传结果图片
    uploaded_url = await upload_file('./runs/result.jpg')
    
    response_data = {
        "username": request.username,
        "weight": request.weight,
        "conf": request.conf,
        "startTime": request.startTime,
        "inputImg": request.inputImg,
        "ai": request.ai,
        "thinkMode": request.thinkMode
    }
    
    if results['labels'] != '预测失败' and results['labels'] != '模型兼容性错误':
        response_data.update({
            "status": 200,
            "message": "预测成功",
            "outImg": uploaded_url,
            "allTime": results['allTime'],
            "confidence": json.dumps(results['confidences']),
            "label": json.dumps(results['labels'])
        })
        
        # 生成AI建议
        if request.ai:
            chat = LangChainChatAPI(
                deepseek_api_key=AppConfig.DEEPSEEK_API_KEY,
                qwen_api_key=AppConfig.QWEN_API_KEY
            )
            
            list_input = process_list(results['labels'])
            text = "我用YOLO检测出"
            for i in list_input:
                text += i + "，"
            text += "请你作为一名经验丰富的卫星遥感专家，针对这些检测结果，分析可能的应用场景和实际价值。请提供实质性的分析和建议。"
            
            messages = [{"role": "user", "content": text}]
            
            # 根据AI类型调用对应方法
            ai_methods = {
                'Deepseek-R1': chat.deepseek_request,
                'Qwen': chat.qwen_request,
                'Deepseek-R1-LAN': chat.lan_deepseek_request,
                'Qwen3-LAN': lambda m: chat.lan_qwen3_request(m, think_mode=request.thinkMode),
                'Qwen3-VL-LAN': chat.lan_qwen3_vl_request,
                'Qwen2.5-Omni-LAN': chat.lan_qwen25_omni_request,
                'Gemma3-LAN': chat.lan_gemma_request,
                'Deepseek-R1-Local': chat.local_deepseek_request,
                'Qwen3-Local': lambda m: chat.local_qwen3_request(m, think_mode=request.thinkMode),
                'Qwen3-VL-Local': chat.local_qwen3_vl_request,
                'Qwen2.5-Omni-Local': chat.local_qwen25_omni_request,
                'Gemma3-Local': chat.local_gemma_request,
            }
            
            await sio.emit('message', {'data': f'已检测完成，正在生成{request.ai}建议！'})
            
            if request.ai in ai_methods:
                response_data["suggestion"] = await ai_methods[request.ai](messages)
            else:
                response_data["suggestion"] = ""
        else:
            response_data["suggestion"] = ""
    else:
        response_data.update({
            "status": 400,
            "message": "模型兼容性错误，请尝试使用其他模型" if results['labels'] == '模型兼容性错误' else "该图片无法识别，请重新上传！",
            "suggestion": ""
        })
    
    # 清理临时文件
    path = request.inputImg.split('/')[-1]
    if os.path.exists('./' + path):
        os.remove('./' + path)
    
    return JSONResponse(content=response_data)


@app.get("/predictVideo")
async def predict_video(
    username: str,
    weight: str,
    conf: float,
    startTime: str,
    inputVideo: str,
    ai: Optional[str] = None,
    thinkMode: Optional[bool] = False
):
    """视频预测接口 - 流式响应"""
    print(f"视频预测请求: thinkMode={thinkMode}")
    
    state.data = {
        "username": username,
        "weight": weight,
        "conf": conf,
        "startTime": startTime,
        "ai": ai,
        "thinkMode": thinkMode
    }
    
    if not all([username, weight, conf]):
        return JSONResponse(content={"status": 400, "message": "参数不完整", "code": -1})
    
    await sio.emit('message', {'data': '正在加载，请稍等！'})
    
    # 下载视频
    if not await download_file(inputVideo, AppConfig.PATHS['download']):
        return JSONResponse(content={"status": 400, "message": "视频下载失败", "code": -1})
    
    state.data["inputVideo"] = inputVideo
    
    async def generate():
        model = YOLO(f'./weights/{weight}')
        cap = cv2.VideoCapture(AppConfig.PATHS['download'])
        
        if not cap.isOpened():
            yield b''
            return
        
        frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        video_writer = cv2.VideoWriter(
            AppConfig.PATHS['video_output'],
            cv2.VideoWriter_fourcc(*'XVID'),
            30,
            (frame_width, frame_height)
        )
        
        all_labels = []
        
        try:
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame = cv2.resize(frame, (640, 480))
                results = model.predict(source=frame, conf=conf, show=False)
                processed_frame = results[0].plot()
                video_writer.write(processed_frame)
                
                if len(results[0].boxes) > 0:
                    for box in results[0].boxes:
                        label_id = int(box.cls[0])
                        if label_id in results[0].names:
                            all_labels.append(results[0].names[label_id])
                
                _, jpeg = cv2.imencode('.jpg', processed_frame)
                yield b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n'
                
                await asyncio.sleep(0.001)  # 让出控制权
        finally:
            cap.release()
            video_writer.release()
            cv2.destroyAllWindows()
            
            await sio.emit('message', {'data': '处理完成，正在保存！'})
            
            # 处理AI建议
            if ai:
                chat = LangChainChatAPI(
                    deepseek_api_key=AppConfig.DEEPSEEK_API_KEY,
                    qwen_api_key=AppConfig.QWEN_API_KEY
                )
                
                unique_labels = process_list(all_labels)
                text = "我用YOLO检测出" + "，".join(unique_labels) + "，请分析这些目标的意义。"
                messages = [{"role": "user", "content": text}]
                
                ai_methods = {
                    'Deepseek-R1': chat.deepseek_request,
                    'Qwen': chat.qwen_request,
                    'Deepseek-R1-LAN': chat.lan_deepseek_request,
                    'Qwen3-LAN': lambda m: chat.lan_qwen3_request(m, think_mode=thinkMode),
                    'Qwen3-VL-LAN': chat.lan_qwen3_vl_request,
                    'Qwen2.5-Omni-LAN': chat.lan_qwen25_omni_request,
                    'Gemma3-LAN': chat.lan_gemma_request,
                    'Deepseek-R1-Local': chat.local_deepseek_request,
                    'Qwen3-Local': lambda m: chat.local_qwen3_request(m, think_mode=thinkMode),
                    'Qwen3-VL-Local': chat.local_qwen3_vl_request,
                    'Qwen2.5-Omni-Local': chat.local_qwen25_omni_request,
                    'Gemma3-Local': chat.local_gemma_request,
                }
                
                await sio.emit('message', {'data': f'正在生成{ai}建议！'})
                
                if ai in ai_methods:
                    suggestion = await ai_methods[ai](messages)
                    await sio.emit('suggestion', suggestion)
                    await sio.emit('message', {'data': 'AI建议生成完成！'})
            
            # 转换视频格式
            ffmpeg_cmd = f"ffmpeg -i {AppConfig.PATHS['video_output']} -vcodec libx264 {AppConfig.PATHS['output']} -y"
            process = await asyncio.create_subprocess_shell(
                ffmpeg_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await process.wait()
            
            # 上传结果
            uploaded_url = await upload_file(AppConfig.PATHS['output'])
            state.data["outVideo"] = uploaded_url
            await save_data(state.data, 'http://localhost:9999/videoRecords')
            
            cleanup_files([
                AppConfig.PATHS['download'],
                AppConfig.PATHS['output'],
                AppConfig.PATHS['video_output']
            ])
    
    return StreamingResponse(
        generate(),
        media_type='multipart/x-mixed-replace; boundary=frame'
    )


@app.get("/predictCamera")
async def predict_camera(
    username: str,
    weight: str,
    conf: float,
    startTime: str
):
    """摄像头视频流处理接口"""
    state.data = {
        "username": username,
        "weight": weight,
        "conf": conf,
        "startTime": startTime
    }
    state.recording = True
    
    await sio.emit('message', {'data': '正在加载，请稍等！'})
    
    async def generate():
        model = YOLO(f'./weights/{weight}')
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        video_writer = cv2.VideoWriter(
            AppConfig.PATHS['camera_output'],
            cv2.VideoWriter_fourcc(*'XVID'),
            20,
            (640, 480)
        )
        
        try:
            while state.recording:
                ret, frame = cap.read()
                if not ret:
                    break
                
                results = model.predict(source=frame, imgsz=640, conf=conf, show=False)
                processed_frame = results[0].plot()
                
                if state.recording and video_writer:
                    video_writer.write(processed_frame)
                
                _, jpeg = cv2.imencode('.jpg', processed_frame)
                yield b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n'
                
                await asyncio.sleep(0.001)
        finally:
            cap.release()
            video_writer.release()
            cv2.destroyAllWindows()
            
            await sio.emit('message', {'data': '处理完成，正在保存！'})
            
            # 转换格式
            ffmpeg_cmd = f"ffmpeg -i {AppConfig.PATHS['camera_output']} -vcodec libx264 {AppConfig.PATHS['output']} -y"
            process = await asyncio.create_subprocess_shell(
                ffmpeg_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await process.wait()
            
            uploaded_url = await upload_file(AppConfig.PATHS['output'])
            state.data["outVideo"] = uploaded_url
            await save_data(state.data, 'http://localhost:9999/cameraRecords')
            
            cleanup_files([
                AppConfig.PATHS['download'],
                AppConfig.PATHS['output'],
                AppConfig.PATHS['camera_output']
            ])
    
    return StreamingResponse(
        generate(),
        media_type='multipart/x-mixed-replace; boundary=frame'
    )


@app.get("/stopCamera")
async def stop_camera():
    """停止摄像头预测"""
    state.recording = False
    return {"status": 200, "message": "预测成功", "code": 0}


@app.post("/test_think_mode")
async def test_think_mode(request: TestThinkModeRequest):
    """测试思考模式参数传递接口"""
    print(f"测试接口接收到的thinkMode值: {request.thinkMode}")
    return {"status": "success", "received": request.thinkMode}


# 启动应用
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(socket_app, host='0.0.0.0', port=5000)

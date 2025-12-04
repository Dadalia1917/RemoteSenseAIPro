# -*- coding: utf-8 -*-
import json
import time
import asyncio
from concurrent.futures import ThreadPoolExecutor
from ultralytics import YOLO


class ImagePredictor:
    """异步图像预测器，支持高并发处理"""
    
    # 线程池用于运行同步的YOLO预测
    _executor = ThreadPoolExecutor(max_workers=4)
    
    def __init__(self, weights_path: str, img_path: str, save_path: str = "./runs/result.jpg", conf: float = 0.5):
        """
        初始化ImagePredictor类
        :param weights_path: 权重文件路径
        :param img_path: 输入图像路径
        :param save_path: 结果保存路径
        :param conf: 置信度阈值
        """
        self.model = YOLO(weights_path)
        self.conf = conf
        self.img_path = img_path
        self.save_path = save_path
        
        # 英文到中文的映射字典
        self.en_to_ch = {
            'harbor': '港口', 
            'ship': '船舶', 
            'storagetank': '储油罐', 
            'chimney': '烟囱', 
            'dam': '水坝', 
            'trainstation': '火车站', 
            'basketballcourt': '篮球场', 
            'airport': '机场', 
            'expressway-service-area': '高速服务区',
            'airplane': '飞机', 
            'baseballfield': '棒球场', 
            'expressway-toll-station': '高速收费站', 
            'vehicle': '车辆', 
            'golffield': '高尔夫场', 
            'bridge': '桥梁', 
            'groundtrackfield': '田径场', 
            'overpass': '立交桥', 
            'windmill': '风车',
            'tenniscourt': '网球场', 
            'stadium': '体育场'
        }

    def _sync_predict(self) -> dict:
        """同步预测方法（在线程池中执行）"""
        start_time = time.time()
        elapsed_time = 0

        try:
            results = self.model(source=self.img_path, conf=self.conf, half=True, save_conf=True)
            end_time = time.time()
            elapsed_time = end_time - start_time

            all_results = {
                'labels': [],
                'confidences': [],
                'allTime': f"{elapsed_time:.3f}秒"
            }

            if len(results) == 0 or not results[0].boxes:
                print("未检测到目标，请换一张图片。")
                return {
                    'labels': '预测失败',
                    'confidences': "0.00%",
                    'allTime': f"{elapsed_time:.3f}秒"
                }

            for result in results:
                boxes = result.boxes
                if not boxes.conf.numel() or not boxes.cls.numel():
                    continue

                for conf, cls in zip(boxes.conf, boxes.cls):
                    try:
                        cls_id = int(cls)
                        label_en = result.names[cls_id]
                        label = self.en_to_ch.get(label_en, label_en)
                        all_results['labels'].append(label)
                        all_results['confidences'].append(f"{conf * 100:.2f}%")
                    except Exception as e:
                        print(f"处理标签时出错: {e}")
                        all_results['labels'].append(result.names.get(cls_id, f"类别{cls_id}"))
                        all_results['confidences'].append(f"{conf * 100:.2f}%")

                result.save(filename=self.save_path)

            return all_results

        except AttributeError as ae:
            print(f"预测过程中发生模型兼容性错误: {ae}")
            end_time = time.time()
            elapsed_time = end_time - start_time
            return {
                'labels': '模型兼容性错误',
                'confidences': "0.00%",
                'allTime': f"{elapsed_time:.3f}秒"
            }
        except Exception as e:
            print(f"预测过程中发生异常: {e}")
            end_time = time.time()
            elapsed_time = end_time - start_time
            return {
                'labels': '预测失败',
                'confidences': "0.00%",
                'allTime': f"{elapsed_time:.3f}秒"
            }

    async def predict(self) -> dict:
        """异步预测方法"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self._executor, self._sync_predict)
    
    def predict_sync(self) -> dict:
        """同步预测方法（兼容旧代码）"""
        return self._sync_predict()


if __name__ == '__main__':
    import asyncio
    
    async def main():
        predictor = ImagePredictor("../weights/helmet_best.pt", "../test.jpg", save_path="../runs/result.jpg", conf=0.1)
        result = await predictor.predict()
        print(json.dumps(result['labels']))
        print(json.dumps(result['confidences']))
        print(result['allTime'])
    
    asyncio.run(main())

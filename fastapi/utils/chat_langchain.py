# -*- coding: utf-8 -*-
"""
LangChain 集成的聊天API
支持异步调用，高并发处理
"""
import asyncio
from typing import List, Dict, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser
import httpx


class LangChainChatAPI:
    """基于LangChain的聊天API，支持多种模型和部署方式"""
    
    def __init__(self, deepseek_api_key: Optional[str] = None, qwen_api_key: Optional[str] = None):
        self.deepseek_api_key = deepseek_api_key
        self.qwen_api_key = qwen_api_key
        
        # 局域网和本地配置
        self.lan_base_url = "http://192.168.1.108:1234/v1"
        self.local_base_url = "http://127.0.0.1:1234/v1"
        
        # 输出解析器
        self.output_parser = StrOutputParser()
        
        # 初始化各种模型客户端
        self._init_clients()
    
    def _init_clients(self):
        """初始化LangChain客户端"""
        # DeepSeek 在线API
        if self.deepseek_api_key:
            self.deepseek_client = ChatOpenAI(
                api_key=self.deepseek_api_key,
                base_url="https://api.deepseek.com/v1",
                model="deepseek-chat",
                temperature=0.7,
                max_tokens=2000
            )
        
        # Qwen 在线API (SiliconFlow)
        if self.qwen_api_key:
            self.qwen_client = ChatOpenAI(
                api_key=self.qwen_api_key,
                base_url="https://api.siliconflow.cn/v1",
                model="Qwen/Qwen2.5-14B-Instruct",
                temperature=0.7,
                max_tokens=512
            )
    
    def _get_local_client(self, model: str, temperature: float = 0.7) -> ChatOpenAI:
        """获取本地部署的模型客户端"""
        return ChatOpenAI(
            api_key="not-needed",
            base_url=self.local_base_url,
            model=model,
            temperature=temperature,
            max_tokens=2000,
            timeout=300
        )
    
    def _get_lan_client(self, model: str, temperature: float = 0.7) -> ChatOpenAI:
        """获取局域网部署的模型客户端"""
        return ChatOpenAI(
            api_key="not-needed",
            base_url=self.lan_base_url,
            model=model,
            temperature=temperature,
            max_tokens=2000,
            timeout=300
        )
    
    def _convert_messages(self, messages: List[Dict]) -> List:
        """将消息字典转换为LangChain消息对象"""
        converted = []
        for msg in messages:
            if msg['role'] == 'system':
                converted.append(SystemMessage(content=msg['content']))
            elif msg['role'] == 'user':
                converted.append(HumanMessage(content=msg['content']))
        return converted
    
    async def deepseek_request(self, messages: List[Dict]) -> str:
        """DeepSeek API异步请求"""
        try:
            langchain_messages = self._convert_messages(messages)
            chain = self.deepseek_client | self.output_parser
            response = await chain.ainvoke(langchain_messages)
            return response
        except Exception as e:
            print(f"DeepSeek API请求错误: {e}")
            return "DeepSeek API请求失败"
    
    async def qwen_request(self, messages: List[Dict]) -> str:
        """Qwen API异步请求"""
        try:
            langchain_messages = self._convert_messages(messages)
            chain = self.qwen_client | self.output_parser
            response = await chain.ainvoke(langchain_messages)
            return response
        except Exception as e:
            print(f"Qwen API请求错误: {e}")
            return "Qwen API请求失败"
    
    async def lan_deepseek_request(self, messages: List[Dict]) -> str:
        """局域网Deepseek-R1异步请求"""
        try:
            print("正在向局域网Deepseek-R1模型发送请求...")
            client = self._get_lan_client("deepseek/deepseek-r1-0528-qwen3-8b")
            langchain_messages = self._convert_messages(messages)
            chain = client | self.output_parser
            response = await chain.ainvoke(langchain_messages)
            return response
        except Exception as e:
            print(f"局域网Deepseek-R1请求失败: {e}")
            return "Deepseek-R1离线不可用，请检查局域网LM-studio服务是否正常运行"
    
    async def local_deepseek_request(self, messages: List[Dict]) -> str:
        """本地Deepseek-R1异步请求"""
        try:
            print("正在向本地Deepseek-R1模型发送请求...")
            client = self._get_local_client("deepseek/deepseek-r1-0528-qwen3-8b")
            langchain_messages = self._convert_messages(messages)
            chain = client | self.output_parser
            response = await chain.ainvoke(langchain_messages)
            return response
        except Exception as e:
            print(f"本地Deepseek-R1请求失败: {e}")
            return "Deepseek-R1离线不可用，请检查本地LM-studio服务是否正常运行"
    
    async def lan_qwen3_request(self, messages: List[Dict], think_mode: bool = False) -> str:
        """局域网Qwen3异步请求
        think_mode=False: 使用 qwen/qwen3-4b-2507
        think_mode=True: 使用 qwen/qwen3-4b-thinking-2507
        """
        try:
            # 根据思考模式选择不同的模型
            if think_mode:
                model_name = "qwen/qwen3-4b-thinking-2507"
                print("使用思考模式: qwen3-4b-thinking-2507")
            else:
                model_name = "qwen/qwen3-4b-2507"
                print("使用非思考模式: qwen3-4b-2507")
            
            print(f"正在向局域网{model_name}模型发送请求...")
            client = self._get_lan_client(model_name)
            langchain_messages = self._convert_messages(messages)
            chain = client | self.output_parser
            response = await chain.ainvoke(langchain_messages)
            return response
        except Exception as e:
            print(f"局域网qwen3请求失败: {e}")
            return "qwen3离线不可用，请检查局域网LM-studio服务是否正常运行"
    
    async def local_qwen3_request(self, messages: List[Dict], think_mode: bool = False) -> str:
        """本地Qwen3异步请求
        think_mode=False: 使用 qwen/qwen3-4b-2507
        think_mode=True: 使用 qwen/qwen3-4b-thinking-2507
        """
        try:
            # 根据思考模式选择不同的模型
            if think_mode:
                model_name = "qwen/qwen3-4b-thinking-2507"
                print("使用思考模式: qwen3-4b-thinking-2507")
            else:
                model_name = "qwen/qwen3-4b-2507"
                print("使用非思考模式: qwen3-4b-2507")
            
            print(f"正在向本地{model_name}模型发送请求...")
            client = self._get_local_client(model_name)
            langchain_messages = self._convert_messages(messages)
            chain = client | self.output_parser
            response = await chain.ainvoke(langchain_messages)
            return response
        except Exception as e:
            print(f"本地qwen3请求失败: {e}")
            return "qwen3离线不可用，请检查本地LM-studio服务是否正常运行"
    
    async def lan_qwen3_vl_request(self, messages: List[Dict]) -> str:
        """局域网Qwen3-VL异步请求"""
        try:
            print("正在向局域网qwen3-vl模型发送请求...")
            client = self._get_lan_client("qwen/qwen3-vl-4b")
            langchain_messages = self._convert_messages(messages)
            chain = client | self.output_parser
            response = await chain.ainvoke(langchain_messages)
            return response
        except Exception as e:
            print(f"局域网qwen3-vl请求失败: {e}")
            return "qwen3-vl离线不可用，请检查局域网LM-studio服务是否正常运行"
    
    async def local_qwen3_vl_request(self, messages: List[Dict]) -> str:
        """本地Qwen3-VL异步请求"""
        try:
            print("正在向本地qwen3-vl模型发送请求...")
            client = self._get_local_client("qwen/qwen3-vl-4b")
            langchain_messages = self._convert_messages(messages)
            chain = client | self.output_parser
            response = await chain.ainvoke(langchain_messages)
            return response
        except Exception as e:
            print(f"本地qwen3-vl请求失败: {e}")
            return "qwen3-vl离线不可用，请检查本地LM-studio服务是否正常运行"
    
    async def lan_qwen25_omni_request(self, messages: List[Dict]) -> str:
        """局域网Qwen2.5-Omni异步请求"""
        try:
            print("正在向局域网qwen2.5-omni模型发送请求...")
            client = self._get_lan_client("qwen2.5-omni-3b")
            langchain_messages = self._convert_messages(messages)
            chain = client | self.output_parser
            response = await chain.ainvoke(langchain_messages)
            return response
        except Exception as e:
            print(f"局域网qwen2.5-omni请求失败: {e}")
            return "Qwen2.5-Omni离线不可用，请检查局域网LM-studio服务是否正常运行"
    
    async def local_qwen25_omni_request(self, messages: List[Dict]) -> str:
        """本地Qwen2.5-Omni异步请求"""
        try:
            print("正在向本地qwen2.5-omni模型发送请求...")
            client = self._get_local_client("qwen2.5-omni-3b")
            langchain_messages = self._convert_messages(messages)
            chain = client | self.output_parser
            response = await chain.ainvoke(langchain_messages)
            return response
        except Exception as e:
            print(f"本地qwen2.5-omni请求失败: {e}")
            return "Qwen2.5-Omni离线不可用，请检查本地LM-studio服务是否正常运行"
    
    async def lan_gemma_request(self, messages: List[Dict]) -> str:
        """局域网Gemma3异步请求"""
        try:
            print("正在向局域网Gemma模型发送请求...")
            client = self._get_lan_client("google/gemma-3-4b")
            langchain_messages = self._convert_messages(messages)
            chain = client | self.output_parser
            response = await chain.ainvoke(langchain_messages)
            return response
        except Exception as e:
            print(f"局域网Gemma3请求失败: {e}")
            return "Gemma3离线不可用，请检查局域网LM-studio服务是否正常运行"
    
    async def local_gemma_request(self, messages: List[Dict]) -> str:
        """本地Gemma3异步请求"""
        try:
            print("正在向本地Gemma模型发送请求...")
            client = self._get_local_client("google/gemma-3-4b")
            langchain_messages = self._convert_messages(messages)
            chain = client | self.output_parser
            response = await chain.ainvoke(langchain_messages)
            return response
        except Exception as e:
            print(f"本地Gemma3请求失败: {e}")
            return "Gemma3离线不可用，请检查本地LM-studio服务是否正常运行"


# 测试代码
if __name__ == "__main__":
    async def main():
        chat = LangChainChatAPI()
        messages = [
            {"role": "user", "content": "我用YOLO检测出船舶、港口。请分析这些目标的意义。"}
        ]
        
        print("测试本地Qwen3请求:")
        result = await chat.local_qwen3_request(messages)
        print(result)
    
    asyncio.run(main())

import { io, Socket } from 'socket.io-client';
import { throttle } from '/@/utils/concurrency';

export class SocketService {
  private socket: Socket;
  // 使用 Map 保存事件名称到回调映射（原始回调 -> 包装后的回调）
  private listeners: Map<string, Map<Function, Function>> = new Map();
  // 消息队列，用于离线缓存
  private messageQueue: Array<{ event: string; data: any }> = [];
  // 连接状态
  private isConnected = false;
  // 重连计数器
  private reconnectCount = 0;
  private readonly maxReconnectAttempts = 10;

  constructor() {
    this.socket = io('http://localhost:5000', {
      transports: ['websocket', 'polling'], // 先尝试WebSocket，失败后回退到polling
      reconnection: true,
      reconnectionAttempts: this.maxReconnectAttempts,
      reconnectionDelay: 1000,
      reconnectionDelayMax: 5000,
      timeout: 20000,
      // 高并发优化配置
      forceNew: false,
      multiplex: true,
      autoConnect: true,
    });
    
    this.socket.on('connect', () => {
      console.log('Socket连接成功，ID:', this.socket.id);
      this.isConnected = true;
      this.reconnectCount = 0;
      // 连接成功后发送缓存的消息
      this.flushMessageQueue();
    });
    
    this.socket.on('connect_error', (err) => {
      console.error('Socket连接错误:', err);
      this.isConnected = false;
    });
    
    this.socket.on('disconnect', (reason) => {
      console.log('Socket断开连接，原因:', reason);
      this.isConnected = false;
    });

    this.socket.on('reconnect_attempt', (attemptNumber) => {
      this.reconnectCount = attemptNumber;
      console.log(`Socket重连尝试 ${attemptNumber}/${this.maxReconnectAttempts}`);
    });

    this.socket.on('reconnect', (attemptNumber) => {
      console.log(`Socket重连成功，尝试次数: ${attemptNumber}`);
    });

    this.socket.on('reconnect_failed', () => {
      console.error('Socket重连失败，已达到最大尝试次数');
    });
  }

  // 刷新消息队列
  private flushMessageQueue() {
    while (this.messageQueue.length > 0 && this.isConnected) {
      const msg = this.messageQueue.shift();
      if (msg) {
        this.socket.emit(msg.event, msg.data);
      }
    }
  }

  on(event: string, callback: Function) {
    // 如果该事件尚未有绑定记录，先初始化一个 Map
    if (!this.listeners.has(event)) {
      this.listeners.set(event, new Map());
    }
    const eventListeners = this.listeners.get(event)!;
    // 如果回调已经绑定，则直接返回，不重复绑定
    if (eventListeners.has(callback)) {
      return;
    }
    // 包装回调函数，处理不同数据格式
    const wrappedCallback = (data: any) => {
      console.log(`接收到${event}事件:`, data);
      // 检查数据格式，如果包含data属性则传入data.data，否则直接传入data
      if (data && typeof data === 'object' && 'data' in data) {
        callback(data.data);
      } else {
        callback(data);
      }
    };
    eventListeners.set(callback, wrappedCallback);
    this.socket.on(event, wrappedCallback);
    console.log(`已注册${event}事件监听器`);
  }

  // 提供 off 方法，用于解绑事件监听器
  off(event: string, callback: Function) {
    const eventListeners = this.listeners.get(event);
    if (eventListeners && eventListeners.has(callback)) {
      const wrappedCallback = eventListeners.get(callback)!;
      this.socket.off(event, wrappedCallback);
      eventListeners.delete(callback);
      console.log(`已移除${event}事件监听器`);
    }
  }

  emit(event: string, data: any) {
    console.log(`发送${event}事件:`, data);
    if (this.isConnected) {
      this.socket.emit(event, data);
    } else {
      // 离线时缓存消息
      this.messageQueue.push({ event, data });
      console.log(`Socket未连接，消息已缓存，队列长度: ${this.messageQueue.length}`);
    }
  }

  // 带节流的发送方法，防止高频发送
  emitThrottled = throttle((event: string, data: any) => {
    this.emit(event, data);
  }, 100);

  disconnect() {
    console.log('主动断开Socket连接');
    this.socket.disconnect();
    this.listeners.clear();
    this.messageQueue = [];
    this.isConnected = false;
  }

  // 手动重连
  reconnect() {
    if (!this.isConnected) {
      console.log('手动触发Socket重连');
      this.socket.connect();
    }
  }

  // 获取连接状态
  get connected(): boolean {
    return this.isConnected;
  }

  // 获取消息队列长度
  get queueLength(): number {
    return this.messageQueue.length;
  }
}

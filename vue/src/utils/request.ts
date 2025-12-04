import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios';
import { ElMessage, ElMessageBox } from 'element-plus';
import { Session } from '/@/utils/storage';
import { globalRequestQueue, retryRequest } from '/@/utils/concurrency';
import qs from 'qs';

// 配置新建一个 axios 实例
const service: AxiosInstance = axios.create({
	baseURL: import.meta.env.VITE_API_DOMAIN,
	timeout: 500000,
	headers: { 'Content-Type': 'application/json;charset=UTF-8' },
	// 并发优化配置
	maxContentLength: Infinity,
	maxBodyLength: Infinity,
});

// 添加请求拦截器
service.interceptors.request.use(
	(config: AxiosRequestConfig) => {
		// 在发送请求之前做些什么 token
		if (Session.get('token')) {
			config.headers!['Authorization'] = `${Session.get('token')}`;
		}
		return config;
	},
	(error) => {
		// 对请求错误做些什么
		return Promise.reject(error);
	}
);

// 添加响应拦截器
service.interceptors.response.use(
	(response) => {
		// 对响应数据做点什么
		const res = response.data;
		if (res.code === 401 || res.code === 4001) {
			Session.clear(); // 清除浏览器全部临时缓存
			window.location.href = '/'; // 去登录页
			ElMessageBox.alert('你已被登出，请重新登录', '提示', {})
				.then(() => {})
				.catch(() => {});
		} else {
			return response.data;
		}
	},
	(error) => {
		// 对响应错误做点什么
		if (error.message.indexOf('timeout') != -1) {
			ElMessage.error('网络超时');
		} else if (error.message == 'Network Error') {
			ElMessage.error('网络连接错误');
		} else {
			if (error.response.data) ElMessage.error(error.response.statusText);
			else ElMessage.error('接口路径找不到');
		}
		return Promise.reject(error);
	}
);

/**
 * 带并发控制的请求方法
 * 自动限制并发请求数量
 */
export async function requestWithQueue<T>(config: AxiosRequestConfig): Promise<T> {
	return globalRequestQueue.add(() => service.request<any, T>(config));
}

/**
 * 带重试的请求方法
 * 请求失败时自动重试
 */
export async function requestWithRetry<T>(
	config: AxiosRequestConfig,
	options?: { maxRetries?: number; baseDelay?: number }
): Promise<T> {
	return retryRequest(() => service.request<any, T>(config), options);
}

/**
 * 并发批量请求
 * 同时发送多个请求，等待全部完成
 */
export async function batchRequest<T>(
	configs: AxiosRequestConfig[]
): Promise<PromiseSettledResult<T>[]> {
	const promises = configs.map(config => 
		globalRequestQueue.add(() => service.request<any, T>(config))
	);
	return Promise.allSettled(promises);
}

// 导出 axios 实例
export default service;

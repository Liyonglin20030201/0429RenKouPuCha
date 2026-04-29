# 爬虫中间件
import random
import logging
from scrapy import signals
from scrapy.downloadermiddlewares.retry import RetryMiddleware
from scrapy.utils.response import response_status_message
from twisted.internet.error import TimeoutError, DNSLookupError, ConnectionRefusedError, ConnectionDone, ConnectError, ConnectionLost, TCPTimedOutError

logger = logging.getLogger(__name__)


class RandomUserAgentMiddleware:
    """随机用户代理中间件"""
    
    def __init__(self, user_agents):
        self.user_agents = user_agents
    
    @classmethod
    def from_crawler(cls, crawler):
        user_agents = crawler.settings.get('CUSTOM_SETTINGS', {}).get('USER_AGENT_LIST', [])
        if not user_agents:
            user_agents = [
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            ]
        return cls(user_agents)
    
    def process_request(self, request, spider):
        if self.user_agents:
            user_agent = random.choice(self.user_agents)
            request.headers.setdefault('User-Agent', user_agent)
            logger.debug(f'使用用户代理: {user_agent}')


class ProxyMiddleware:
    """代理中间件"""
    
    def __init__(self, proxy_list=None):
        self.proxy_list = proxy_list or []
        self.proxy_enabled = bool(self.proxy_list)
    
    @classmethod
    def from_crawler(cls, crawler):
        proxy_list = crawler.settings.get('PROXY_LIST', [])
        return cls(proxy_list)
    
    def process_request(self, request, spider):
        if self.proxy_enabled and 'proxy' not in request.meta:
            proxy = random.choice(self.proxy_list)
            request.meta['proxy'] = proxy
            logger.debug(f'使用代理: {proxy}')


class RetryMiddleware(RetryMiddleware):
    """自定义重试中间件"""
    
    EXCEPTIONS_TO_RETRY = (
        TimeoutError,
        DNSLookupError,
        ConnectionRefusedError,
        ConnectionDone,
        ConnectError,
        ConnectionLost,
        TCPTimedOutError,
    )
    
    def process_response(self, request, response, spider):
        if request.meta.get('dont_retry', False):
            return response
        
        if response.status in self.retry_http_codes:
            reason = response_status_message(response.status)
            return self._retry(request, reason, spider) or response
        
        return response
    
    def process_exception(self, request, exception, spider):
        if isinstance(exception, self.EXCEPTIONS_TO_RETRY) \
                and not request.meta.get('dont_retry', False):
            return self._retry(request, exception, spider)
    
    def _retry(self, request, reason, spider):
        retries = request.meta.get('retry_times', 0) + 1
        max_retry_times = spider.settings.getint('CUSTOM_SETTINGS', {}).get('MAX_RETRY_TIMES', 5)
        
        if retries <= max_retry_times:
            logger.debug(
                f"重试 {request.url} (第{retries}次), 原因: {reason}"
            )
            new_request = request.copy()
            new_request.meta['retry_times'] = retries
            new_request.dont_filter = True
            return new_request
        else:
            logger.error(
                f"放弃重试 {request.url}, 已达到最大重试次数 {max_retry_times}, 原因: {reason}"
            )
            return None


class PopulationSpiderMiddleware:
    """人口普查爬虫中间件"""
    
    @classmethod
    def from_crawler(cls, crawler):
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        crawler.signals.connect(s.spider_closed, signal=signals.spider_closed)
        return s
    
    def process_spider_input(self, response, spider):
        """处理爬虫输入"""
        return None
    
    def process_spider_output(self, response, result, spider):
        """处理爬虫输出"""
        for i in result:
            yield i
    
    def process_spider_exception(self, response, exception, spider):
        """处理爬虫异常"""
        logger.error(f"爬虫异常: {exception}, URL: {response.url}")
        return None
    
    def process_start_requests(self, start_requests, spider):
        """处理起始请求"""
        for r in start_requests:
            yield r
    
    def spider_opened(self, spider):
        """爬虫启动时"""
        logger.info(f"爬虫启动: {spider.name}")
    
    def spider_closed(self, spider):
        """爬虫关闭时"""
        logger.info(f"爬虫关闭: {spider.name}")

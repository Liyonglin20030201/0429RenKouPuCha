# Scrapy项目配置
import os
import sys

# 项目路径设置
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BOT_NAME = 'population_census'

SPIDER_MODULES = ['spiders.spiders']
NEWSPIDER_MODULE = 'spiders.spiders'

# 爬虫配置
ROBOTSTXT_OBEY = True

# 并发配置
CONCURRENT_REQUESTS = 4
CONCURRENT_REQUESTS_PER_DOMAIN = 2
CONCURRENT_REQUESTS_PER_IP = 2

# 延迟配置
DOWNLOAD_DELAY = 2
RANDOMIZE_DOWNLOAD_DELAY = True

# 重试配置
RETRY_ENABLED = True
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# 超时配置
DOWNLOAD_TIMEOUT = 30

# 日志配置
LOG_LEVEL = 'INFO'
LOG_FILE = 'logs/scrapy.log'
LOG_STDOUT = True

# 用户代理
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

# 默认请求头
DEFAULT_REQUEST_HEADERS = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    'Accept-Encoding': 'gzip, deflate',
    'Connection': 'keep-alive',
}

# 中间件配置
DOWNLOADER_MIDDLEWARES = {
    'spiders.middlewares.RandomUserAgentMiddleware': 400,
    'spiders.middlewares.ProxyMiddleware': 410,
    'spiders.middlewares.RetryMiddleware': 420,
}

# Spider中间件
SPIDER_MIDDLEWARES = {
    'spiders.middlewares.PopulationSpiderMiddleware': 543,
}

# 管道配置
ITEM_PIPELINES = {
    'spiders.pipelines.DataCleaningPipeline': 300,
    'spiders.pipelines.DatabasePipeline': 400,
    'spiders.pipelines.JsonExportPipeline': 500,
}

# 启用Cookies
COOKIES_ENABLED = True
COOKIES_DEBUG = False

# 自动节流
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 5
AUTOTHROTTLE_MAX_DELAY = 60
AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0

# 启用Telnet控制台
TELNETCONSOLE_ENABLED = False

# 扩展配置
EXTENSIONS = {
    'spiders.extensions.StatsCollector': 500,
}

# 自定义设置
CUSTOM_SETTINGS = {
    'MAX_RETRY_TIMES': 5,
    'USER_AGENT_LIST': [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
    ]
}

# 爬虫特定配置
STATS_GOV_BASE_URL = 'http://www.stats.gov.cn'
LOCAL_GOV_BASE_URL = 'http://www.example-gov.cn'

# 数据输出路径
DATA_OUTPUT_PATH = 'data/raw/'

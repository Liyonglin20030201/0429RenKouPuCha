# 人口普查数据可视化分析系统 - 配置文件
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    """系统基础配置类"""
    
    # 项目基础路径
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    
    # 数据存储路径
    DATA_DIR = os.path.join(BASE_DIR, 'data')
    RAW_DATA_DIR = os.path.join(DATA_DIR, 'raw')
    CLEANED_DATA_DIR = os.path.join(DATA_DIR, 'cleaned')
    EXPORT_DIR = os.path.join(DATA_DIR, 'exports')
    
    # 日志配置
    LOG_LEVEL = 'INFO'
    LOG_FILE = os.path.join(BASE_DIR, 'logs', 'app.log')
    
    # 爬虫配置
    class SpiderConfig:
        """爬虫模块配置"""
        
        # 请求延迟（秒）
        DOWNLOAD_DELAY = 2
        
        # 随机用户代理
        RANDOM_UA_ENABLED = True
        
        # 重试次数
        RETRY_TIMES = 3
        
        # 并发请求数
        CONCURRENT_REQUESTS = 4
        
        # 超时时间（秒）
        DOWNLOAD_TIMEOUT = 30
        
        # 目标网站列表
        TARGET_WEBSITES = {
            'stats_gov': 'http://www.stats.gov.cn',  # 国家统计局
            'local_gov': 'http://www.example-gov.cn'  # 地方政府示例
        }
        
        # 支持的地区列表（示例）
        SUPPORTED_REGIONS = [
            '北京市', '天津市', '河北省', '山西省', '内蒙古自治区',
            '辽宁省', '吉林省', '黑龙江省', '上海市', '江苏省',
            '浙江省', '安徽省', '福建省', '江西省', '山东省',
            '河南省', '湖北省', '湖南省', '广东省', '广西壮族自治区',
            '海南省', '重庆市', '四川省', '贵州省', '云南省',
            '西藏自治区', '陕西省', '甘肃省', '青海省', '宁夏回族自治区',
            '新疆维吾尔自治区'
        ]
        
        # 支持的年份范围
        YEAR_RANGE = (2000, 2023)
        
        # 需要采集的指标字段
        REQUIRED_FIELDS = [
            'region', 'year', 'population_total', 
            'household_registration_pop', 'permanent_resident_pop',
            'age_0_14', 'age_15_64', 'age_65_plus',
            'male_population', 'female_population',
            'urban_population', 'rural_population'
        ]
    
    # 数据库配置
    class DatabaseConfig:
        """MySQL数据库配置"""
        
        # 连接参数（从环境变量读取）
        HOST = os.getenv('DB_HOST', 'localhost')
        PORT = int(os.getenv('DB_PORT', 3306))
        USER = os.getenv('DB_USER', 'root')
        PASSWORD = os.getenv('DB_PASSWORD', '')
        DATABASE = os.getenv('DB_NAME', 'population_census')
        
        # 连接池配置
        POOL_SIZE = 10
        MAX_OVERFLOW = 20
        POOL_TIMEOUT = 30
        POOL_RECYCLE = 3600
        
        # 字符集
        CHARSET = 'utf8mb4'
        
        # SQLAlchemy连接URL
        @classmethod
        def get_connection_url(cls):
            return f"mysql+pymysql://{cls.USER}:{cls.PASSWORD}@{cls.HOST}:{cls.PORT}/{cls.DATABASE}?charset={cls.CHARSET}"
    
    # 可视化配置
    class VisualizationConfig:
        """可视化模块配置"""
        
        # 图表默认样式
        DEFAULT_STYLE = 'seaborn-v0_8'
        
        # 中文支持字体（Windows系统）
        CHINESE_FONT = 'SimHei'
        
        # 图表输出格式
        OUTPUT_FORMATS = ['png', 'jpg', 'svg', 'pdf']
        
        # 图表尺寸
        FIGURE_SIZE = (12, 8)
        DPI = 100
        
        # 颜色方案
        COLOR_PALETTES = {
            'population': ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd'],
            'age_structure': ['#98df8a', '#ff9896', '#c5b0d5', '#c49c94'],
            'gender': ['#1f77b4', '#ff7f0e'],
            'regional': ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b']
        }
    
    # Flask Web配置
    class FlaskConfig:
        """Flask应用配置"""
        
        # 基础配置
        SECRET_KEY = os.getenv('FLASK_SECRET_KEY', 'population_census_secret_key_2024')
        DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
        
        # 服务器配置
        HOST = os.getenv('FLASK_HOST', '0.0.0.0')
        PORT = int(os.getenv('FLASK_PORT', 5000))
        
        # 静态文件和模板路径
        STATIC_FOLDER = 'static'
        TEMPLATE_FOLDER = 'templates'
        
        # CORS配置
        CORS_ORIGINS = '*'
        
        # 上传配置
        MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    
    # 定时任务配置
    class SchedulerConfig:
        """定时任务配置"""
        
        # 数据更新时间（每天凌晨2点）
        UPDATE_TIME = {'hour': 2, 'minute': 0, 'second': 0}
        
        # 备份频率（每周日）
        BACKUP_SCHEDULE = {'day_of_week': 6, 'hour': 3, 'minute': 0}
        
        # 数据保留天数
        DATA_RETENTION_DAYS = 365
        
        # 启用定时任务
        ENABLED = os.getenv('SCHEDULER_ENABLED', 'False').lower() == 'true'

# 创建必要的目录结构
def create_directories():
    """创建项目所需的目录"""
    directories = [
        Config.DATA_DIR,
        Config.RAW_DATA_DIR,
        Config.CLEANED_DATA_DIR,
        Config.EXPORT_DIR,
        os.path.dirname(Config.LOG_FILE),
        os.path.join(Config.BASE_DIR, 'spiders'),
        os.path.join(Config.BASE_DIR, 'data_processing'),
        os.path.join(Config.BASE_DIR, 'visualization'),
        os.path.join(Config.BASE_DIR, 'web'),
        os.path.join(Config.BASE_DIR, 'static', 'css'),
        os.path.join(Config.BASE_DIR, 'static', 'js'),
        os.path.join(Config.BASE_DIR, 'static', 'images'),
        os.path.join(Config.BASE_DIR, 'templates'),
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)

# 初始化配置
if __name__ == '__main__':
    create_directories()
    print("项目目录结构创建完成！")
    print(f"数据库连接URL: {Config.DatabaseConfig.get_connection_url()}")
    print(f"Flask服务地址: http://{Config.FlaskConfig.HOST}:{Config.FlaskConfig.PORT}")

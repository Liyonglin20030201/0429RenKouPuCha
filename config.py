# 人口普查数据可视化分析系统 - 配置文件
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """系统基础配置类"""
    
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    
    DATA_DIR = os.path.join(BASE_DIR, 'data')
    RAW_DATA_DIR = os.path.join(DATA_DIR, 'raw')
    CLEANED_DATA_DIR = os.path.join(DATA_DIR, 'cleaned')
    EXPORT_DIR = os.path.join(DATA_DIR, 'exports')
    
    LOG_LEVEL = 'INFO'
    LOG_FILE = os.path.join(BASE_DIR, 'logs', 'app.log')
    
    class SpiderConfig:
        """爬虫模块配置"""
        
        DOWNLOAD_DELAY = 2
        
        RANDOM_UA_ENABLED = True
        
        RETRY_TIMES = 3
        
        CONCURRENT_REQUESTS = 4
        
        DOWNLOAD_TIMEOUT = 30
        
        TARGET_WEBSITES = {
            'stats_gov': 'http://www.stats.gov.cn',
            'local_gov': 'http://www.example-gov.cn'
        }
        
        SUPPORTED_REGIONS = [
            '北京市', '天津市', '河北省', '山西省', '内蒙古自治区',
            '辽宁省', '吉林省', '黑龙江省', '上海市', '江苏省',
            '浙江省', '安徽省', '福建省', '江西省', '山东省',
            '河南省', '湖北省', '湖南省', '广东省', '广西壮族自治区',
            '海南省', '重庆市', '四川省', '贵州省', '云南省',
            '西藏自治区', '陕西省', '甘肃省', '青海省', '宁夏回族自治区',
            '新疆维吾尔自治区'
        ]
        
        YEAR_RANGE = (2000, 2023)
        
        REQUIRED_FIELDS = [
            'region', 'year', 'population_total', 
            'household_registration_pop', 'permanent_resident_pop',
            'age_0_14', 'age_15_64', 'age_65_plus',
            'male_population', 'female_population',
            'urban_population', 'rural_population'
        ]
    
    class DatabaseConfig:
        """数据库配置 - 支持 SQLite 和 MySQL 双模式"""
        
        DB_TYPE = os.getenv('DB_TYPE', 'sqlite').lower()
        
        SQLite_DB_PATH = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            'data',
            'population_census.db'
        )
        
        HOST = os.getenv('DB_HOST', 'localhost')
        PORT = int(os.getenv('DB_PORT', 3306))
        USER = os.getenv('DB_USER', 'root')
        PASSWORD = os.getenv('DB_PASSWORD', '')
        DATABASE = os.getenv('DB_NAME', 'population_census')
        
        POOL_SIZE = 10
        MAX_OVERFLOW = 20
        POOL_TIMEOUT = 30
        POOL_RECYCLE = 3600
        
        CHARSET = 'utf8mb4'
        
        @classmethod
        def get_connection_url(cls):
            """获取数据库连接URL"""
            if cls.DB_TYPE == 'sqlite':
                db_path = cls.SQLite_DB_PATH
                os.makedirs(os.path.dirname(db_path), exist_ok=True)
                return f"sqlite:///{db_path}"
            else:
                return (
                    f"mysql+pymysql://{cls.USER}:{cls.PASSWORD}"
                    f"@{cls.HOST}:{cls.PORT}/{cls.DATABASE}"
                    f"?charset={cls.CHARSET}"
                )
        
        @classmethod
        def is_sqlite(cls):
            return cls.DB_TYPE == 'sqlite'
        
        @classmethod
        def is_mysql(cls):
            return cls.DB_TYPE == 'mysql'
    
    class VisualizationConfig:
        """可视化模块配置"""
        
        DEFAULT_STYLE = 'seaborn-v0_8'
        
        CHINESE_FONT = 'SimHei'
        
        OUTPUT_FORMATS = ['png', 'jpg', 'svg', 'pdf']
        
        FIGURE_SIZE = (12, 8)
        DPI = 100
        
        COLOR_PALETTES = {
            'population': ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd'],
            'age_structure': ['#98df8a', '#ff9896', '#c5b0d5', '#c49c94'],
            'gender': ['#1f77b4', '#ff7f0e'],
            'regional': ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b']
        }
    
    class FlaskConfig:
        """Flask应用配置"""
        
        SECRET_KEY = os.getenv('FLASK_SECRET_KEY', 'population_census_secret_key_2024')
        DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
        
        HOST = os.getenv('FLASK_HOST', '0.0.0.0')
        PORT = int(os.getenv('FLASK_PORT', 5000))
        
        STATIC_FOLDER = 'static'
        TEMPLATE_FOLDER = 'templates'
        
        CORS_ORIGINS = '*'
        
        MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    
    class SchedulerConfig:
        """定时任务配置"""
        
        UPDATE_TIME = {'hour': 2, 'minute': 0, 'second': 0}
        
        BACKUP_SCHEDULE = {'day_of_week': 6, 'hour': 3, 'minute': 0}
        
        DATA_RETENTION_DAYS = 365
        
        ENABLED = os.getenv('SCHEDULER_ENABLED', 'False').lower() == 'true'


SQLITE_INIT_SQL = """
-- SQLite 数据库初始化脚本

-- 地区信息表
CREATE TABLE IF NOT EXISTS regions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    region_code VARCHAR(20) UNIQUE NOT NULL,
    region_name VARCHAR(100) NOT NULL,
    parent_code VARCHAR(20),
    region_level VARCHAR(20) DEFAULT 'province',
    longitude REAL,
    latitude REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_regions_code ON regions(region_code);
CREATE INDEX IF NOT EXISTS idx_regions_name ON regions(region_name);

-- 人口普查数据表
CREATE TABLE IF NOT EXISTS population_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    region_id INTEGER NOT NULL,
    year INTEGER NOT NULL,
    population_total INTEGER,
    household_registration_pop INTEGER,
    permanent_resident_pop INTEGER,
    age_0_14 INTEGER,
    age_15_64 INTEGER,
    age_65_plus INTEGER,
    male_population INTEGER,
    female_population INTEGER,
    urban_population INTEGER,
    rural_population INTEGER,
    dependency_ratio REAL,
    aging_index REAL,
    sex_ratio REAL,
    urbanization_rate REAL,
    data_source VARCHAR(100) DEFAULT 'import',
    data_quality VARCHAR(20) DEFAULT 'medium',
    is_estimated INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(region_id, year),
    FOREIGN KEY (region_id) REFERENCES regions(id)
);

CREATE INDEX IF NOT EXISTS idx_population_region ON population_data(region_id);
CREATE INDEX IF NOT EXISTS idx_population_year ON population_data(year);
CREATE INDEX IF NOT EXISTS idx_population_region_year ON population_data(region_id, year);

-- 爬取日志表
CREATE TABLE IF NOT EXISTS crawl_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    spider_name VARCHAR(100) NOT NULL,
    region_code VARCHAR(20),
    year INTEGER,
    status VARCHAR(20) DEFAULT 'success',
    records_processed INTEGER DEFAULT 0,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_crawl_spider ON crawl_logs(spider_name);
CREATE INDEX IF NOT EXISTS idx_crawl_status ON crawl_logs(status);

-- 清洗规则表
CREATE TABLE IF NOT EXISTS cleaning_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_name VARCHAR(100) NOT NULL,
    target_table VARCHAR(100),
    target_column VARCHAR(100),
    rule_type VARCHAR(50),
    rule_config TEXT,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 导出任务表
CREATE TABLE IF NOT EXISTS export_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_name VARCHAR(200),
    export_type VARCHAR(50) DEFAULT 'excel',
    filter_conditions TEXT,
    output_path TEXT,
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_export_status ON export_tasks(status);
"""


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


if __name__ == '__main__':
    create_directories()
    print("项目目录结构创建完成！")
    print(f"数据库类型: {Config.DatabaseConfig.DB_TYPE}")
    print(f"数据库连接URL: {Config.DatabaseConfig.get_connection_url()}")
    print(f"Flask服务地址: http://{Config.FlaskConfig.HOST}:{Config.FlaskConfig.PORT}")

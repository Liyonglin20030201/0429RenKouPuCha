# 数据存储模块 - 支持 SQLite 和 MySQL 双模式
import os
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from contextlib import contextmanager

import pandas as pd
import numpy as np

from sqlalchemy import create_engine, text, MetaData, Table, select, and_, or_
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)


class DataStorage:
    """人口普查数据存储管理器 - 支持 SQLite 和 MySQL 双模式"""
    
    def __init__(self, db_config: Optional[Dict[str, Any]] = None):
        """
        初始化数据存储管理器
        
        Args:
            db_config: 数据库配置字典，包含 db_type 等
        """
        self.db_config = db_config or self._get_default_config()
        self.db_type = self.db_config.get('db_type', 'sqlite').lower()
        self.engine = None
        self.Session = None
        self.metadata = None
        
        self._connect()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认数据库配置"""
        try:
            from config import Config
            return {
                'db_type': Config.DatabaseConfig.DB_TYPE,
                'sqlite_path': Config.DatabaseConfig.SQLite_DB_PATH,
                'host': Config.DatabaseConfig.HOST,
                'port': Config.DatabaseConfig.PORT,
                'user': Config.DatabaseConfig.USER,
                'password': Config.DatabaseConfig.PASSWORD,
                'database': Config.DatabaseConfig.DATABASE,
                'charset': Config.DatabaseConfig.CHARSET
            }
        except ImportError:
            return {
                'db_type': 'sqlite',
                'sqlite_path': os.path.join(os.path.dirname(__file__), '..', 'data', 'population_census.db'),
                'host': 'localhost',
                'port': 3306,
                'user': 'root',
                'password': '',
                'database': 'population_census',
                'charset': 'utf8mb4'
            }
    
    def _get_connection_url(self) -> str:
        """获取数据库连接URL"""
        if self.db_type == 'sqlite':
            sqlite_path = self.db_config.get('sqlite_path')
            if not sqlite_path:
                sqlite_path = os.path.join(
                    os.path.dirname(os.path.abspath(__file__)), 
                    '..', 'data', 'population_census.db'
                )
            os.makedirs(os.path.dirname(sqlite_path), exist_ok=True)
            return f"sqlite:///{sqlite_path}"
        else:
            return (
                f"mysql+pymysql://{self.db_config['user']}:{self.db_config['password']}"
                f"@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
                f"?charset={self.db_config.get('charset', 'utf8mb4')}"
            )
    
    def _connect(self) -> None:
        """建立数据库连接"""
        try:
            connection_url = self._get_connection_url()
            logger.info(f"连接数据库类型: {self.db_type}")
            logger.info(f"连接URL: {connection_url.replace(self.db_config.get('password', ''), '***') if self.db_config.get('password') else connection_url}")
            
            if self.db_type == 'sqlite':
                self.engine = create_engine(
                    connection_url,
                    echo=False,
                    connect_args={'check_same_thread': False}
                )
                self._init_sqlite_database()
            else:
                self.engine = create_engine(
                    connection_url,
                    pool_size=10,
                    max_overflow=20,
                    pool_timeout=30,
                    pool_recycle=3600,
                    echo=False
                )
            
            self.Session = sessionmaker(bind=self.engine)
            self.metadata = MetaData()
            self.metadata.reflect(bind=self.engine)
            
            logger.info("数据库连接成功")
            
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            raise
    
    def _init_sqlite_database(self) -> None:
        """初始化 SQLite 数据库表结构"""
        try:
            from config import SQLITE_INIT_SQL
            init_sql = SQLITE_INIT_SQL
        except ImportError:
            init_sql = """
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
            """
        
        with self.engine.connect() as conn:
            for statement in init_sql.split(';'):
                statement = statement.strip()
                if statement:
                    try:
                        conn.execute(text(statement))
                    except Exception as e:
                        logger.warning(f"执行SQL语句时出错（可能已存在）: {e}")
            conn.commit()
        
        logger.info("SQLite 数据库表初始化完成")
    
    def _get_now_function(self) -> str:
        """获取当前时间函数名"""
        if self.db_type == 'sqlite':
            return "datetime('now')"
        else:
            return "NOW()"
    
    @contextmanager
    def get_session(self):
        """获取数据库会话的上下文管理器"""
        session = self.Session()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"数据库操作失败: {e}")
            raise
        finally:
            session.close()
    
    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            with self.engine.connect() as conn:
                if self.db_type == 'sqlite':
                    result = conn.execute(text("SELECT 1"))
                else:
                    result = conn.execute(text("SELECT 1"))
                return result.scalar() == 1
        except Exception as e:
            logger.error(f"连接测试失败: {e}")
            return False
    
    def get_all_regions(self) -> pd.DataFrame:
        """获取所有地区信息"""
        query = """
            SELECT * FROM regions
            ORDER BY region_code
        """
        return pd.read_sql(query, self.engine)
    
    def get_region_by_code(self, region_code: str) -> Optional[Dict[str, Any]]:
        """根据地区编码获取地区信息"""
        query = text("SELECT * FROM regions WHERE region_code = :code")
        with self.engine.connect() as conn:
            result = conn.execute(query, {'code': region_code}).mappings().fetchone()
            return dict(result) if result else None
    
    def get_region_by_name(self, region_name: str) -> Optional[Dict[str, Any]]:
        """根据地区名称获取地区信息"""
        query = text("SELECT * FROM regions WHERE region_name = :name")
        with self.engine.connect() as conn:
            result = conn.execute(query, {'name': region_name}).mappings().fetchone()
            return dict(result) if result else None
    
    def insert_region(self, region_data: Dict[str, Any]) -> int:
        """
        插入或更新地区数据
        
        Args:
            region_data: 地区数据字典
            
        Returns:
            地区ID
        """
        if self.db_type == 'sqlite':
            query = text("""
                INSERT OR REPLACE INTO regions (region_code, region_name, parent_code, region_level, longitude, latitude, updated_at)
                VALUES (:code, :name, :parent_code, :level, :lon, :lat, datetime('now'))
            """)
        else:
            query = text("""
                INSERT INTO regions (region_code, region_name, parent_code, region_level, longitude, latitude)
                VALUES (:code, :name, :parent_code, :level, :lon, :lat)
                ON DUPLICATE KEY UPDATE
                    region_name = VALUES(region_name),
                    parent_code = VALUES(parent_code),
                    region_level = VALUES(region_level),
                    longitude = VALUES(longitude),
                    latitude = VALUES(latitude),
                    updated_at = NOW()
            """)
        
        with self.engine.begin() as conn:
            result = conn.execute(query, {
                'code': region_data.get('region_code'),
                'name': region_data.get('region_name'),
                'parent_code': region_data.get('parent_code'),
                'level': region_data.get('region_level', 'province'),
                'lon': region_data.get('longitude'),
                'lat': region_data.get('latitude')
            })
            
            if self.db_type == 'sqlite' and result.lastrowid:
                return result.lastrowid
            else:
                region = self.get_region_by_code(region_data.get('region_code'))
                return region['id'] if region else 0
    
    def insert_population_data(
        self,
        data: pd.DataFrame,
        batch_size: int = 1000
    ) -> Dict[str, int]:
        """
        批量插入人口数据
        
        Args:
            data: 包含人口数据的DataFrame
            batch_size: 批量大小
            
        Returns:
            统计信息 {'inserted': 插入数, 'updated': 更新数, 'skipped': 跳过数}
        """
        stats = {'inserted': 0, 'updated': 0, 'skipped': 0}
        
        required_cols = ['region_name', 'year']
        for col in required_cols:
            if col not in data.columns:
                raise ValueError(f"DataFrame缺少必要列: {col}")
        
        total_records = len(data)
        logger.info(f"准备插入 {total_records} 条人口数据")
        
        for i in range(0, total_records, batch_size):
            batch = data.iloc[i:i + batch_size].copy()
            
            for idx, row in batch.iterrows():
                region_name = row.get('region_name')
                region_code = row.get('region_code')
                
                if not region_name:
                    stats['skipped'] += 1
                    continue
                
                region_id = self._get_or_create_region_id(region_name, region_code)
                if not region_id:
                    stats['skipped'] += 1
                    continue
                
                batch.at[idx, '_region_id'] = region_id
            
            batch = batch[batch['_region_id'].notna()].copy()
            
            if len(batch) == 0:
                continue
            
            insert_data = []
            for _, row in batch.iterrows():
                insert_data.append({
                    'region_id': int(row['_region_id']),
                    'year': int(row['year']) if pd.notna(row.get('year')) else None,
                    'population_total': int(row['population_total']) if pd.notna(row.get('population_total')) else None,
                    'household_registration_pop': int(row['household_registration_pop']) if pd.notna(row.get('household_registration_pop')) else None,
                    'permanent_resident_pop': int(row['permanent_resident_pop']) if pd.notna(row.get('permanent_resident_pop')) else None,
                    'age_0_14': int(row['age_0_14']) if pd.notna(row.get('age_0_14')) else None,
                    'age_15_64': int(row['age_15_64']) if pd.notna(row.get('age_15_64')) else None,
                    'age_65_plus': int(row['age_65_plus']) if pd.notna(row.get('age_65_plus')) else None,
                    'male_population': int(row['male_population']) if pd.notna(row.get('male_population')) else None,
                    'female_population': int(row['female_population']) if pd.notna(row.get('female_population')) else None,
                    'urban_population': int(row['urban_population']) if pd.notna(row.get('urban_population')) else None,
                    'rural_population': int(row['rural_population']) if pd.notna(row.get('rural_population')) else None,
                    'dependency_ratio': float(row['dependency_ratio']) if pd.notna(row.get('dependency_ratio')) else None,
                    'aging_index': float(row['aging_index']) if pd.notna(row.get('aging_index')) else None,
                    'sex_ratio': float(row['sex_ratio']) if pd.notna(row.get('sex_ratio')) else None,
                    'urbanization_rate': float(row['urbanization_rate']) if pd.notna(row.get('urbanization_rate')) else None,
                    'data_source': row.get('data_source', 'import'),
                    'data_quality': row.get('data_quality', 'medium'),
                    'is_estimated': int(row.get('is_estimated', 0))
                })
            
            with self.engine.begin() as conn:
                for record in insert_data:
                    check_query = text("""
                        SELECT id FROM population_data 
                        WHERE region_id = :region_id AND year = :year
                    """)
                    existing = conn.execute(check_query, {
                        'region_id': record['region_id'],
                        'year': record['year']
                    }).fetchone()
                    
                    if existing:
                        if self.db_type == 'sqlite':
                            update_query = text("""
                                UPDATE population_data SET
                                    population_total = :population_total,
                                    household_registration_pop = :household_registration_pop,
                                    permanent_resident_pop = :permanent_resident_pop,
                                    age_0_14 = :age_0_14,
                                    age_15_64 = :age_15_64,
                                    age_65_plus = :age_65_plus,
                                    male_population = :male_population,
                                    female_population = :female_population,
                                    urban_population = :urban_population,
                                    rural_population = :rural_population,
                                    dependency_ratio = :dependency_ratio,
                                    aging_index = :aging_index,
                                    sex_ratio = :sex_ratio,
                                    urbanization_rate = :urbanization_rate,
                                    data_source = :data_source,
                                    data_quality = :data_quality,
                                    is_estimated = :is_estimated,
                                    updated_at = datetime('now')
                                WHERE region_id = :region_id AND year = :year
                            """)
                        else:
                            update_query = text("""
                                UPDATE population_data SET
                                    population_total = :population_total,
                                    household_registration_pop = :household_registration_pop,
                                    permanent_resident_pop = :permanent_resident_pop,
                                    age_0_14 = :age_0_14,
                                    age_15_64 = :age_15_64,
                                    age_65_plus = :age_65_plus,
                                    male_population = :male_population,
                                    female_population = :female_population,
                                    urban_population = :urban_population,
                                    rural_population = :rural_population,
                                    dependency_ratio = :dependency_ratio,
                                    aging_index = :aging_index,
                                    sex_ratio = :sex_ratio,
                                    urbanization_rate = :urbanization_rate,
                                    data_source = :data_source,
                                    data_quality = :data_quality,
                                    is_estimated = :is_estimated,
                                    updated_at = NOW()
                                WHERE region_id = :region_id AND year = :year
                            """)
                        conn.execute(update_query, record)
                        stats['updated'] += 1
                    else:
                        if self.db_type == 'sqlite':
                            insert_query = text("""
                                INSERT INTO population_data (
                                    region_id, year, population_total,
                                    household_registration_pop, permanent_resident_pop,
                                    age_0_14, age_15_64, age_65_plus,
                                    male_population, female_population,
                                    urban_population, rural_population,
                                    dependency_ratio, aging_index, sex_ratio, urbanization_rate,
                                    data_source, data_quality, is_estimated
                                ) VALUES (
                                    :region_id, :year, :population_total,
                                    :household_registration_pop, :permanent_resident_pop,
                                    :age_0_14, :age_15_64, :age_65_plus,
                                    :male_population, :female_population,
                                    :urban_population, :rural_population,
                                    :dependency_ratio, :aging_index, :sex_ratio, :urbanization_rate,
                                    :data_source, :data_quality, :is_estimated
                                )
                            """)
                        else:
                            insert_query = text("""
                                INSERT INTO population_data (
                                    region_id, year, population_total,
                                    household_registration_pop, permanent_resident_pop,
                                    age_0_14, age_15_64, age_65_plus,
                                    male_population, female_population,
                                    urban_population, rural_population,
                                    dependency_ratio, aging_index, sex_ratio, urbanization_rate,
                                    data_source, data_quality, is_estimated
                                ) VALUES (
                                    :region_id, :year, :population_total,
                                    :household_registration_pop, :permanent_resident_pop,
                                    :age_0_14, :age_15_64, :age_65_plus,
                                    :male_population, :female_population,
                                    :urban_population, :rural_population,
                                    :dependency_ratio, :aging_index, :sex_ratio, :urbanization_rate,
                                    :data_source, :data_quality, :is_estimated
                                )
                            """)
                        conn.execute(insert_query, record)
                        stats['inserted'] += 1
            
            logger.info(f"已处理 {i + len(batch)}/{total_records} 条记录")
        
        logger.info(f"数据导入完成: 插入 {stats['inserted']}, 更新 {stats['updated']}, 跳过 {stats['skipped']}")
        return stats
    
    def _get_or_create_region_id(self, region_name: str, region_code: str = None) -> Optional[int]:
        """获取或创建地区ID"""
        if region_code:
            region = self.get_region_by_code(region_code)
            if region:
                return region['id']
        
        region = self.get_region_by_name(region_name)
        if region:
            return region['id']
        
        return self.insert_region({
            'region_code': region_code,
            'region_name': region_name,
            'region_level': 'province'
        })
    
    def get_population_data(
        self,
        regions: Optional[List[str]] = None,
        start_year: Optional[int] = None,
        end_year: Optional[int] = None,
        columns: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        查询人口数据
        
        Args:
            regions: 地区名称列表
            start_year: 起始年份
            end_year: 结束年份
            columns: 需要的列名列表
            
        Returns:
            包含结果的DataFrame
        """
        conditions = []
        params = {}
        
        if regions:
            placeholders = ', '.join([f':region_{i}' for i in range(len(regions))])
            conditions.append(f"r.region_name IN ({placeholders})")
            for i, region in enumerate(regions):
                params[f'region_{i}'] = region
        
        if start_year:
            conditions.append("p.year >= :start_year")
            params['start_year'] = start_year
        
        if end_year:
            conditions.append("p.year <= :end_year")
            params['end_year'] = end_year
        
        if columns:
            col_mapping = {
                'region_name': 'r.region_name',
                'region_code': 'r.region_code',
                'year': 'p.year'
            }
            select_cols = []
            for col in columns:
                if col in col_mapping:
                    select_cols.append(col_mapping[col])
                elif col in ['population_total', 'household_registration_pop', 'permanent_resident_pop',
                            'age_0_14', 'age_15_64', 'age_65_plus',
                            'male_population', 'female_population',
                            'urban_population', 'rural_population',
                            'dependency_ratio', 'aging_index', 'sex_ratio', 'urbanization_rate']:
                    select_cols.append(f'p.{col}')
                else:
                    select_cols.append(col)
            
            select_str = ', '.join(select_cols)
        else:
            select_str = """
                r.region_name, r.region_code, p.year,
                p.population_total, p.household_registration_pop, p.permanent_resident_pop,
                p.age_0_14, p.age_15_64, p.age_65_plus,
                p.male_population, p.female_population,
                p.urban_population, p.rural_population,
                p.dependency_ratio, p.aging_index, p.sex_ratio, p.urbanization_rate
            """
        
        query = f"""
            SELECT {select_str}
            FROM population_data p
            JOIN regions r ON p.region_id = r.id
            {'WHERE ' + ' AND '.join(conditions) if conditions else ''}
            ORDER BY r.region_code, p.year
        """
        
        logger.info(f"执行查询: {query[:200]}...")
        
        return pd.read_sql(text(query), self.engine, params=params)
    
    def get_available_years(self) -> List[int]:
        """获取所有可用的年份"""
        query = "SELECT DISTINCT year FROM population_data ORDER BY year"
        df = pd.read_sql(query, self.engine)
        return df['year'].tolist()
    
    def get_available_regions(self) -> List[str]:
        """获取所有可用的地区"""
        query = "SELECT region_name FROM regions ORDER BY region_code"
        df = pd.read_sql(query, self.engine)
        return df['region_name'].tolist()
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取数据库统计信息"""
        with self.engine.connect() as conn:
            region_count = conn.execute(text("SELECT COUNT(*) FROM regions")).scalar()
            
            pop_count = conn.execute(text("SELECT COUNT(*) FROM population_data")).scalar()
            
            if self.db_type == 'sqlite':
                year_range = conn.execute(text("""
                    SELECT MIN(year) as min_year, MAX(year) as max_year 
                    FROM population_data
                """)).mappings().fetchone()
            else:
                year_range = conn.execute(text("""
                    SELECT MIN(year) as min_year, MAX(year) as max_year 
                    FROM population_data
                """)).mappings().fetchone()
            
            region_stats = pd.read_sql("""
                SELECT r.region_name, COUNT(*) as record_count
                FROM population_data p
                JOIN regions r ON p.region_id = r.id
                GROUP BY r.id, r.region_name
                ORDER BY record_count DESC
            """, self.engine)
        
        return {
            'region_count': region_count,
            'population_record_count': pop_count,
            'year_range': {
                'min': year_range['min_year'] if year_range else None,
                'max': year_range['max_year'] if year_range else None
            },
            'region_statistics': region_stats.to_dict('records')
        }
    
    def export_to_csv(self, filepath: str, **kwargs) -> str:
        """导出所有数据到CSV"""
        df = self.get_population_data(**kwargs)
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        logger.info(f"数据已导出到: {filepath}")
        return filepath
    
    def export_to_excel(self, filepath: str, **kwargs) -> str:
        """导出所有数据到Excel"""
        df = self.get_population_data(**kwargs)
        df.to_excel(filepath, index=False, engine='openpyxl')
        logger.info(f"数据已导出到: {filepath}")
        return filepath
    
    def log_crawl(
        self,
        spider_name: str,
        status: str = 'success',
        records_processed: int = 0,
        error_message: str = None,
        region_code: str = None,
        year: int = None
    ) -> int:
        """记录爬取日志"""
        if self.db_type == 'sqlite':
            query = text("""
                INSERT INTO crawl_logs (
                    spider_name, region_code, year, status,
                    records_processed, error_message, created_at
                ) VALUES (
                    :spider_name, :region_code, :year, :status,
                    :records_processed, :error_message, datetime('now')
                )
            """)
        else:
            query = text("""
                INSERT INTO crawl_logs (
                    spider_name, region_code, year, status,
                    records_processed, error_message, created_at
                ) VALUES (
                    :spider_name, :region_code, :year, :status,
                    :records_processed, :error_message, NOW()
                )
            """)
        
        with self.engine.begin() as conn:
            result = conn.execute(query, {
                'spider_name': spider_name,
                'region_code': region_code,
                'year': year,
                'status': status,
                'records_processed': records_processed,
                'error_message': error_message
            })
            return result.lastrowid
    
    def close(self):
        """关闭数据库连接"""
        if self.engine:
            self.engine.dispose()
            logger.info("数据库连接已关闭")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


def import_population_data(
    data: pd.DataFrame,
    db_config: Optional[Dict[str, Any]] = None
) -> Dict[str, int]:
    """
    便捷函数：导入人口数据到数据库
    
    Args:
        data: 人口数据DataFrame
        db_config: 数据库配置
        
    Returns:
        导入统计
    """
    with DataStorage(db_config) as storage:
        return storage.insert_population_data(data)

# 数据处理管道
import json
import os
import logging
from datetime import datetime
from itemadapter import ItemAdapter

import pymysql
from pymysql.cursors import DictCursor

logger = logging.getLogger(__name__)


class DataCleaningPipeline:
    """数据清洗管道"""
    
    def __init__(self):
        self.cleaned_count = 0
        self.skipped_count = 0
    
    def process_item(self, item, spider):
        adapter = ItemAdapter(item)
        
        # 检查必填字段
        required_fields = ['region_name', 'year']
        missing_fields = [field for field in required_fields if not adapter.get(field)]
        
        if missing_fields:
            self.skipped_count += 1
            logger.warning(f"跳过数据，缺少必填字段: {missing_fields}")
            return None
        
        # 数据验证和清洗
        self._validate_and_clean(item, adapter)
        
        self.cleaned_count += 1
        return item
    
    def _validate_and_clean(self, item, adapter):
        """验证和清洗数据"""
        
        # 验证年份范围
        year = adapter.get('year')
        if year:
            if year < 2000 or year > 2025:
                logger.warning(f"年份 {year} 超出合理范围")
        
        # 验证人口数据合理性
        population_fields = [
            'population_total', 'household_registration_pop', 'permanent_resident_pop',
            'age_0_14', 'age_15_64', 'age_65_plus',
            'male_population', 'female_population',
            'urban_population', 'rural_population'
        ]
        
        for field in population_fields:
            value = adapter.get(field)
            if value is not None:
                if value < 0:
                    logger.warning(f"字段 {field} 值 {value} 为负数，设为None")
                    adapter[field] = None
                elif value > 1_500_000_000:  # 超过中国总人口
                    logger.warning(f"字段 {field} 值 {value} 过大，可能为异常值")
        
        # 计算人口总数（如果缺失但有分项数据）
        if not adapter.get('population_total'):
            male = adapter.get('male_population')
            female = adapter.get('female_population')
            if male and female:
                adapter['population_total'] = male + female
                logger.info(f"从性别数据计算总人口: {adapter['population_total']}")
        
        # 计算衍生指标
        self._calculate_derived_metrics(item, adapter)
    
    def _calculate_derived_metrics(self, item, adapter):
        """计算衍生指标"""
        
        # 计算性别比
        male = adapter.get('male_population')
        female = adapter.get('female_population')
        if male and female and female > 0:
            if not adapter.get('sex_ratio'):
                adapter['sex_ratio'] = round((male / female) * 100, 2)
        
        # 计算城镇化率
        urban = adapter.get('urban_population')
        total = adapter.get('population_total')
        if urban and total and total > 0:
            if not adapter.get('urbanization_rate'):
                adapter['urbanization_rate'] = round((urban / total) * 100, 2)
        
        # 计算抚养比
        age_0_14 = adapter.get('age_0_14')
        age_15_64 = adapter.get('age_15_64')
        age_65_plus = adapter.get('age_65_plus')
        
        if age_0_14 is not None and age_15_64 is not None and age_65_plus is not None:
            if age_15_64 > 0:
                if not adapter.get('dependency_ratio'):
                    adapter['dependency_ratio'] = round(
                        ((age_0_14 + age_65_plus) / age_15_64) * 100, 2
                    )
                
                if not adapter.get('aging_index') and age_0_14 > 0:
                    adapter['aging_index'] = round(
                        (age_65_plus / age_0_14) * 100, 2
                    )
    
    def close_spider(self, spider):
        logger.info(f"数据清洗完成: 清洗 {self.cleaned_count} 条, 跳过 {self.skipped_count} 条")


class DatabasePipeline:
    """数据库存储管道"""
    
    def __init__(self, db_settings):
        self.db_settings = db_settings
        self.connection = None
        self.cursor = None
        self.inserted_count = 0
        self.updated_count = 0
    
    @classmethod
    def from_crawler(cls, crawler):
        db_settings = {
            'host': crawler.settings.get('DB_HOST', 'localhost'),
            'port': crawler.settings.getint('DB_PORT', 3306),
            'user': crawler.settings.get('DB_USER', 'root'),
            'password': crawler.settings.get('DB_PASSWORD', ''),
            'database': crawler.settings.get('DB_NAME', 'population_census'),
            'charset': crawler.settings.get('DB_CHARSET', 'utf8mb4'),
        }
        return cls(db_settings)
    
    def open_spider(self, spider):
        try:
            self.connection = pymysql.connect(
                **self.db_settings,
                cursorclass=DictCursor,
                autocommit=False
            )
            self.cursor = self.connection.cursor()
            logger.info("数据库连接成功")
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            raise
    
    def close_spider(self, spider):
        try:
            self.connection.commit()
            if self.cursor:
                self.cursor.close()
            if self.connection:
                self.connection.close()
            logger.info(f"数据库存储完成: 插入 {self.inserted_count} 条, 更新 {self.updated_count} 条")
        except Exception as e:
            logger.error(f"关闭数据库连接时出错: {e}")
    
    def process_item(self, item, spider):
        if item.__class__.__name__ == 'PopulationDataItem':
            self._process_population_data(item)
        elif item.__class__.__name__ == 'RegionItem':
            self._process_region_data(item)
        elif item.__class__.__name__ == 'CrawlLogItem':
            self._process_crawl_log(item)
        
        return item
    
    def _process_population_data(self, item):
        """处理人口数据"""
        adapter = ItemAdapter(item)
        
        # 先获取或插入地区信息
        region_id = self._get_or_create_region(adapter.get('region_code'), adapter.get('region_name'))
        
        if not region_id:
            logger.warning(f"无法获取地区ID: {adapter.get('region_name')}")
            return
        
        # 检查是否已存在
        check_sql = """
            SELECT id FROM population_data 
            WHERE region_id = %s AND year = %s
        """
        self.cursor.execute(check_sql, (region_id, adapter.get('year')))
        existing = self.cursor.fetchone()
        
        if existing:
            # 更新现有记录
            self._update_population_data(existing['id'], item)
            self.updated_count += 1
        else:
            # 插入新记录
            self._insert_population_data(region_id, item)
            self.inserted_count += 1
        
        # 定期提交
        if (self.inserted_count + self.updated_count) % 100 == 0:
            self.connection.commit()
    
    def _get_or_create_region(self, region_code, region_name):
        """获取或创建地区记录"""
        if not region_name:
            return None
        
        # 先尝试查找
        if region_code:
            check_sql = "SELECT id FROM regions WHERE region_code = %s"
            self.cursor.execute(check_sql, (region_code,))
            result = self.cursor.fetchone()
            if result:
                return result['id']
        
        # 按名称查找
        check_sql = "SELECT id FROM regions WHERE region_name = %s"
        self.cursor.execute(check_sql, (region_name,))
        result = self.cursor.fetchone()
        if result:
            return result['id']
        
        # 创建新记录
        insert_sql = """
            INSERT INTO regions (region_code, region_name, region_level)
            VALUES (%s, %s, 'province')
        """
        self.cursor.execute(insert_sql, (region_code, region_name))
        self.connection.commit()
        return self.cursor.lastrowid
    
    def _insert_population_data(self, region_id, item):
        """插入人口数据"""
        adapter = ItemAdapter(item)
        
        sql = """
            INSERT INTO population_data (
                region_id, year, population_total,
                household_registration_pop, permanent_resident_pop,
                age_0_14, age_15_64, age_65_plus,
                male_population, female_population,
                urban_population, rural_population,
                dependency_ratio, aging_index, sex_ratio, urbanization_rate,
                data_source, data_quality, is_estimated
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s
            )
        """
        
        values = (
            region_id, adapter.get('year'), adapter.get('population_total'),
            adapter.get('household_registration_pop'), adapter.get('permanent_resident_pop'),
            adapter.get('age_0_14'), adapter.get('age_15_64'), adapter.get('age_65_plus'),
            adapter.get('male_population'), adapter.get('female_population'),
            adapter.get('urban_population'), adapter.get('rural_population'),
            adapter.get('dependency_ratio'), adapter.get('aging_index'),
            adapter.get('sex_ratio'), adapter.get('urbanization_rate'),
            adapter.get('data_source', 'crawler'),
            adapter.get('data_quality', 'medium'),
            adapter.get('is_estimated', 0)
        )
        
        self.cursor.execute(sql, values)
    
    def _update_population_data(self, record_id, item):
        """更新人口数据"""
        adapter = ItemAdapter(item)
        
        sql = """
            UPDATE population_data SET
                population_total = %s,
                household_registration_pop = %s,
                permanent_resident_pop = %s,
                age_0_14 = %s, age_15_64 = %s, age_65_plus = %s,
                male_population = %s, female_population = %s,
                urban_population = %s, rural_population = %s,
                dependency_ratio = %s, aging_index = %s,
                sex_ratio = %s, urbanization_rate = %s,
                data_source = %s, data_quality = %s, is_estimated = %s,
                updated_at = NOW()
            WHERE id = %s
        """
        
        values = (
            adapter.get('population_total'),
            adapter.get('household_registration_pop'),
            adapter.get('permanent_resident_pop'),
            adapter.get('age_0_14'), adapter.get('age_15_64'), adapter.get('age_65_plus'),
            adapter.get('male_population'), adapter.get('female_population'),
            adapter.get('urban_population'), adapter.get('rural_population'),
            adapter.get('dependency_ratio'), adapter.get('aging_index'),
            adapter.get('sex_ratio'), adapter.get('urbanization_rate'),
            adapter.get('data_source', 'crawler'),
            adapter.get('data_quality', 'medium'),
            adapter.get('is_estimated', 0),
            record_id
        )
        
        self.cursor.execute(sql, values)
    
    def _process_region_data(self, item):
        """处理地区数据"""
        adapter = ItemAdapter(item)
        
        sql = """
            INSERT INTO regions (region_code, region_name, parent_code, region_level, longitude, latitude)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                region_name = VALUES(region_name),
                parent_code = VALUES(parent_code),
                region_level = VALUES(region_level),
                longitude = VALUES(longitude),
                latitude = VALUES(latitude)
        """
        
        values = (
            adapter.get('region_code'), adapter.get('region_name'),
            adapter.get('parent_code'), adapter.get('region_level', 'province'),
            adapter.get('longitude'), adapter.get('latitude')
        )
        
        self.cursor.execute(sql, values)
        self.connection.commit()
    
    def _process_crawl_log(self, item):
        """处理爬取日志"""
        adapter = ItemAdapter(item)
        
        sql = """
            INSERT INTO crawl_logs (
                spider_name, region_code, year, status,
                records_processed, error_message,
                start_time, end_time, duration_seconds
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        values = (
            adapter.get('spider_name'), adapter.get('region_code'),
            adapter.get('year'), adapter.get('status', 'success'),
            adapter.get('records_processed', 0), adapter.get('error_message'),
            adapter.get('start_time'), adapter.get('end_time'),
            adapter.get('duration_seconds')
        )
        
        self.cursor.execute(sql, values)
        self.connection.commit()


class JsonExportPipeline:
    """JSON导出管道"""
    
    def __init__(self, output_dir):
        self.output_dir = output_dir
        self.items = []
    
    @classmethod
    def from_crawler(cls, crawler):
        output_dir = crawler.settings.get('DATA_OUTPUT_PATH', 'data/raw/')
        return cls(output_dir)
    
    def open_spider(self, spider):
        os.makedirs(self.output_dir, exist_ok=True)
        self.items = []
    
    def process_item(self, item, spider):
        self.items.append(ItemAdapter(item).asdict())
        return item
    
    def close_spider(self, spider):
        if not self.items:
            return
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'{spider.name}_{timestamp}.json'
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(self.items, f, ensure_ascii=False, indent=2, default=str)
            logger.info(f"数据已导出到: {filepath}")
        except Exception as e:
            logger.error(f"导出JSON失败: {e}")

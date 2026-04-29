# 基础爬虫类
import scrapy
import logging
from datetime import datetime
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any

from spiders.items import PopulationDataItem, RegionItem, CrawlLogItem

logger = logging.getLogger(__name__)


class BasePopulationSpider(scrapy.Spider, ABC):
    """人口普查数据基础爬虫"""
    
    name = 'base_population'
    allowed_domains = []
    start_urls = []
    
    # 支持的地区列表
    supported_regions = [
        '北京市', '天津市', '河北省', '山西省', '内蒙古自治区',
        '辽宁省', '吉林省', '黑龙江省', '上海市', '江苏省',
        '浙江省', '安徽省', '福建省', '江西省', '山东省',
        '河南省', '湖北省', '湖南省', '广东省', '广西壮族自治区',
        '海南省', '重庆市', '四川省', '贵州省', '云南省',
        '西藏自治区', '陕西省', '甘肃省', '青海省', '宁夏回族自治区',
        '新疆维吾尔自治区'
    ]
    
    # 支持的年份范围
    year_range = (2000, 2023)
    
    def __init__(
        self,
        regions: Optional[str] = None,
        start_year: Optional[int] = None,
        end_year: Optional[int] = None,
        *args,
        **kwargs
    ):
        super().__init__(*args, **kwargs)
        
        # 解析地区参数
        if regions:
            self.target_regions = [r.strip() for r in regions.split(',')]
        else:
            self.target_regions = self.supported_regions
        
        # 解析年份参数
        self.start_year = int(start_year) if start_year else self.year_range[0]
        self.end_year = int(end_year) if end_year else self.year_range[1]
        
        # 统计信息
        self.start_time = None
        self.records_processed = 0
        self.errors = []
    
    def start_requests(self):
        """生成初始请求"""
        self.start_time = datetime.now()
        logger.info(f"爬虫启动: {self.name}")
        logger.info(f"目标地区: {self.target_regions}")
        logger.info(f"年份范围: {self.start_year} - {self.end_year}")
        
        for request in self._generate_requests():
            yield request
    
    @abstractmethod
    def _generate_requests(self) -> List[scrapy.Request]:
        """生成请求列表（子类实现）"""
        pass
    
    @abstractmethod
    def parse(self, response):
        """解析响应（子类实现）"""
        pass
    
    def create_population_item(
        self,
        region_name: str,
        year: int,
        data: Dict[str, Any]
    ) -> PopulationDataItem:
        """创建人口数据项"""
        item = PopulationDataItem()
        
        # 基本信息
        item['region_name'] = region_name
        item['year'] = year
        item['region_code'] = data.get('region_code')
        
        # 人口总数
        item['population_total'] = data.get('population_total')
        item['household_registration_pop'] = data.get('household_registration_pop')
        item['permanent_resident_pop'] = data.get('permanent_resident_pop')
        
        # 年龄结构
        item['age_0_14'] = data.get('age_0_14')
        item['age_15_64'] = data.get('age_15_64')
        item['age_65_plus'] = data.get('age_65_plus')
        
        # 性别结构
        item['male_population'] = data.get('male_population')
        item['female_population'] = data.get('female_population')
        
        # 城乡结构
        item['urban_population'] = data.get('urban_population')
        item['rural_population'] = data.get('rural_population')
        
        # 衍生指标
        item['dependency_ratio'] = data.get('dependency_ratio')
        item['aging_index'] = data.get('aging_index')
        item['sex_ratio'] = data.get('sex_ratio')
        item['urbanization_rate'] = data.get('urbanization_rate')
        
        # 元数据
        item['data_source'] = data.get('data_source', self.name)
        item['data_quality'] = data.get('data_quality', 'medium')
        item['is_estimated'] = data.get('is_estimated', 0)
        
        self.records_processed += 1
        return item
    
    def create_region_item(self, region_data: Dict[str, Any]) -> RegionItem:
        """创建地区数据项"""
        item = RegionItem()
        item['region_code'] = region_data.get('region_code')
        item['region_name'] = region_data.get('region_name')
        item['parent_code'] = region_data.get('parent_code')
        item['region_level'] = region_data.get('region_level', 'province')
        item['longitude'] = region_data.get('longitude')
        item['latitude'] = region_data.get('latitude')
        return item
    
    def create_crawl_log_item(
        self,
        status: str = 'success',
        error_message: Optional[str] = None
    ) -> CrawlLogItem:
        """创建爬取日志项"""
        end_time = datetime.now()
        duration = int((end_time - self.start_time).total_seconds()) if self.start_time else 0
        
        item = CrawlLogItem()
        item['spider_name'] = self.name
        item['status'] = status
        item['records_processed'] = self.records_processed
        item['error_message'] = error_message
        item['start_time'] = self.start_time
        item['end_time'] = end_time
        item['duration_seconds'] = duration
        return item
    
    def closed(self, reason):
        """爬虫关闭时"""
        end_time = datetime.now()
        duration = int((end_time - self.start_time).total_seconds()) if self.start_time else 0
        
        logger.info(f"爬虫结束: {self.name}")
        logger.info(f"处理记录数: {self.records_processed}")
        logger.info(f"耗时: {duration} 秒")
        logger.info(f"结束原因: {reason}")

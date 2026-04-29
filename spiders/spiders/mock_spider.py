# 模拟爬虫 - 使用模拟数据生成器
import scrapy
import logging
from datetime import datetime
from typing import List, Optional

from spiders.base_spider import BasePopulationSpider
from spiders.items import PopulationDataItem, CrawlLogItem
from spiders.mock_data_generator import MockPopulationDataGenerator

logger = logging.getLogger(__name__)


class MockPopulationSpider(BasePopulationSpider):
    """
    模拟人口普查数据爬虫
    
    这个爬虫使用MockPopulationDataGenerator生成模拟数据，
    用于测试系统的其他模块。
    """
    
    name = 'mock_population'
    description = '模拟人口普查数据爬虫（用于测试）'
    
    def __init__(
        self,
        regions: Optional[str] = None,
        start_year: Optional[int] = None,
        end_year: Optional[int] = None,
        seed: int = 42,
        *args,
        **kwargs
    ):
        super().__init__(regions, start_year, end_year, *args, **kwargs)
        
        # 初始化数据生成器
        self.generator = MockPopulationDataGenerator(seed=int(seed))
        
        logger.info(f"模拟爬虫初始化完成")
        logger.info(f"目标地区: {self.target_regions}")
        logger.info(f"年份范围: {self.start_year} - {self.end_year}")
        logger.info(f"随机种子: {seed}")
    
    def _generate_requests(self) -> List[scrapy.Request]:
        """生成模拟请求列表"""
        # 对于模拟爬虫，我们创建一个虚拟请求来触发parse方法
        return [
            scrapy.Request(
                url='file:///mock_data',
                callback=self.parse,
                meta={'dont_filter': True}
            )
        ]
    
    def parse(self, response):
        """解析响应（生成模拟数据）"""
        logger.info("开始生成模拟人口数据...")
        
        # 生成数据
        for region in self.target_regions:
            for year in range(self.start_year, self.end_year + 1):
                # 生成单条数据
                data = self.generator.generate_region_data(region, year)
                
                # 创建Item
                item = self.create_population_item(
                    region_name=region,
                    year=year,
                    data=data
                )
                
                # 每隔100条记录输出一次进度
                if self.records_processed % 100 == 0:
                    logger.info(f"已生成 {self.records_processed} 条记录")
                
                yield item
        
        # 生成爬取日志
        logger.info(f"数据生成完成，共生成 {self.records_processed} 条记录")
        
        # 输出统计信息
        self._output_statistics()
    
    def _output_statistics(self):
        """输出统计信息"""
        logger.info("\n" + "=" * 50)
        logger.info("数据生成统计:")
        logger.info("=" * 50)
        logger.info(f"地区数量: {len(self.target_regions)}")
        logger.info(f"年份范围: {self.start_year} - {self.end_year}")
        logger.info(f"总记录数: {self.records_processed}")
        logger.info(f"预计每条记录字段数: 约20个")
        logger.info("=" * 50)


class LocalGovMockSpider(BasePopulationSpider):
    """
    模拟地方政府数据爬虫
    
    模拟从地方政府网站获取的数据，特点是：
    - 数据可能不如国家统计局完整
    - 可能包含更多的区县级别数据
    - 数据质量可能有差异
    """
    
    name = 'local_gov_mock'
    description = '模拟地方政府数据爬虫'
    
    def __init__(
        self,
        regions: Optional[str] = None,
        start_year: Optional[int] = None,
        end_year: Optional[int] = None,
        *args,
        **kwargs
    ):
        super().__init__(regions, start_year, end_year, *args, **kwargs)
        
        # 使用不同的随机种子，生成与国家统计局略有差异的数据
        self.generator = MockPopulationDataGenerator(seed=12345)
        
        # 地方政府数据可能不完整的地区
        self.incomplete_regions = ['西藏自治区', '青海省', '宁夏回族自治区']
    
    def _generate_requests(self) -> List[scrapy.Request]:
        """生成模拟请求列表"""
        return [
            scrapy.Request(
                url='file:///local_gov_mock',
                callback=self.parse,
                meta={'dont_filter': True}
            )
        ]
    
    def parse(self, response):
        """解析响应"""
        logger.info("开始生成地方政府模拟数据...")
        
        for region in self.target_regions:
            # 某些地区数据不完整
            if region in self.incomplete_regions:
                # 只生成最近5年的数据
                local_start_year = max(self.start_year, self.end_year - 5)
            else:
                local_start_year = self.start_year
            
            for year in range(local_start_year, self.end_year + 1):
                # 生成数据
                data = self.generator.generate_region_data(region, year)
                
                # 地方政府数据可能有一些字段缺失
                if region in self.incomplete_regions:
                    # 随机删除一些字段
                    missing_fields = ['age_0_14', 'age_15_64', 'age_65_plus']
                    if year < self.end_year - 2:
                        for field in missing_fields:
                            if field in data and random.random() < 0.3:
                                data[field] = None
                
                # 设置数据源为地方政府
                data['data_source'] = 'local_government'
                data['data_quality'] = 'medium' if region in self.incomplete_regions else 'high'
                
                # 创建Item
                item = self.create_population_item(
                    region_name=region,
                    year=year,
                    data=data
                )
                
                yield item
        
        logger.info(f"地方政府数据生成完成，共生成 {self.records_processed} 条记录")


import random  # 用于上面的随机缺失字段


# 便捷函数：运行模拟爬虫
def run_mock_spider(
    regions: List[str] = None,
    start_year: int = 2010,
    end_year: int = 2023,
    output_format: str = 'json'
) -> List[dict]:
    """
    便捷函数：运行模拟爬虫并获取数据
    
    Args:
        regions: 目标地区列表
        start_year: 起始年份
        end_year: 结束年份
        output_format: 输出格式
        
    Returns:
        生成的数据列表
    """
    generator = MockPopulationDataGenerator(seed=42)
    
    if regions is None:
        regions = list(MockPopulationDataGenerator.PROVINCE_CONFIG.keys())
    
    data = generator.generate_all_regions_data(
        start_year=start_year,
        end_year=end_year,
        regions=regions
    )
    
    logger.info(f"生成了 {len(data)} 条模拟人口数据")
    
    return data

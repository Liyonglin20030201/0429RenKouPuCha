# 定义爬虫数据项
import scrapy
from scrapy.loader.processors import MapCompose, TakeFirst, Join

def clean_text(text):
    """清理文本数据"""
    if text:
        return text.strip().replace('\n', '').replace('\r', '')
    return text

def convert_to_int(value):
    """转换为整数"""
    if value:
        value = str(value).replace(',', '').replace('，', '').strip()
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return None
    return None

def convert_to_float(value):
    """转换为浮点数"""
    if value:
        value = str(value).replace(',', '').replace('，', '').replace('%', '').strip()
        try:
            return float(value)
        except (ValueError, TypeError):
            return None
    return None

class PopulationDataItem(scrapy.Item):
    """人口普查数据项"""
    
    # 基本信息
    region_name = scrapy.Field(
        input_processor=MapCompose(clean_text),
        output_processor=TakeFirst()
    )
    region_code = scrapy.Field(
        input_processor=MapCompose(clean_text),
        output_processor=TakeFirst()
    )
    year = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    
    # 人口总数
    population_total = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    household_registration_pop = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    permanent_resident_pop = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    
    # 年龄结构
    age_0_14 = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    age_15_64 = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    age_65_plus = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    
    # 性别结构
    male_population = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    female_population = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    
    # 城乡结构
    urban_population = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    rural_population = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    
    # 衍生指标（从原始数据计算或直接获取）
    dependency_ratio = scrapy.Field(
        input_processor=MapCompose(convert_to_float),
        output_processor=TakeFirst()
    )
    aging_index = scrapy.Field(
        input_processor=MapCompose(convert_to_float),
        output_processor=TakeFirst()
    )
    sex_ratio = scrapy.Field(
        input_processor=MapCompose(convert_to_float),
        output_processor=TakeFirst()
    )
    urbanization_rate = scrapy.Field(
        input_processor=MapCompose(convert_to_float),
        output_processor=TakeFirst()
    )
    
    # 元数据
    data_source = scrapy.Field(
        input_processor=MapCompose(clean_text),
        output_processor=TakeFirst()
    )
    data_quality = scrapy.Field(
        input_processor=MapCompose(clean_text),
        output_processor=TakeFirst()
    )
    is_estimated = scrapy.Field(
        output_processor=TakeFirst()
    )

class RegionItem(scrapy.Item):
    """地区信息项"""
    
    region_code = scrapy.Field(
        input_processor=MapCompose(clean_text),
        output_processor=TakeFirst()
    )
    region_name = scrapy.Field(
        input_processor=MapCompose(clean_text),
        output_processor=TakeFirst()
    )
    parent_code = scrapy.Field(
        input_processor=MapCompose(clean_text),
        output_processor=TakeFirst()
    )
    region_level = scrapy.Field(
        input_processor=MapCompose(clean_text),
        output_processor=TakeFirst()
    )
    longitude = scrapy.Field(
        input_processor=MapCompose(convert_to_float),
        output_processor=TakeFirst()
    )
    latitude = scrapy.Field(
        input_processor=MapCompose(convert_to_float),
        output_processor=TakeFirst()
    )

class CrawlLogItem(scrapy.Item):
    """爬取日志项"""
    
    spider_name = scrapy.Field(
        input_processor=MapCompose(clean_text),
        output_processor=TakeFirst()
    )
    region_code = scrapy.Field(
        input_processor=MapCompose(clean_text),
        output_processor=TakeFirst()
    )
    year = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    status = scrapy.Field(
        input_processor=MapCompose(clean_text),
        output_processor=TakeFirst()
    )
    records_processed = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )
    error_message = scrapy.Field(
        input_processor=MapCompose(clean_text),
        output_processor=TakeFirst()
    )
    start_time = scrapy.Field(
        output_processor=TakeFirst()
    )
    end_time = scrapy.Field(
        output_processor=TakeFirst()
    )
    duration_seconds = scrapy.Field(
        input_processor=MapCompose(convert_to_int),
        output_processor=TakeFirst()
    )

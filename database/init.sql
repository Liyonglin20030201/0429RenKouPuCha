-- 人口普查数据可视化分析系统 - 数据库初始化脚本
-- 创建数据库和表结构

-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS population_census 
DEFAULT CHARACTER SET utf8mb4 
DEFAULT COLLATE utf8mb4_unicode_ci;

USE population_census;

-- 地区信息表
CREATE TABLE IF NOT EXISTS regions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    region_code VARCHAR(10) NOT NULL UNIQUE COMMENT '地区编码',
    region_name VARCHAR(50) NOT NULL COMMENT '地区名称',
    parent_code VARCHAR(10) COMMENT '上级地区编码',
    region_level ENUM('province', 'city', 'county') DEFAULT 'province' COMMENT '地区级别',
    longitude DECIMAL(10, 7) COMMENT '经度',
    latitude DECIMAL(10, 7) COMMENT '纬度',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_region_code (region_code),
    INDEX idx_parent_code (parent_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='地区信息表';

-- 人口普查数据表
CREATE TABLE IF NOT EXISTS population_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    region_id INT NOT NULL COMMENT '地区ID',
    year INT NOT NULL COMMENT '年份',
    population_total BIGINT COMMENT '总人口',
    household_registration_pop BIGINT COMMENT '户籍人口',
    permanent_resident_pop BIGINT COMMENT '常住人口',
    
    -- 年龄结构
    age_0_14 BIGINT COMMENT '0-14岁人口',
    age_15_64 BIGINT COMMENT '15-64岁人口',
    age_65_plus BIGINT COMMENT '65岁以上人口',
    
    -- 性别结构
    male_population BIGINT COMMENT '男性人口',
    female_population BIGINT COMMENT '女性人口',
    
    -- 城乡结构
    urban_population BIGINT COMMENT '城镇人口',
    rural_population BIGINT COMMENT '乡村人口',
    
    -- 衍生指标
    dependency_ratio DECIMAL(5, 2) COMMENT '抚养比',
    aging_index DECIMAL(5, 2) COMMENT '老龄化指数',
    sex_ratio DECIMAL(5, 2) COMMENT '性别比（女=100）',
    urbanization_rate DECIMAL(5, 2) COMMENT '城镇化率',
    
    -- 元数据
    data_source VARCHAR(100) COMMENT '数据来源',
    data_quality ENUM('high', 'medium', 'low') DEFAULT 'medium' COMMENT '数据质量',
    is_estimated TINYINT(1) DEFAULT 0 COMMENT '是否为估算值',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    UNIQUE KEY uk_region_year (region_id, year),
    INDEX idx_year (year),
    INDEX idx_region_year (region_id, year),
    FOREIGN KEY (region_id) REFERENCES regions(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='人口普查数据表';

-- 数据采集日志表
CREATE TABLE IF NOT EXISTS crawl_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    spider_name VARCHAR(50) NOT NULL COMMENT '爬虫名称',
    region_code VARCHAR(10) COMMENT '地区编码',
    year INT COMMENT '采集年份',
    status ENUM('success', 'failed', 'partial') DEFAULT 'success' COMMENT '采集状态',
    records_processed INT DEFAULT 0 COMMENT '处理记录数',
    error_message TEXT COMMENT '错误信息',
    start_time DATETIME COMMENT '开始时间',
    end_time DATETIME COMMENT '结束时间',
    duration_seconds INT COMMENT '耗时（秒）',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_spider_name (spider_name),
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据采集日志表';

-- 数据清洗规则表
CREATE TABLE IF NOT EXISTS cleaning_rules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    rule_name VARCHAR(100) NOT NULL COMMENT '规则名称',
    target_table VARCHAR(50) NOT NULL COMMENT '目标表',
    target_column VARCHAR(50) NOT NULL COMMENT '目标列',
    rule_type ENUM('missing_value', 'outlier', 'format', 'duplicate') NOT NULL COMMENT '规则类型',
    rule_config TEXT NOT NULL COMMENT '规则配置（JSON格式）',
    is_active TINYINT(1) DEFAULT 1 COMMENT '是否启用',
    priority INT DEFAULT 0 COMMENT '优先级',
    description TEXT COMMENT '规则描述',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_target (target_table, target_column),
    INDEX idx_rule_type (rule_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据清洗规则表';

-- 导出任务表
CREATE TABLE IF NOT EXISTS export_tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    task_name VARCHAR(100) NOT NULL COMMENT '任务名称',
    export_type ENUM('excel', 'pdf', 'csv', 'json') NOT NULL COMMENT '导出类型',
    parameters TEXT NOT NULL COMMENT '导出参数（JSON格式）',
    file_path VARCHAR(255) COMMENT '文件路径',
    file_size BIGINT COMMENT '文件大小（字节）',
    status ENUM('pending', 'processing', 'completed', 'failed') DEFAULT 'pending' COMMENT '任务状态',
    progress INT DEFAULT 0 COMMENT '进度（0-100）',
    error_message TEXT COMMENT '错误信息',
    created_by VARCHAR(50) COMMENT '创建人',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME COMMENT '完成时间',
    
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='导出任务表';

-- 初始化地区数据（示例数据）
INSERT INTO regions (region_code, region_name, region_level) VALUES
('110000', '北京市', 'province'),
('120000', '天津市', 'province'),
('130000', '河北省', 'province'),
('140000', '山西省', 'province'),
('150000', '内蒙古自治区', 'province'),
('210000', '辽宁省', 'province'),
('220000', '吉林省', 'province'),
('230000', '黑龙江省', 'province'),
('310000', '上海市', 'province'),
('320000', '江苏省', 'province'),
('330000', '浙江省', 'province'),
('340000', '安徽省', 'province'),
('350000', '福建省', 'province'),
('360000', '江西省', 'province'),
('370000', '山东省', 'province'),
('410000', '河南省', 'province'),
('420000', '湖北省', 'province'),
('430000', '湖南省', 'province'),
('440000', '广东省', 'province'),
('450000', '广西壮族自治区', 'province'),
('460000', '海南省', 'province'),
('500000', '重庆市', 'province'),
('510000', '四川省', 'province'),
('520000', '贵州省', 'province'),
('530000', '云南省', 'province'),
('540000', '西藏自治区', 'province'),
('610000', '陕西省', 'province'),
('620000', '甘肃省', 'province'),
('630000', '青海省', 'province'),
('640000', '宁夏回族自治区', 'province'),
('650000', '新疆维吾尔自治区', 'province');

-- 插入数据清洗规则示例
INSERT INTO cleaning_rules (rule_name, target_table, target_column, rule_type, rule_config, description) VALUES
('缺失值填充_总人口', 'population_data', 'population_total', 'missing_value', 
 '{"method": "interpolate", "strategy": "linear"}', '使用线性插值填充总人口缺失值'),
('异常值检测_性别比', 'population_data', 'sex_ratio', 'outlier',
 '{"method": "range", "min": 90, "max": 120}', '性别比异常值检测（90-120范围）'),
('重复数据处理', 'population_data', '*', 'duplicate',
 '{"method": "keep_latest", "keys": ["region_id", "year"]}', '按地区和年份去重');

-- 创建视图：人口综合视图
CREATE OR REPLACE VIEW v_population_summary AS
SELECT 
    r.region_name,
    r.region_code,
    p.year,
    p.population_total,
    p.household_registration_pop,
    p.permanent_resident_pop,
    p.age_0_14,
    p.age_15_64,
    p.age_65_plus,
    p.male_population,
    p.female_population,
    p.urban_population,
    p.rural_population,
    p.dependency_ratio,
    p.aging_index,
    p.sex_ratio,
    p.urbanization_rate
FROM population_data p
JOIN regions r ON p.region_id = r.id
ORDER BY r.region_code, p.year;

-- 创建存储过程：计算衍生指标
DELIMITER //

CREATE PROCEDURE IF NOT EXISTS calculate_derived_metrics(
    IN p_region_id INT,
    IN p_year INT
)
BEGIN
    UPDATE population_data
    SET 
        -- 计算抚养比 = (0-14岁 + 65岁以上) / 15-64岁 * 100
        dependency_ratio = CASE 
            WHEN age_15_64 > 0 THEN ROUND(((age_0_14 + age_65_plus) / age_15_64) * 100, 2)
            ELSE NULL 
        END,
        -- 计算老龄化指数 = 65岁以上 / 总人口 * 100
        aging_index = CASE 
            WHEN population_total > 0 THEN ROUND((age_65_plus / population_total) * 100, 2)
            ELSE NULL 
        END,
        -- 计算性别比 = 男性人口 / 女性人口 * 100
        sex_ratio = CASE 
            WHEN female_population > 0 THEN ROUND((male_population / female_population) * 100, 2)
            ELSE NULL 
        END,
        -- 计算城镇化率 = 城镇人口 / 总人口 * 100
        urbanization_rate = CASE 
            WHEN population_total > 0 THEN ROUND((urban_population / population_total) * 100, 2)
            ELSE NULL 
        END
    WHERE (p_region_id IS NULL OR region_id = p_region_id)
      AND (p_year IS NULL OR year = p_year);
END //

DELIMITER ;

-- 创建触发器：插入数据时自动计算衍生指标
DELIMITER //

CREATE TRIGGER IF NOT EXISTS trg_population_insert_metrics
BEFORE INSERT ON population_data
FOR EACH ROW
BEGIN
    -- 计算抚养比
    IF NEW.age_15_64 IS NOT NULL AND NEW.age_15_64 > 0 THEN
        SET NEW.dependency_ratio = ROUND(((NEW.age_0_14 + NEW.age_65_plus) / NEW.age_15_64) * 100, 2);
    END IF;
    
    -- 计算老龄化指数
    IF NEW.population_total IS NOT NULL AND NEW.population_total > 0 THEN
        SET NEW.aging_index = ROUND((NEW.age_65_plus / NEW.population_total) * 100, 2);
    END IF;
    
    -- 计算性别比
    IF NEW.female_population IS NOT NULL AND NEW.female_population > 0 THEN
        SET NEW.sex_ratio = ROUND((NEW.male_population / NEW.female_population) * 100, 2);
    END IF;
    
    -- 计算城镇化率
    IF NEW.population_total IS NOT NULL AND NEW.population_total > 0 THEN
        SET NEW.urbanization_rate = ROUND((NEW.urban_population / NEW.population_total) * 100, 2);
    END IF;
END //

DELIMITER ;

-- 完成
SELECT '数据库初始化完成！' AS message;

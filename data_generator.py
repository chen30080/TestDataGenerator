# -*- coding: utf-8 -*-
"""
测试数据智能生成器 - 核心数据生成模块
DataGenerator: 支持基础类型、业务类型、列表选择、字段关联等多种数据生成规则
"""

import random
import string
import time
import json
from datetime import datetime, timedelta
from faker import Faker

fake = Faker('zh_CN')


class FieldRule:
    """字段规则定义"""

    # 数据类型常量
    TYPE_INT = '整数 (Integer)'
    TYPE_STRING = '字符串 (String)'
    TYPE_FLOAT = '浮点数 (Float)'
    TYPE_BOOL = '布尔值 (Boolean)'
    TYPE_NAME = '姓名 (Name)'
    TYPE_PHONE = '手机号 (Phone)'
    TYPE_EMAIL = '邮箱 (Email)'
    TYPE_ID_CARD = '身份证号 (ID Card)'
    TYPE_ADDRESS = '地址 (Address)'
    TYPE_DATETIME = '当前时间 (DateTime)'
    TYPE_LIST = '列表选择 (List)'
    TYPE_AUTO_INC = '自增ID (Auto Increment)'

    ALL_TYPES = [
        TYPE_INT, TYPE_STRING, TYPE_FLOAT, TYPE_BOOL,
        TYPE_NAME, TYPE_PHONE, TYPE_EMAIL, TYPE_ID_CARD,
        TYPE_ADDRESS, TYPE_DATETIME, TYPE_LIST, TYPE_AUTO_INC,
    ]

    def __init__(self, field_name, data_type, **kwargs):
        self.field_name = field_name
        self.data_type = data_type
        # 整数/浮点数范围
        self.min_val = kwargs.get('min_val', 0)
        self.max_val = kwargs.get('max_val', 10000)
        # 字符串长度
        self.str_length = kwargs.get('str_length', 10)
        # 列表选择的值
        self.list_values = kwargs.get('list_values', [])
        # 关联字段名称和规则
        self.related_field = kwargs.get('related_field', None)
        self.related_rule = kwargs.get('related_rule', None)  # 'after' | 'before'
        self.related_offset_days = kwargs.get('related_offset_days', 1)
        # 自增起始值
        self.auto_inc_start = kwargs.get('auto_inc_start', 1)
        # 日期格式
        self.datetime_format = kwargs.get('datetime_format', '%Y-%m-%d %H:%M:%S')
        # 浮点数精度
        self.float_precision = kwargs.get('float_precision', 2)

    def to_dict(self):
        return {
            'field_name': self.field_name,
            'data_type': self.data_type,
            'min_val': self.min_val,
            'max_val': self.max_val,
            'str_length': self.str_length,
            'list_values': self.list_values,
            'related_field': self.related_field,
            'related_rule': self.related_rule,
            'related_offset_days': self.related_offset_days,
            'auto_inc_start': self.auto_inc_start,
            'datetime_format': self.datetime_format,
            'float_precision': self.float_precision,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            field_name=d['field_name'],
            data_type=d['data_type'],
            min_val=d.get('min_val', 0),
            max_val=d.get('max_val', 10000),
            str_length=d.get('str_length', 10),
            list_values=d.get('list_values', []),
            related_field=d.get('related_field', None),
            related_rule=d.get('related_rule', None),
            related_offset_days=d.get('related_offset_days', 1),
            auto_inc_start=d.get('auto_inc_start', 1),
            datetime_format=d.get('datetime_format', '%Y-%m-%d %H:%M:%S'),
            float_precision=d.get('float_precision', 2),
        )


class DataGenerator:
    """
    核心数据生成器
    支持基础类型、业务类型、列表选择、字段关联等多种规则
    """

    def __init__(self):
        self.fields = []  # List[FieldRule]
        self._auto_inc_counters = {}

    def add_field(self, field_rule):
        """添加字段规则"""
        self.fields.append(field_rule)

    def remove_field(self, field_name):
        """按名称移除字段"""
        self.fields = [f for f in self.fields if f.field_name != field_name]

    def clear_fields(self):
        """清空所有字段"""
        self.fields.clear()
        self._auto_inc_counters.clear()

    def _generate_single_value(self, rule, row_index, current_row):
        """根据规则生成单条字段值"""
        dt = rule.data_type

        if dt == FieldRule.TYPE_INT:
            return random.randint(int(rule.min_val), int(rule.max_val))

        elif dt == FieldRule.TYPE_STRING:
            length = int(rule.str_length)
            return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

        elif dt == FieldRule.TYPE_FLOAT:
            val = random.uniform(float(rule.min_val), float(rule.max_val))
            return round(val, int(rule.float_precision))

        elif dt == FieldRule.TYPE_BOOL:
            return random.choice([True, False])

        elif dt == FieldRule.TYPE_NAME:
            return fake.name()

        elif dt == FieldRule.TYPE_PHONE:
            return fake.phone_number()

        elif dt == FieldRule.TYPE_EMAIL:
            return fake.email()

        elif dt == FieldRule.TYPE_ID_CARD:
            return fake.ssn()

        elif dt == FieldRule.TYPE_ADDRESS:
            return fake.address().replace('\n', ' ')

        elif dt == FieldRule.TYPE_DATETIME:
            # 支持字段关联：晚于/早于某个字段
            if rule.related_field and rule.related_rule:
                ref_value = current_row.get(rule.related_field)
                if ref_value:
                    try:
                        ref_dt = datetime.strptime(str(ref_value), rule.datetime_format)
                        offset = timedelta(days=rule.related_offset_days)
                        if rule.related_rule == 'after':
                            base = ref_dt + offset
                        elif rule.related_rule == 'before':
                            base = ref_dt - offset
                        else:
                            base = ref_dt
                        # 加一点随机偏移（0~23小时）
                        base += timedelta(hours=random.randint(0, 23),
                                          minutes=random.randint(0, 59))
                        return base.strftime(rule.datetime_format)
                    except (ValueError, TypeError):
                        pass
            # 默认：过去30天内的随机时间
            now = datetime.now()
            delta = timedelta(days=random.randint(0, 30),
                              hours=random.randint(0, 23),
                              minutes=random.randint(0, 59),
                              seconds=random.randint(0, 59))
            return (now - delta).strftime(rule.datetime_format)

        elif dt == FieldRule.TYPE_LIST:
            if rule.list_values:
                return random.choice(rule.list_values)
            return ''

        elif dt == FieldRule.TYPE_AUTO_INC:
            key = rule.field_name
            if key not in self._auto_inc_counters:
                self._auto_inc_counters[key] = int(rule.auto_inc_start)
            val = self._auto_inc_counters[key]
            self._auto_inc_counters[key] += 1
            return val

        return None

    def generate(self, count=10):
        """
        批量生成数据
        :param count: 生成条数 (1~1000)
        :return: List[dict]
        """
        count = max(1, min(1000, int(count)))
        self._auto_inc_counters.clear()
        results = []

        for i in range(count):
            row = {}
            for rule in self.fields:
                row[rule.field_name] = self._generate_single_value(rule, i, row)
            results.append(row)

        return results


class OutputFormatter:
    """输出格式化器，支持 SQL INSERT 和 JSON"""

    @staticmethod
    def to_json(data, indent=2):
        """转为 JSON 字符串"""
        return json.dumps(data, ensure_ascii=False, indent=indent, default=str)

    @staticmethod
    def to_sql(data, table_name='test_table'):
        """
        转为 SQL INSERT 语句
        :param data: List[dict]
        :param table_name: 表名
        :return: SQL字符串
        """
        if not data:
            return ''

        lines = []
        columns = list(data[0].keys())
        col_str = ', '.join(['`{}`'.format(c) for c in columns])

        for row in data:
            values = []
            for col in columns:
                val = row[col]
                if val is None:
                    values.append('NULL')
                elif isinstance(val, bool):
                    values.append('1' if val else '0')
                elif isinstance(val, (int, float)):
                    values.append(str(val))
                else:
                    escaped = str(val).replace("'", "\\'")
                    values.append("'{}'".format(escaped))
            val_str = ', '.join(values)
            lines.append('INSERT INTO `{}` ({}) VALUES ({});'.format(
                table_name, col_str, val_str))

        return '\n'.join(lines)

    @staticmethod
    def to_sql_batch(data, table_name='test_table'):
        """
        转为批量 SQL INSERT 语句（单条 INSERT 多行 VALUES）
        """
        if not data:
            return ''

        columns = list(data[0].keys())
        col_str = ', '.join(['`{}`'.format(c) for c in columns])

        value_rows = []
        for row in data:
            values = []
            for col in columns:
                val = row[col]
                if val is None:
                    values.append('NULL')
                elif isinstance(val, bool):
                    values.append('1' if val else '0')
                elif isinstance(val, (int, float)):
                    values.append(str(val))
                else:
                    escaped = str(val).replace("'", "\\'")
                    values.append("'{}'".format(escaped))
            value_rows.append('  ({})'.format(', '.join(values)))

        return 'INSERT INTO `{}` ({})\nVALUES\n{};'.format(
            table_name, col_str, ',\n'.join(value_rows))

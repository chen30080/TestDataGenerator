# -*- coding: utf-8 -*-
"""
测试数据智能生成器 - 单元测试 & 性能测试
"""

import sys
import os
import time
import json
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_generator import FieldRule, DataGenerator, OutputFormatter


class TestFieldRule(unittest.TestCase):
    """FieldRule 序列化/反序列化测试"""

    def test_to_dict_and_back(self):
        rule = FieldRule('user_name', FieldRule.TYPE_NAME)
        d = rule.to_dict()
        restored = FieldRule.from_dict(d)
        self.assertEqual(restored.field_name, 'user_name')
        self.assertEqual(restored.data_type, FieldRule.TYPE_NAME)

    def test_list_rule(self):
        rule = FieldRule('status', FieldRule.TYPE_LIST,
                         list_values=['待支付', '已支付', '已取消'])
        d = rule.to_dict()
        self.assertEqual(d['list_values'], ['待支付', '已支付', '已取消'])

    def test_datetime_related_rule(self):
        rule = FieldRule('end_time', FieldRule.TYPE_DATETIME,
                         related_field='start_time', related_rule='after',
                         related_offset_days=2)
        self.assertEqual(rule.related_field, 'start_time')
        self.assertEqual(rule.related_rule, 'after')
        self.assertEqual(rule.related_offset_days, 2)


class TestDataGeneratorBasicTypes(unittest.TestCase):
    """基础类型生成测试"""

    def setUp(self):
        self.gen = DataGenerator()

    def test_integer_range(self):
        self.gen.add_field(FieldRule('age', FieldRule.TYPE_INT, min_val=18, max_val=65))
        data = self.gen.generate(100)
        self.assertEqual(len(data), 100)
        for row in data:
            self.assertIn('age', row)
            self.assertIsInstance(row['age'], int)
            self.assertGreaterEqual(row['age'], 18)
            self.assertLessEqual(row['age'], 65)

    def test_string_length(self):
        self.gen.add_field(FieldRule('code', FieldRule.TYPE_STRING, str_length=8))
        data = self.gen.generate(50)
        for row in data:
            self.assertEqual(len(row['code']), 8)

    def test_float_precision(self):
        self.gen.add_field(FieldRule('price', FieldRule.TYPE_FLOAT,
                                    min_val=0.01, max_val=999.99, float_precision=2))
        data = self.gen.generate(100)
        for row in data:
            s = str(row['price'])
            if '.' in s:
                decimals = len(s.split('.')[1])
                self.assertLessEqual(decimals, 2)

    def test_boolean(self):
        self.gen.add_field(FieldRule('active', FieldRule.TYPE_BOOL))
        data = self.gen.generate(100)
        values = set(row['active'] for row in data)
        self.assertTrue(values.issubset({True, False}))
        # 100条数据中应该同时存在 True 和 False（极小概率全相同，但可忽略）
        self.assertEqual(len(values), 2)


class TestDataGeneratorBusinessTypes(unittest.TestCase):
    """业务类型生成测试"""

    def setUp(self):
        self.gen = DataGenerator()

    def test_name_not_empty(self):
        self.gen.add_field(FieldRule('name', FieldRule.TYPE_NAME))
        data = self.gen.generate(10)
        for row in data:
            self.assertTrue(len(row['name']) > 0)

    def test_phone_format(self):
        self.gen.add_field(FieldRule('phone', FieldRule.TYPE_PHONE))
        data = self.gen.generate(50)
        for row in data:
            phone = row['phone']
            self.assertTrue(len(phone) >= 11)

    def test_email_contains_at(self):
        self.gen.add_field(FieldRule('email', FieldRule.TYPE_EMAIL))
        data = self.gen.generate(50)
        for row in data:
            self.assertIn('@', row['email'])

    def test_id_card_length(self):
        self.gen.add_field(FieldRule('id_card', FieldRule.TYPE_ID_CARD))
        data = self.gen.generate(50)
        for row in data:
            self.assertEqual(len(row['id_card']), 18)

    def test_address_not_empty(self):
        self.gen.add_field(FieldRule('addr', FieldRule.TYPE_ADDRESS))
        data = self.gen.generate(10)
        for row in data:
            self.assertTrue(len(row['addr']) > 0)


class TestDataGeneratorAdvanced(unittest.TestCase):
    """高级规则测试"""

    def setUp(self):
        self.gen = DataGenerator()

    def test_list_selection(self):
        values = ['待支付', '已支付', '已取消']
        self.gen.add_field(FieldRule('status', FieldRule.TYPE_LIST, list_values=values))
        data = self.gen.generate(100)
        for row in data:
            self.assertIn(row['status'], values)
        # 100条数据中应该覆盖所有选项
        seen = set(row['status'] for row in data)
        self.assertEqual(seen, set(values))

    def test_auto_increment(self):
        self.gen.add_field(FieldRule('id', FieldRule.TYPE_AUTO_INC, auto_inc_start=100))
        data = self.gen.generate(10)
        ids = [row['id'] for row in data]
        self.assertEqual(ids, list(range(100, 110)))

    def test_datetime_field_relation(self):
        """测试字段关联：end_time 晚于 start_time"""
        from datetime import datetime
        fmt = '%Y-%m-%d %H:%M:%S'
        self.gen.add_field(FieldRule('start_time', FieldRule.TYPE_DATETIME,
                                    datetime_format=fmt))
        self.gen.add_field(FieldRule('end_time', FieldRule.TYPE_DATETIME,
                                    datetime_format=fmt,
                                    related_field='start_time',
                                    related_rule='after',
                                    related_offset_days=1))
        data = self.gen.generate(50)
        for row in data:
            start = datetime.strptime(row['start_time'], fmt)
            end = datetime.strptime(row['end_time'], fmt)
            self.assertGreater(end, start)

    def test_count_clamped(self):
        self.gen.add_field(FieldRule('x', FieldRule.TYPE_INT))
        # 超过1000会被限制
        data = self.gen.generate(2000)
        self.assertEqual(len(data), 1000)
        # 小于1会被调整为1
        data = self.gen.generate(0)
        self.assertEqual(len(data), 1)

    def test_remove_field(self):
        self.gen.add_field(FieldRule('a', FieldRule.TYPE_INT))
        self.gen.add_field(FieldRule('b', FieldRule.TYPE_STRING))
        self.gen.remove_field('a')
        self.assertEqual(len(self.gen.fields), 1)
        self.assertEqual(self.gen.fields[0].field_name, 'b')

    def test_multi_field_generation(self):
        """复合字段一起生成"""
        self.gen.add_field(FieldRule('id', FieldRule.TYPE_AUTO_INC))
        self.gen.add_field(FieldRule('name', FieldRule.TYPE_NAME))
        self.gen.add_field(FieldRule('phone', FieldRule.TYPE_PHONE))
        self.gen.add_field(FieldRule('email', FieldRule.TYPE_EMAIL))
        self.gen.add_field(FieldRule('status', FieldRule.TYPE_LIST,
                                    list_values=['启用', '禁用']))
        data = self.gen.generate(20)
        self.assertEqual(len(data), 20)
        for row in data:
            self.assertIn('id', row)
            self.assertIn('name', row)
            self.assertIn('phone', row)
            self.assertIn('email', row)
            self.assertIn('status', row)


class TestOutputFormatter(unittest.TestCase):
    """输出格式化器测试"""

    def setUp(self):
        self.sample = [
            {'id': 1, 'name': '张三', 'active': True, 'score': 95.5},
            {'id': 2, 'name': "李四'王", 'active': False, 'score': None},
        ]

    def test_json_output(self):
        result = OutputFormatter.to_json(self.sample)
        parsed = json.loads(result)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]['name'], '张三')

    def test_sql_output(self):
        result = OutputFormatter.to_sql(self.sample, 'users')
        self.assertIn('INSERT INTO `users`', result)
        self.assertIn("`id`", result)
        self.assertIn("'张三'", result)
        # 布尔值应该是 0/1
        self.assertIn('1', result)
        self.assertIn('0', result)
        # NULL
        self.assertIn('NULL', result)
        # 单引号转义
        self.assertIn("\\'", result)
        # 两行INSERT
        lines = [l for l in result.split('\n') if l.strip().startswith('INSERT')]
        self.assertEqual(len(lines), 2)

    def test_sql_batch_output(self):
        result = OutputFormatter.to_sql_batch(self.sample, 'users')
        self.assertIn('INSERT INTO `users`', result)
        self.assertIn('VALUES', result)
        # 只有一条 INSERT 语句
        self.assertEqual(result.count('INSERT INTO'), 1)

    def test_empty_data(self):
        self.assertEqual(OutputFormatter.to_sql([]), '')
        self.assertEqual(OutputFormatter.to_sql_batch([]), '')
        self.assertEqual(OutputFormatter.to_json([]), '[]')


class TestPerformance(unittest.TestCase):
    """性能测试"""

    def test_1000_records_performance(self):
        """生成1000条包含多字段的数据，应在2秒内完成"""
        gen = DataGenerator()
        gen.add_field(FieldRule('id', FieldRule.TYPE_AUTO_INC))
        gen.add_field(FieldRule('name', FieldRule.TYPE_NAME))
        gen.add_field(FieldRule('phone', FieldRule.TYPE_PHONE))
        gen.add_field(FieldRule('email', FieldRule.TYPE_EMAIL))
        gen.add_field(FieldRule('id_card', FieldRule.TYPE_ID_CARD))
        gen.add_field(FieldRule('address', FieldRule.TYPE_ADDRESS))
        gen.add_field(FieldRule('age', FieldRule.TYPE_INT, min_val=18, max_val=65))
        gen.add_field(FieldRule('salary', FieldRule.TYPE_FLOAT, min_val=3000, max_val=50000))
        gen.add_field(FieldRule('status', FieldRule.TYPE_LIST,
                                list_values=['在职', '离职', '试用期']))
        gen.add_field(FieldRule('create_time', FieldRule.TYPE_DATETIME))

        start = time.time()
        data = gen.generate(1000)
        elapsed = time.time() - start

        print('\n=== 性能测试结果 ===')
        print('字段数: 10')
        print('生成条数: 1000')
        print('耗时: {:.3f}s'.format(elapsed))
        print('速率: {:.0f} 条/秒'.format(1000 / elapsed))

        self.assertEqual(len(data), 1000)
        self.assertLess(elapsed, 2.0, '生成1000条数据应在2秒内完成')

    def test_json_format_performance(self):
        """JSON格式化1000条数据"""
        gen = DataGenerator()
        gen.add_field(FieldRule('id', FieldRule.TYPE_AUTO_INC))
        gen.add_field(FieldRule('name', FieldRule.TYPE_NAME))
        gen.add_field(FieldRule('phone', FieldRule.TYPE_PHONE))
        gen.add_field(FieldRule('status', FieldRule.TYPE_LIST, list_values=['A', 'B', 'C']))

        data = gen.generate(1000)

        start = time.time()
        result = OutputFormatter.to_json(data)
        elapsed = time.time() - start
        print('\nJSON格式化 1000条: {:.3f}s, 输出大小: {:.1f}KB'.format(
            elapsed, len(result) / 1024))
        self.assertLess(elapsed, 1.0)

    def test_sql_format_performance(self):
        """SQL格式化1000条数据"""
        gen = DataGenerator()
        gen.add_field(FieldRule('id', FieldRule.TYPE_AUTO_INC))
        gen.add_field(FieldRule('name', FieldRule.TYPE_NAME))
        gen.add_field(FieldRule('phone', FieldRule.TYPE_PHONE))
        gen.add_field(FieldRule('status', FieldRule.TYPE_LIST, list_values=['A', 'B', 'C']))

        data = gen.generate(1000)

        start = time.time()
        result = OutputFormatter.to_sql(data, 'test_table')
        elapsed = time.time() - start
        print('\nSQL格式化 1000条: {:.3f}s, 输出大小: {:.1f}KB'.format(
            elapsed, len(result) / 1024))
        self.assertLess(elapsed, 1.0)


if __name__ == '__main__':
    unittest.main(verbosity=2)

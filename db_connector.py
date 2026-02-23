# -*- coding: utf-8 -*-
"""
测试数据智能生成器 - 数据库连接模块
支持 MySQL 和 PostgreSQL 表结构读取
"""

try:
    import pymysql
    HAS_PYMYSQL = True
except ImportError:
    HAS_PYMYSQL = False

try:
    import psycopg2
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False


class DBConnector:
    """数据库连接器，用于读取表结构"""

    # MySQL 列类型到 FieldRule 类型的映射
    MYSQL_TYPE_MAP = {
        'int': '整数 (Integer)',
        'tinyint': '整数 (Integer)',
        'smallint': '整数 (Integer)',
        'mediumint': '整数 (Integer)',
        'bigint': '整数 (Integer)',
        'float': '浮点数 (Float)',
        'double': '浮点数 (Float)',
        'decimal': '浮点数 (Float)',
        'varchar': '字符串 (String)',
        'char': '字符串 (String)',
        'text': '字符串 (String)',
        'longtext': '字符串 (String)',
        'datetime': '当前时间 (DateTime)',
        'timestamp': '当前时间 (DateTime)',
        'date': '当前时间 (DateTime)',
        'tinyint(1)': '布尔值 (Boolean)',
        'boolean': '布尔值 (Boolean)',
        'bool': '布尔值 (Boolean)',
    }

    # 字段名智能推断映射（字段名包含关键词 -> 推荐类型）
    FIELD_NAME_HINTS = {
        'name': '姓名 (Name)',
        'user_name': '姓名 (Name)',
        'username': '姓名 (Name)',
        'real_name': '姓名 (Name)',
        'phone': '手机号 (Phone)',
        'mobile': '手机号 (Phone)',
        'telephone': '手机号 (Phone)',
        'email': '邮箱 (Email)',
        'mail': '邮箱 (Email)',
        'id_card': '身份证号 (ID Card)',
        'id_number': '身份证号 (ID Card)',
        'identity': '身份证号 (ID Card)',
        'address': '地址 (Address)',
        'addr': '地址 (Address)',
        'status': '列表选择 (List)',
    }

    @staticmethod
    def test_mysql_connection(host, port, user, password, database):
        """测试 MySQL 连接"""
        if not HAS_PYMYSQL:
            return False, "未安装 pymysql，请执行: pip install pymysql"
        try:
            conn = pymysql.connect(
                host=host, port=int(port), user=user,
                password=password, database=database,
                charset='utf8mb4', connect_timeout=5
            )
            conn.close()
            return True, "连接成功"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def get_mysql_tables(host, port, user, password, database):
        """获取 MySQL 数据库所有表"""
        if not HAS_PYMYSQL:
            return []
        try:
            conn = pymysql.connect(
                host=host, port=int(port), user=user,
                password=password, database=database,
                charset='utf8mb4', connect_timeout=5
            )
            cursor = conn.cursor()
            cursor.execute("SHOW TABLES")
            tables = [row[0] for row in cursor.fetchall()]
            cursor.close()
            conn.close()
            return tables
        except Exception:
            return []

    @staticmethod
    def get_mysql_columns(host, port, user, password, database, table):
        """
        获取 MySQL 表的列信息
        返回: List[dict] - 每个 dict 包含:
            name, type, nullable, key, default, extra, recommended_type
        """
        if not HAS_PYMYSQL:
            return []
        try:
            conn = pymysql.connect(
                host=host, port=int(port), user=user,
                password=password, database=database,
                charset='utf8mb4', connect_timeout=5
            )
            cursor = conn.cursor()
            cursor.execute("DESCRIBE `{}`".format(table))
            rows = cursor.fetchall()
            cursor.close()
            conn.close()

            columns = []
            for row in rows:
                col_name = row[0]
                col_type_full = row[1].lower()
                nullable = row[2]
                key = row[3]
                default = row[4]
                extra = row[5]

                # 提取基础类型名
                base_type = col_type_full.split('(')[0].strip()

                # 推断推荐类型
                recommended = None
                # 1. 先按字段名推断
                col_lower = col_name.lower()
                for hint_key, hint_type in DBConnector.FIELD_NAME_HINTS.items():
                    if hint_key in col_lower:
                        recommended = hint_type
                        break
                # 2. 自增主键
                if not recommended and 'auto_increment' in (extra or '').lower():
                    recommended = '自增ID (Auto Increment)'
                # 3. 按列类型推断
                if not recommended:
                    # 先检查完整类型（如 tinyint(1)）
                    recommended = DBConnector.MYSQL_TYPE_MAP.get(col_type_full)
                    if not recommended:
                        recommended = DBConnector.MYSQL_TYPE_MAP.get(base_type, '字符串 (String)')

                columns.append({
                    'name': col_name,
                    'type': col_type_full,
                    'nullable': nullable,
                    'key': key,
                    'default': default,
                    'extra': extra,
                    'recommended_type': recommended,
                })
            return columns
        except Exception as e:
            return []

    @staticmethod
    def test_pg_connection(host, port, user, password, database):
        """测试 PostgreSQL 连接"""
        if not HAS_PSYCOPG2:
            return False, "未安装 psycopg2，请执行: pip install psycopg2-binary"
        try:
            conn = psycopg2.connect(
                host=host, port=int(port), user=user,
                password=password, dbname=database,
                connect_timeout=5
            )
            conn.close()
            return True, "连接成功"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def get_pg_tables(host, port, user, password, database):
        """获取 PostgreSQL 数据库所有表"""
        if not HAS_PSYCOPG2:
            return []
        try:
            conn = psycopg2.connect(
                host=host, port=int(port), user=user,
                password=password, dbname=database,
                connect_timeout=5
            )
            cursor = conn.cursor()
            cursor.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema='public' ORDER BY table_name"
            )
            tables = [row[0] for row in cursor.fetchall()]
            cursor.close()
            conn.close()
            return tables
        except Exception:
            return []

    @staticmethod
    def get_pg_columns(host, port, user, password, database, table):
        """获取 PostgreSQL 表的列信息"""
        if not HAS_PSYCOPG2:
            return []
        try:
            conn = psycopg2.connect(
                host=host, port=int(port), user=user,
                password=password, dbname=database,
                connect_timeout=5
            )
            cursor = conn.cursor()
            cursor.execute("""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns
                WHERE table_schema='public' AND table_name=%s
                ORDER BY ordinal_position
            """, (table,))
            rows = cursor.fetchall()
            cursor.close()
            conn.close()

            PG_TYPE_MAP = {
                'integer': '整数 (Integer)',
                'bigint': '整数 (Integer)',
                'smallint': '整数 (Integer)',
                'serial': '自增ID (Auto Increment)',
                'bigserial': '自增ID (Auto Increment)',
                'real': '浮点数 (Float)',
                'double precision': '浮点数 (Float)',
                'numeric': '浮点数 (Float)',
                'character varying': '字符串 (String)',
                'character': '字符串 (String)',
                'text': '字符串 (String)',
                'boolean': '布尔值 (Boolean)',
                'timestamp without time zone': '当前时间 (DateTime)',
                'timestamp with time zone': '当前时间 (DateTime)',
                'date': '当前时间 (DateTime)',
            }

            columns = []
            for row in rows:
                col_name, data_type, nullable, default = row
                recommended = None
                col_lower = col_name.lower()
                for hint_key, hint_type in DBConnector.FIELD_NAME_HINTS.items():
                    if hint_key in col_lower:
                        recommended = hint_type
                        break
                if not recommended and default and 'nextval' in str(default):
                    recommended = '自增ID (Auto Increment)'
                if not recommended:
                    recommended = PG_TYPE_MAP.get(data_type, '字符串 (String)')

                columns.append({
                    'name': col_name,
                    'type': data_type,
                    'nullable': nullable,
                    'key': '',
                    'default': default,
                    'extra': '',
                    'recommended_type': recommended,
                })
            return columns
        except Exception:
            return []

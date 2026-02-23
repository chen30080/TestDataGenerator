# -*- coding: utf-8 -*-
"""
测试数据智能生成器 - 图形界面主程序
使用 Tkinter 构建，支持字段配置、数据预览、多格式输出
"""

import sys
import os
import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext

# 确保本模块可被正确导入
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_generator import FieldRule, DataGenerator, OutputFormatter
from db_connector import DBConnector


# ======================== 样式常量 ========================
COLORS = {
    'bg': '#F5F7FA',
    'sidebar': '#FFFFFF',
    'primary': '#4A90D9',
    'primary_hover': '#357ABD',
    'danger': '#E74C3C',
    'danger_hover': '#C0392B',
    'success': '#27AE60',
    'text': '#2C3E50',
    'text_light': '#7F8C8D',
    'border': '#DCE1E8',
    'card': '#FFFFFF',
    'highlight': '#EBF5FB',
    'input_bg': '#FFFFFF',
}

FONT_FAMILY = 'Microsoft YaHei' if sys.platform == 'win32' else 'PingFang SC'
FONTS = {
    'title': (FONT_FAMILY, 16, 'bold'),
    'subtitle': (FONT_FAMILY, 12, 'bold'),
    'body': (FONT_FAMILY, 11),
    'small': (FONT_FAMILY, 10),
    'code': ('Consolas' if sys.platform == 'win32' else 'Menlo', 11),
}


class FieldConfigDialog(tk.Toplevel):
    """字段配置弹窗"""

    def __init__(self, parent, existing_fields=None, edit_rule=None):
        super().__init__(parent)
        self.result = None
        self.existing_fields = existing_fields or []
        self.edit_rule = edit_rule

        self.title('编辑字段' if edit_rule else '添加字段')
        self.geometry('520x580')
        self.resizable(False, False)
        self.configure(bg=COLORS['bg'])
        self.transient(parent)
        self.grab_set()

        self._build_ui()
        if edit_rule:
            self._load_rule(edit_rule)

        # 居中
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - 520) // 2
        y = parent.winfo_y() + (parent.winfo_height() - 580) // 2
        self.geometry('+{}+{}'.format(max(0, x), max(0, y)))

    def _build_ui(self):
        main = tk.Frame(self, bg=COLORS['bg'], padx=20, pady=15)
        main.pack(fill='both', expand=True)

        # ---- 字段名 ----
        tk.Label(main, text='字段名称:', font=FONTS['body'], bg=COLORS['bg'],
                 fg=COLORS['text']).pack(anchor='w', pady=(0, 4))
        self.entry_name = tk.Entry(main, font=FONTS['body'], relief='solid', bd=1)
        self.entry_name.pack(fill='x', pady=(0, 12))

        # ---- 数据类型 ----
        tk.Label(main, text='数据类型:', font=FONTS['body'], bg=COLORS['bg'],
                 fg=COLORS['text']).pack(anchor='w', pady=(0, 4))
        self.combo_type = ttk.Combobox(main, values=FieldRule.ALL_TYPES,
                                       state='readonly', font=FONTS['body'])
        self.combo_type.pack(fill='x', pady=(0, 12))
        self.combo_type.set(FieldRule.TYPE_STRING)
        self.combo_type.bind('<<ComboboxSelected>>', self._on_type_change)

        # ---- 动态配置区域 ----
        self.config_frame = tk.Frame(main, bg=COLORS['bg'])
        self.config_frame.pack(fill='both', expand=True, pady=(0, 12))

        self._build_config_for_type(FieldRule.TYPE_STRING)

        # ---- 按钮 ----
        btn_frame = tk.Frame(main, bg=COLORS['bg'])
        btn_frame.pack(fill='x', pady=(10, 0))

        btn_cancel = tk.Button(btn_frame, text='取消', font=FONTS['body'],
                               bg=COLORS['border'], fg=COLORS['text'],
                               relief='flat', padx=20, pady=6,
                               command=self.destroy)
        btn_cancel.pack(side='right', padx=(8, 0))

        btn_ok = tk.Button(btn_frame, text='确定', font=FONTS['body'],
                           bg=COLORS['primary'], fg='white',
                           relief='flat', padx=20, pady=6,
                           command=self._on_confirm)
        btn_ok.pack(side='right')

    def _on_type_change(self, event=None):
        dtype = self.combo_type.get()
        self._build_config_for_type(dtype)

    def _build_config_for_type(self, dtype):
        for w in self.config_frame.winfo_children():
            w.destroy()

        f = self.config_frame

        if dtype in (FieldRule.TYPE_INT, FieldRule.TYPE_FLOAT):
            tk.Label(f, text='最小值:', font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(0, 2))
            self._entry_min = tk.Entry(f, font=FONTS['body'], relief='solid', bd=1)
            self._entry_min.insert(0, '0')
            self._entry_min.pack(fill='x', pady=(0, 8))

            tk.Label(f, text='最大值:', font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(0, 2))
            self._entry_max = tk.Entry(f, font=FONTS['body'], relief='solid', bd=1)
            self._entry_max.insert(0, '10000')
            self._entry_max.pack(fill='x', pady=(0, 8))

            if dtype == FieldRule.TYPE_FLOAT:
                tk.Label(f, text='小数位数:', font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(0, 2))
                self._entry_precision = tk.Entry(f, font=FONTS['body'], relief='solid', bd=1)
                self._entry_precision.insert(0, '2')
                self._entry_precision.pack(fill='x', pady=(0, 8))

        elif dtype == FieldRule.TYPE_STRING:
            tk.Label(f, text='字符串长度:', font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(0, 2))
            self._entry_strlen = tk.Entry(f, font=FONTS['body'], relief='solid', bd=1)
            self._entry_strlen.insert(0, '10')
            self._entry_strlen.pack(fill='x', pady=(0, 8))

        elif dtype == FieldRule.TYPE_LIST:
            tk.Label(f, text='值列表 (逗号分隔):', font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(0, 2))
            self._entry_list = tk.Entry(f, font=FONTS['body'], relief='solid', bd=1)
            self._entry_list.insert(0, '待支付,已支付,已取消')
            self._entry_list.pack(fill='x', pady=(0, 8))

        elif dtype == FieldRule.TYPE_AUTO_INC:
            tk.Label(f, text='起始值:', font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(0, 2))
            self._entry_start = tk.Entry(f, font=FONTS['body'], relief='solid', bd=1)
            self._entry_start.insert(0, '1')
            self._entry_start.pack(fill='x', pady=(0, 8))

        elif dtype == FieldRule.TYPE_DATETIME:
            tk.Label(f, text='日期格式:', font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(0, 2))
            self._entry_dtfmt = tk.Entry(f, font=FONTS['body'], relief='solid', bd=1)
            self._entry_dtfmt.insert(0, '%Y-%m-%d %H:%M:%S')
            self._entry_dtfmt.pack(fill='x', pady=(0, 8))

            # 关联字段
            tk.Label(f, text='关联字段 (可选):', font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(8, 2))
            self._combo_related = ttk.Combobox(f, values=['(无)'] + self.existing_fields,
                                               state='readonly', font=FONTS['body'])
            self._combo_related.set('(无)')
            self._combo_related.pack(fill='x', pady=(0, 8))

            tk.Label(f, text='关联规则:', font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(0, 2))
            self._combo_rel_rule = ttk.Combobox(f, values=['after (晚于)', 'before (早于)'],
                                                state='readonly', font=FONTS['body'])
            self._combo_rel_rule.set('after (晚于)')
            self._combo_rel_rule.pack(fill='x', pady=(0, 8))

            tk.Label(f, text='偏移天数:', font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(0, 2))
            self._entry_offset = tk.Entry(f, font=FONTS['body'], relief='solid', bd=1)
            self._entry_offset.insert(0, '1')
            self._entry_offset.pack(fill='x', pady=(0, 8))

    def _load_rule(self, rule):
        """加载已有规则到编辑界面"""
        self.entry_name.insert(0, rule.field_name)
        self.combo_type.set(rule.data_type)
        self._build_config_for_type(rule.data_type)

        dtype = rule.data_type
        if dtype in (FieldRule.TYPE_INT, FieldRule.TYPE_FLOAT):
            self._entry_min.delete(0, 'end')
            self._entry_min.insert(0, str(rule.min_val))
            self._entry_max.delete(0, 'end')
            self._entry_max.insert(0, str(rule.max_val))
            if dtype == FieldRule.TYPE_FLOAT:
                self._entry_precision.delete(0, 'end')
                self._entry_precision.insert(0, str(rule.float_precision))
        elif dtype == FieldRule.TYPE_STRING:
            self._entry_strlen.delete(0, 'end')
            self._entry_strlen.insert(0, str(rule.str_length))
        elif dtype == FieldRule.TYPE_LIST:
            self._entry_list.delete(0, 'end')
            self._entry_list.insert(0, ','.join(rule.list_values))
        elif dtype == FieldRule.TYPE_AUTO_INC:
            self._entry_start.delete(0, 'end')
            self._entry_start.insert(0, str(rule.auto_inc_start))
        elif dtype == FieldRule.TYPE_DATETIME:
            self._entry_dtfmt.delete(0, 'end')
            self._entry_dtfmt.insert(0, rule.datetime_format)
            if rule.related_field:
                self._combo_related.set(rule.related_field)
                rule_display = 'after (晚于)' if rule.related_rule == 'after' else 'before (早于)'
                self._combo_rel_rule.set(rule_display)
                self._entry_offset.delete(0, 'end')
                self._entry_offset.insert(0, str(rule.related_offset_days))

    def _on_confirm(self):
        name = self.entry_name.get().strip()
        if not name:
            messagebox.showwarning('提示', '请输入字段名称', parent=self)
            return

        dtype = self.combo_type.get()
        kwargs = {}

        try:
            if dtype in (FieldRule.TYPE_INT, FieldRule.TYPE_FLOAT):
                kwargs['min_val'] = float(self._entry_min.get())
                kwargs['max_val'] = float(self._entry_max.get())
                if kwargs['min_val'] > kwargs['max_val']:
                    messagebox.showwarning('提示', '最小值不能大于最大值', parent=self)
                    return
                if dtype == FieldRule.TYPE_FLOAT:
                    kwargs['float_precision'] = int(self._entry_precision.get())

            elif dtype == FieldRule.TYPE_STRING:
                kwargs['str_length'] = int(self._entry_strlen.get())
                if kwargs['str_length'] <= 0:
                    messagebox.showwarning('提示', '字符串长度必须大于0', parent=self)
                    return

            elif dtype == FieldRule.TYPE_LIST:
                raw = self._entry_list.get().strip()
                if not raw:
                    messagebox.showwarning('提示', '请输入值列表', parent=self)
                    return
                kwargs['list_values'] = [v.strip() for v in raw.split(',') if v.strip()]

            elif dtype == FieldRule.TYPE_AUTO_INC:
                kwargs['auto_inc_start'] = int(self._entry_start.get())

            elif dtype == FieldRule.TYPE_DATETIME:
                kwargs['datetime_format'] = self._entry_dtfmt.get().strip()
                related = self._combo_related.get()
                if related and related != '(无)':
                    kwargs['related_field'] = related
                    rule_str = self._combo_rel_rule.get()
                    kwargs['related_rule'] = 'after' if 'after' in rule_str else 'before'
                    kwargs['related_offset_days'] = int(self._entry_offset.get())

        except ValueError as e:
            messagebox.showwarning('提示', '参数格式错误: {}'.format(e), parent=self)
            return

        self.result = FieldRule(name, dtype, **kwargs)
        self.destroy()


class DBConfigDialog(tk.Toplevel):
    """数据库连接配置弹窗"""

    def __init__(self, parent):
        super().__init__(parent)
        self.result = None  # List[FieldRule]
        self.table_name = None

        self.title('从数据库导入表结构')
        self.geometry('560x620')
        self.resizable(False, False)
        self.configure(bg=COLORS['bg'])
        self.transient(parent)
        self.grab_set()

        self._build_ui()

        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - 560) // 2
        y = parent.winfo_y() + (parent.winfo_height() - 620) // 2
        self.geometry('+{}+{}'.format(max(0, x), max(0, y)))

    def _build_ui(self):
        main = tk.Frame(self, bg=COLORS['bg'], padx=20, pady=15)
        main.pack(fill='both', expand=True)

        # 数据库类型
        tk.Label(main, text='数据库类型:', font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(0, 2))
        self.combo_dbtype = ttk.Combobox(main, values=['MySQL', 'PostgreSQL'],
                                         state='readonly', font=FONTS['body'])
        self.combo_dbtype.set('MySQL')
        self.combo_dbtype.pack(fill='x', pady=(0, 8))

        # 连接参数
        params = [('主机:', 'host', 'localhost'), ('端口:', 'port', '3306'),
                  ('用户名:', 'user', 'root'), ('密码:', 'password', ''),
                  ('数据库:', 'database', 'test')]

        self._entries = {}
        for label, key, default in params:
            tk.Label(main, text=label, font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(0, 2))
            show = '*' if key == 'password' else ''
            entry = tk.Entry(main, font=FONTS['body'], relief='solid', bd=1, show=show)
            entry.insert(0, default)
            entry.pack(fill='x', pady=(0, 6))
            self._entries[key] = entry

        # 按钮：测试连接 + 加载表
        btn_row = tk.Frame(main, bg=COLORS['bg'])
        btn_row.pack(fill='x', pady=(10, 8))

        tk.Button(btn_row, text='测试连接', font=FONTS['body'],
                  bg=COLORS['success'], fg='white', relief='flat', padx=12, pady=4,
                  command=self._test_connection).pack(side='left')
        tk.Button(btn_row, text='加载表列表', font=FONTS['body'],
                  bg=COLORS['primary'], fg='white', relief='flat', padx=12, pady=4,
                  command=self._load_tables).pack(side='left', padx=(8, 0))

        self.lbl_status = tk.Label(main, text='', font=FONTS['small'], bg=COLORS['bg'],
                                   fg=COLORS['text_light'])
        self.lbl_status.pack(anchor='w')

        # 表选择
        tk.Label(main, text='选择表:', font=FONTS['body'], bg=COLORS['bg']).pack(anchor='w', pady=(8, 2))
        self.combo_table = ttk.Combobox(main, state='readonly', font=FONTS['body'])
        self.combo_table.pack(fill='x', pady=(0, 10))

        # 确认按钮
        btn_frame = tk.Frame(main, bg=COLORS['bg'])
        btn_frame.pack(fill='x', pady=(10, 0))

        tk.Button(btn_frame, text='取消', font=FONTS['body'],
                  bg=COLORS['border'], fg=COLORS['text'], relief='flat', padx=20, pady=6,
                  command=self.destroy).pack(side='right', padx=(8, 0))
        tk.Button(btn_frame, text='导入字段', font=FONTS['body'],
                  bg=COLORS['primary'], fg='white', relief='flat', padx=20, pady=6,
                  command=self._import_columns).pack(side='right')

    def _get_params(self):
        return {k: e.get().strip() for k, e in self._entries.items()}

    def _test_connection(self):
        p = self._get_params()
        db_type = self.combo_dbtype.get()
        if db_type == 'MySQL':
            ok, msg = DBConnector.test_mysql_connection(p['host'], p['port'], p['user'], p['password'], p['database'])
        else:
            ok, msg = DBConnector.test_pg_connection(p['host'], p['port'], p['user'], p['password'], p['database'])
        color = COLORS['success'] if ok else COLORS['danger']
        self.lbl_status.config(text=msg, fg=color)

    def _load_tables(self):
        p = self._get_params()
        db_type = self.combo_dbtype.get()
        if db_type == 'MySQL':
            tables = DBConnector.get_mysql_tables(p['host'], p['port'], p['user'], p['password'], p['database'])
        else:
            tables = DBConnector.get_pg_tables(p['host'], p['port'], p['user'], p['password'], p['database'])

        if tables:
            self.combo_table['values'] = tables
            self.combo_table.set(tables[0])
            self.lbl_status.config(text='找到 {} 张表'.format(len(tables)), fg=COLORS['success'])
        else:
            self.lbl_status.config(text='未找到表或连接失败', fg=COLORS['danger'])

    def _import_columns(self):
        table = self.combo_table.get()
        if not table:
            messagebox.showwarning('提示', '请先选择表', parent=self)
            return

        p = self._get_params()
        db_type = self.combo_dbtype.get()
        if db_type == 'MySQL':
            columns = DBConnector.get_mysql_columns(
                p['host'], p['port'], p['user'], p['password'], p['database'], table)
        else:
            columns = DBConnector.get_pg_columns(
                p['host'], p['port'], p['user'], p['password'], p['database'], table)

        if not columns:
            messagebox.showwarning('提示', '无法读取表结构', parent=self)
            return

        rules = []
        for col in columns:
            kwargs = {}
            rtype = col['recommended_type']
            if rtype == '列表选择 (List)' and 'status' in col['name'].lower():
                kwargs['list_values'] = ['启用', '禁用']
            rules.append(FieldRule(col['name'], rtype, **kwargs))

        self.result = rules
        self.table_name = table
        self.destroy()


class MainApplication(tk.Tk):
    """主应用程序窗口"""

    def __init__(self):
        super().__init__()
        self.title('测试数据智能生成器 v1.0')
        self.geometry('1200x750')
        self.minsize(1000, 600)
        self.configure(bg=COLORS['bg'])

        self.generator = DataGenerator()
        self.generated_data = []

        self._build_menu()
        self._build_ui()
        self._update_field_list()

    def _build_menu(self):
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label='导入配置...', command=self._import_config)
        file_menu.add_command(label='导出配置...', command=self._export_config)
        file_menu.add_separator()
        file_menu.add_command(label='从数据库导入...', command=self._open_db_dialog)
        file_menu.add_separator()
        file_menu.add_command(label='退出', command=self.quit)
        menubar.add_cascade(label='文件', menu=file_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label='关于', command=self._show_about)
        menubar.add_cascade(label='帮助', menu=help_menu)

        self.config(menu=menubar)

    def _build_ui(self):
        # ====== 顶部标题栏 ======
        header = tk.Frame(self, bg=COLORS['primary'], height=56)
        header.pack(fill='x')
        header.pack_propagate(False)

        tk.Label(header, text='  测试数据智能生成器', font=FONTS['title'],
                 bg=COLORS['primary'], fg='white').pack(side='left', padx=10, pady=10)
        tk.Label(header, text='v1.0  |  Test Data Generator', font=FONTS['small'],
                 bg=COLORS['primary'], fg='#B0D4F1').pack(side='left', padx=(0, 10), pady=10)

        # ====== 主体：左侧字段列表 + 右侧预览 ======
        body = tk.Frame(self, bg=COLORS['bg'])
        body.pack(fill='both', expand=True, padx=12, pady=12)

        # ---- 左侧面板 ----
        left = tk.Frame(body, bg=COLORS['card'], width=360, relief='solid', bd=1)
        left.pack(side='left', fill='y', padx=(0, 10))
        left.pack_propagate(False)

        # 左侧标题
        left_header = tk.Frame(left, bg=COLORS['card'])
        left_header.pack(fill='x', padx=12, pady=(12, 6))
        tk.Label(left_header, text='字段配置', font=FONTS['subtitle'],
                 bg=COLORS['card'], fg=COLORS['text']).pack(side='left')

        # 按钮栏
        btn_bar = tk.Frame(left, bg=COLORS['card'])
        btn_bar.pack(fill='x', padx=12, pady=(0, 8))

        self.btn_add = tk.Button(btn_bar, text='+ 添加字段', font=FONTS['small'],
                                 bg=COLORS['primary'], fg='white', relief='flat',
                                 padx=10, pady=4, command=self._add_field)
        self.btn_add.pack(side='left')

        self.btn_edit = tk.Button(btn_bar, text='编辑', font=FONTS['small'],
                                  bg='#F0AD4E', fg='white', relief='flat',
                                  padx=10, pady=4, command=self._edit_field)
        self.btn_edit.pack(side='left', padx=(6, 0))

        self.btn_del = tk.Button(btn_bar, text='删除', font=FONTS['small'],
                                 bg=COLORS['danger'], fg='white', relief='flat',
                                 padx=10, pady=4, command=self._delete_field)
        self.btn_del.pack(side='left', padx=(6, 0))

        self.btn_clear = tk.Button(btn_bar, text='清空', font=FONTS['small'],
                                   bg=COLORS['text_light'], fg='white', relief='flat',
                                   padx=10, pady=4, command=self._clear_fields)
        self.btn_clear.pack(side='left', padx=(6, 0))

        # 字段列表 Treeview
        tree_frame = tk.Frame(left, bg=COLORS['card'])
        tree_frame.pack(fill='both', expand=True, padx=12, pady=(0, 12))

        self.tree = ttk.Treeview(tree_frame, columns=('type', 'detail'), show='headings',
                                 selectmode='browse', height=20)
        self.tree.heading('type', text='字段名')
        self.tree.heading('detail', text='数据类型')
        self.tree.column('type', width=150, anchor='w')
        self.tree.column('detail', width=170, anchor='w')

        scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        # 双击编辑
        self.tree.bind('<Double-1>', lambda e: self._edit_field())

        # ---- 右侧面板 ----
        right = tk.Frame(body, bg=COLORS['bg'])
        right.pack(side='left', fill='both', expand=True)

        # 生成控制栏
        ctrl = tk.Frame(right, bg=COLORS['card'], relief='solid', bd=1)
        ctrl.pack(fill='x', pady=(0, 10))

        ctrl_inner = tk.Frame(ctrl, bg=COLORS['card'])
        ctrl_inner.pack(fill='x', padx=12, pady=10)

        tk.Label(ctrl_inner, text='生成条数:', font=FONTS['body'],
                 bg=COLORS['card'], fg=COLORS['text']).pack(side='left')
        self.spin_count = tk.Spinbox(ctrl_inner, from_=1, to=1000, width=8,
                                     font=FONTS['body'], relief='solid', bd=1)
        self.spin_count.delete(0, 'end')
        self.spin_count.insert(0, '10')
        self.spin_count.pack(side='left', padx=(4, 16))

        tk.Label(ctrl_inner, text='表名:', font=FONTS['body'],
                 bg=COLORS['card'], fg=COLORS['text']).pack(side='left')
        self.entry_table = tk.Entry(ctrl_inner, font=FONTS['body'], relief='solid',
                                    bd=1, width=16)
        self.entry_table.insert(0, 'test_table')
        self.entry_table.pack(side='left', padx=(4, 16))

        tk.Label(ctrl_inner, text='输出格式:', font=FONTS['body'],
                 bg=COLORS['card'], fg=COLORS['text']).pack(side='left')
        self.combo_format = ttk.Combobox(ctrl_inner,
                                         values=['JSON', 'SQL (逐条INSERT)', 'SQL (批量INSERT)'],
                                         state='readonly', font=FONTS['body'], width=16)
        self.combo_format.set('JSON')
        self.combo_format.pack(side='left', padx=(4, 16))

        self.btn_generate = tk.Button(ctrl_inner, text='生成数据', font=FONTS['subtitle'],
                                      bg=COLORS['success'], fg='white', relief='flat',
                                      padx=20, pady=4, command=self._generate_data)
        self.btn_generate.pack(side='right')

        # 数据预览区
        preview_frame = tk.Frame(right, bg=COLORS['card'], relief='solid', bd=1)
        preview_frame.pack(fill='both', expand=True)

        preview_header = tk.Frame(preview_frame, bg=COLORS['card'])
        preview_header.pack(fill='x', padx=12, pady=(10, 4))

        tk.Label(preview_header, text='数据预览', font=FONTS['subtitle'],
                 bg=COLORS['card'], fg=COLORS['text']).pack(side='left')

        self.lbl_info = tk.Label(preview_header, text='', font=FONTS['small'],
                                 bg=COLORS['card'], fg=COLORS['text_light'])
        self.lbl_info.pack(side='left', padx=(12, 0))

        btn_export = tk.Button(preview_header, text='导出到文件', font=FONTS['small'],
                               bg=COLORS['primary'], fg='white', relief='flat',
                               padx=10, pady=2, command=self._export_data)
        btn_export.pack(side='right')

        btn_copy = tk.Button(preview_header, text='复制到剪贴板', font=FONTS['small'],
                             bg='#F0AD4E', fg='white', relief='flat',
                             padx=10, pady=2, command=self._copy_to_clipboard)
        btn_copy.pack(side='right', padx=(0, 6))

        self.text_preview = scrolledtext.ScrolledText(preview_frame, font=FONTS['code'],
                                                      bg='#FAFBFC', fg=COLORS['text'],
                                                      relief='flat', wrap='none',
                                                      padx=10, pady=8)
        self.text_preview.pack(fill='both', expand=True, padx=8, pady=(0, 8))

        # 底部状态栏
        self.status_bar = tk.Label(self, text='就绪  |  字段: 0  |  数据: 0 条',
                                   font=FONTS['small'], bg=COLORS['border'],
                                   fg=COLORS['text_light'], anchor='w', padx=12)
        self.status_bar.pack(fill='x', side='bottom')

    # ======================== 字段操作 ========================

    def _get_existing_field_names(self):
        return [f.field_name for f in self.generator.fields]

    def _update_field_list(self):
        self.tree.delete(*self.tree.get_children())
        for rule in self.generator.fields:
            detail = rule.data_type
            if rule.data_type == FieldRule.TYPE_LIST:
                detail += '  [{}]'.format(', '.join(rule.list_values[:3]))
            elif rule.data_type == FieldRule.TYPE_DATETIME and rule.related_field:
                rel = '晚于' if rule.related_rule == 'after' else '早于'
                detail += '  ({}{}{}天)'.format(rel, rule.related_field, rule.related_offset_days)
            self.tree.insert('', 'end', values=(rule.field_name, detail))

        count = len(self.generator.fields)
        self.status_bar.config(
            text='就绪  |  字段: {}  |  数据: {} 条'.format(count, len(self.generated_data)))

    def _add_field(self):
        dlg = FieldConfigDialog(self, self._get_existing_field_names())
        self.wait_window(dlg)
        if dlg.result:
            # 检查重名
            if dlg.result.field_name in self._get_existing_field_names():
                messagebox.showwarning('提示', '字段名 "{}" 已存在'.format(dlg.result.field_name))
                return
            self.generator.add_field(dlg.result)
            self._update_field_list()

    def _edit_field(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo('提示', '请先选择一个字段')
            return
        idx = self.tree.index(sel[0])
        rule = self.generator.fields[idx]
        others = [f.field_name for f in self.generator.fields if f.field_name != rule.field_name]
        dlg = FieldConfigDialog(self, others, edit_rule=rule)
        self.wait_window(dlg)
        if dlg.result:
            self.generator.fields[idx] = dlg.result
            self._update_field_list()

    def _delete_field(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo('提示', '请先选择一个字段')
            return
        idx = self.tree.index(sel[0])
        name = self.generator.fields[idx].field_name
        if messagebox.askyesno('确认', '是否删除字段 "{}"？'.format(name)):
            del self.generator.fields[idx]
            self._update_field_list()

    def _clear_fields(self):
        if self.generator.fields and messagebox.askyesno('确认', '是否清空所有字段？'):
            self.generator.clear_fields()
            self._update_field_list()

    # ======================== 数据生成 ========================

    def _generate_data(self):
        if not self.generator.fields:
            messagebox.showwarning('提示', '请先添加至少一个字段')
            return

        try:
            count = int(self.spin_count.get())
        except ValueError:
            messagebox.showwarning('提示', '请输入有效的生成条数')
            return

        import time as _time
        t0 = _time.time()
        self.generated_data = self.generator.generate(count)
        elapsed = _time.time() - t0

        fmt = self.combo_format.get()
        table_name = self.entry_table.get().strip() or 'test_table'

        if fmt == 'JSON':
            output = OutputFormatter.to_json(self.generated_data)
        elif fmt == 'SQL (逐条INSERT)':
            output = OutputFormatter.to_sql(self.generated_data, table_name)
        else:
            output = OutputFormatter.to_sql_batch(self.generated_data, table_name)

        self.text_preview.delete('1.0', 'end')
        self.text_preview.insert('1.0', output)

        self.lbl_info.config(text='已生成 {} 条数据  |  耗时 {:.3f}s'.format(
            len(self.generated_data), elapsed))
        self.status_bar.config(
            text='就绪  |  字段: {}  |  数据: {} 条  |  耗时: {:.3f}s'.format(
                len(self.generator.fields), len(self.generated_data), elapsed))

    # ======================== 导入/导出 ========================

    def _export_data(self):
        content = self.text_preview.get('1.0', 'end').strip()
        if not content:
            messagebox.showinfo('提示', '没有可导出的数据')
            return

        fmt = self.combo_format.get()
        if 'JSON' in fmt:
            ext = '.json'
            ftype = [('JSON文件', '*.json'), ('所有文件', '*.*')]
        else:
            ext = '.sql'
            ftype = [('SQL文件', '*.sql'), ('所有文件', '*.*')]

        path = filedialog.asksaveasfilename(defaultextension=ext, filetypes=ftype,
                                            title='导出数据')
        if path:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            messagebox.showinfo('成功', '数据已导出到:\n{}'.format(path))

    def _copy_to_clipboard(self):
        content = self.text_preview.get('1.0', 'end').strip()
        if not content:
            messagebox.showinfo('提示', '没有可复制的内容')
            return
        self.clipboard_clear()
        self.clipboard_append(content)
        self.lbl_info.config(text='已复制到剪贴板！')

    def _import_config(self):
        path = filedialog.askopenfilename(
            filetypes=[('JSON配置', '*.json'), ('所有文件', '*.*')],
            title='导入字段配置')
        if not path:
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.generator.clear_fields()
            for d in data:
                self.generator.add_field(FieldRule.from_dict(d))
            self._update_field_list()
            messagebox.showinfo('成功', '已导入 {} 个字段配置'.format(len(data)))
        except Exception as e:
            messagebox.showerror('导入失败', str(e))

    def _export_config(self):
        if not self.generator.fields:
            messagebox.showinfo('提示', '没有可导出的配置')
            return
        path = filedialog.asksaveasfilename(
            defaultextension='.json',
            filetypes=[('JSON配置', '*.json'), ('所有文件', '*.*')],
            title='导出字段配置')
        if path:
            data = [f.to_dict() for f in self.generator.fields]
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            messagebox.showinfo('成功', '配置已导出')

    def _open_db_dialog(self):
        dlg = DBConfigDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            self.generator.clear_fields()
            for rule in dlg.result:
                self.generator.add_field(rule)
            if dlg.table_name:
                self.entry_table.delete(0, 'end')
                self.entry_table.insert(0, dlg.table_name)
            self._update_field_list()
            messagebox.showinfo('成功', '已从数据库导入 {} 个字段'.format(len(dlg.result)))

    def _show_about(self):
        messagebox.showinfo('关于',
                            '测试数据智能生成器 v1.0\n\n'
                            '功能特性:\n'
                            '• 可视化字段配置\n'
                            '• 智能数据类型 (姓名/手机/邮箱/身份证/地址)\n'
                            '• 列表选择 & 字段关联\n'
                            '• 批量生成 1~1000 条\n'
                            '• SQL / JSON 输出\n'
                            '• 数据库表结构导入\n\n'
                            '技术栈: Python + Tkinter + Faker')


def main():
    app = MainApplication()
    app.mainloop()


if __name__ == '__main__':
    main()

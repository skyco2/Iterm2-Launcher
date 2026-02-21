#!/usr/bin/env python3
"""
iTerm2 项目启动脚本

功能：
1. 选择根目录（AppleScript 文件选择对话框）
2. 自动扫描一级子目录
3. 统一配置窗口：选择目录、设置布局
4. 启动 iTerm2 实例
"""

import asyncio
import os
import sys
import subprocess
import json
from typing import List, Optional, Tuple, Dict
from dataclasses import dataclass, field
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

try:
    import iterm2
except ImportError:
    print("错误: 未安装 iterm2 模块")
    print("请运行: pip install iterm2")
    sys.exit(1)


# ============ 常量定义 ============

MAX_TABS = 12
MIN_TABS = 1

# 配置文件路径
CONFIG_DIR = os.path.expanduser("~/.iterm2-launcher")
CONFIG_FILE = os.path.join(CONFIG_DIR, "saved_configs.json")

# 颜色主题预设（用于区分不同目录）
COLOR_THEMES = {
    'blue': {'border': '#007ACC', 'bg': '#1E1E1E', 'accent': '#4EC9B0'},
    'green': {'border': '#4CAF50', 'bg': '#1B2E1B', 'accent': '#8BC34A'},
    'orange': {'border': '#FF9800', 'bg': '#2A2118', 'accent': '#FFB74D'},
    'purple': {'border': '#9C27B0', 'bg': '#2A1A2E', 'accent': '#CE93D8'},
    'red': {'border': '#F44336', 'bg': '#2E1A1A', 'accent': '#EF9A9A'},
    'cyan': {'border': '#00BCD4', 'bg': '#1A2E2E', 'accent': '#80DEEA'},
    'pink': {'border': '#E91E63', 'bg': '#2E1A24', 'accent': '#F48FB1'},
    'yellow': {'border': '#FFEB3B', 'bg': '#2E2A1A', 'accent': '#FFF176'},
}

# 默认颜色循环（用于自动分配颜色）
DEFAULT_COLOR_ORDER = ['blue', 'green', 'orange', 'purple', 'cyan', 'red', 'pink', 'yellow']


# ============ 数据类 ============

@dataclass
class TabConfig:
    """标签页配置"""
    name: str
    directory: str
    command: Optional[str] = None
    color_theme: str = 'blue'  # 颜色主题


@dataclass
class LayoutConfig:
    """布局配置"""
    selected_dirs: List[str]
    rows: int
    cols: int
    layout_type: int  # 1=水平 2=垂直 3=网格 4=不规则
    position_map: dict = None  # {(row, col): dir_name}
    row_config: List[int] = None  # 不规则布局：每行的列数 [2, 3] 表示第一行2列，第二行3列
    direction: str = "vertical"  # 不规则布局方向: vertical=上下, horizontal=左右 位置映射
    color_map: Dict[str, str] = None  # {dir_name: color_theme} 颜色映射


@dataclass
class SavedConfig:
    """保存的配置"""
    name: str
    root_path: str
    layout_type: int
    rows: int
    cols: int
    row_config: List[int] = None
    direction: str = "vertical"
    position_map: dict = None
    color_map: Dict[str, str] = None


# ============ 统一配置窗口 ============

def is_dark_mode() -> bool:
    """检测系统是否为深色模式"""
    try:
        result = subprocess.run(
            ['defaults', 'read', '-g', 'AppleInterfaceStyle'],
            capture_output=True, text=True
        )
        return result.returncode == 0 and 'Dark' in result.stdout
    except:
        return False


class ConfigWindow:
    """统一配置窗口"""
    
    def __init__(self, root_path: str = None, subdirs: List[str] = None):
        self.root_path = root_path
        self.subdirs = subdirs or []
        self.result: Optional[LayoutConfig] = None
        self.position_map: dict = {}  # {(row, col): dir_name}
        self.grid_labels: dict = {}  # {(row, col): label}
        self.grid_frames: dict = {}  # {(row, col): terminal_frame} - 用于颜色更新
        self.available_dirs: List[str] = list(subdirs) if subdirs else []  # 未分配的目录
        self.color_map: Dict[str, str] = {}  # {dir_name: color_theme} 颜色映射
        
        # 拖拽状态
        self.dragging = False
        self.drag_dir = None
        self.drag_source_cell = None
        self.drag_window = None
        
        # 创建主窗口
        self.root = tk.Tk()
        self.root.title(f"iTerm2 Launcher")
        
        # 检测系统外观模式并设置对应配色
        self._dark_mode = is_dark_mode()
        
        if self._dark_mode:
            # macOS Tahoe 深色模式
            self.colors = {
                'bg': '#1C1C1E',           # 深色背景
                'card_bg': '#2C2C2E',       # 卡片深灰
                'sidebar_bg': '#28282A',    # 侧边栏
                'accent': '#0A84FF',        # 系统蓝（深色模式）
                'accent_hover': '#409CFF',  # 悬停蓝
                'text': '#FFFFFF',          # 主文字白色
                'text_secondary': '#98989D', # 次要文字
                'border': '#3A3A3C',        # 边框
                'success': '#30D158',       # 成功绿
                'warning': '#FF9F0A',       # 警告橙
                'danger': '#FF453A',        # 危险红
                'button_bg': '#3A3A3C',     # 按钮背景
                'button_secondary_bg': '#2C2C2E', # 次要按钮背景
            }
        else:
            # macOS Tahoe 浅色模式
            self.colors = {
                'bg': '#F5F5F7',           # 浅灰背景
                'card_bg': '#FFFFFF',       # 卡片白色
                'sidebar_bg': '#FAFAFA',    # 侧边栏
                'accent': '#007AFF',        # 系统蓝
                'accent_hover': '#0056CC',  # 悬停蓝
                'text': '#1D1D1F',          # 主文字
                'text_secondary': '#86868B', # 次要文字
                'border': '#E5E5E7',        # 边框
                'success': '#34C759',       # 成功绿
                'warning': '#FF9500',       # 警告橙
                'danger': '#FF3B30',        # 危险红
                'button_bg': '#FFFFFF',     # 按钮背景
                'button_secondary_bg': '#F0F0F0', # 次要按钮背景
            }
        
        # 设置窗口背景
        self.root.configure(bg=self.colors['bg'])
        
        # 配置 ttk 样式 - macOS 原生按钮
        self._setup_ttk_styles()
        
        # 窗口大小
        width = 900
        height = 680
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
        self.root.resizable(False, False)
        
        self._create_widgets()
    
    def _setup_ttk_styles(self):
        """配置 ttk 样式"""
        self.ttk_style = ttk.Style()
        try:
            self.ttk_style.theme_use('aqua')
        except:
            pass
    
    def _create_rounded_button(self, parent, text, command, bg, fg='white', active_bg=None, width=None):
        """创建圆角按钮"""
        if active_bg is None:
            # 计算悬停颜色
            r = int(bg[1:3], 16)
            g = int(bg[3:5], 16)
            b = int(bg[5:7], 16)
            active_bg = f'#{min(r+20, 255):02x}{min(g+20, 255):02x}{min(b+20, 255):02x}'
        
        # 计算按钮尺寸
        font = ('SF Pro Text', 11)
        # 估算文字宽度
        char_width = 8
        text_width = len(text) * char_width + 32
        btn_width = width if width else text_width
        btn_height = 32
        radius = 16  # 圆角半径（更大）
        
        # 创建 Frame 作为按钮容器
        btn_frame = tk.Frame(parent, bg=parent.cget('bg'), cursor='hand2')
        
        # 创建 Canvas 绘制圆角背景
        canvas = tk.Canvas(
            btn_frame,
            width=btn_width,
            height=btn_height,
            bg=parent.cget('bg'),
            highlightthickness=0,
            cursor='hand2'
        )
        canvas.pack()
        
        # 绘制圆角矩形
        def draw_rounded_rect(color):
            canvas.delete('all')
            # 使用多边形近似圆角
            points = [
                radius, 0,
                btn_width - radius, 0,
                btn_width, 0,
                btn_width, radius,
                btn_width, btn_height - radius,
                btn_width, btn_height,
                btn_width - radius, btn_height,
                radius, btn_height,
                0, btn_height,
                0, btn_height - radius,
                0, radius,
                0, 0,
                radius, 0
            ]
            canvas.create_polygon(points, fill=color, smooth=True, tags='bg')
            # 绘制文字
            canvas.create_text(
                btn_width // 2,
                btn_height // 2,
                text=text,
                font=font,
                fill=fg,
                tags='text'
            )
        
        draw_rounded_rect(bg)
        
        # 绑定事件
        def on_enter(e):
            draw_rounded_rect(active_bg)
        
        def on_leave(e):
            draw_rounded_rect(bg)
        
        def on_click(e):
            command()
        
        canvas.bind('<Enter>', on_enter)
        canvas.bind('<Leave>', on_leave)
        canvas.bind('<Button-1>', on_click)
        
        # 存储方法供外部更新颜色
        btn_frame.set_bg = lambda color: draw_rounded_rect(color)
        btn_frame.get_bg = lambda: bg
        
        return btn_frame
    
    def _create_rounded_frame(self, parent, bg=None, **kwargs):
        """创建圆角框架效果（模拟）"""
        frame = tk.Frame(parent, bg=bg or self.colors['card_bg'], **kwargs)
        return frame
    
    def _create_button(self, parent, text, command, style='default', **kwargs):
        """创建按钮 - macOS 风格圆弧按钮"""
        # 获取父容器背景色
        parent_bg = kwargs.pop('highlightbackground', self.colors['bg'])
        
        # 根据样式设置颜色
        if style == 'primary':
            bg = self.colors['accent']
            fg = 'white'
            active_bg = self.colors['accent_hover']
        elif style == 'secondary':
            bg = self.colors['button_secondary_bg']
            fg = self.colors['text']
            active_bg = self.colors['border']
        elif style == 'accent':
            bg = self.colors['button_bg']
            fg = self.colors['accent']
            active_bg = self.colors['border']
        elif style == 'warning':
            bg = self.colors['warning']
            fg = 'white'
            active_bg = '#E68A00'
        else:
            bg = self.colors['button_bg']
            fg = self.colors['text']
            active_bg = self.colors['border']
        
        # 允许自定义颜色覆盖
        custom_bg = kwargs.pop('bg', bg)
        custom_fg = kwargs.pop('fg', fg)
        custom_active = kwargs.pop('activebackground', active_bg)
        
        # 使用圆角按钮
        btn = self._create_rounded_button(
            parent,
            text,
            command,
            bg=custom_bg,
            fg=custom_fg,
            active_bg=custom_active
        )
        
        return btn
    
    def _create_widgets(self):
        """创建界面组件 - macOS Tahoe 风格"""
        
        # ========== 顶部标题栏 ==========
        header = tk.Frame(self.root, bg=self.colors['bg'], pady=20)
        header.pack(fill=tk.X, padx=24)
        
        # 标题
        title_frame = tk.Frame(header, bg=self.colors['bg'])
        title_frame.pack(fill=tk.X)
        
        tk.Label(
            title_frame,
            text="iTerm2 Launcher",
            font=('SF Pro Display', 24, 'bold'),
            bg=self.colors['bg'],
            fg=self.colors['text']
        ).pack(side=tk.LEFT)
        
        # 右侧：路径和选择按钮
        right_frame = tk.Frame(title_frame, bg=self.colors['bg'])
        right_frame.pack(side=tk.RIGHT)
        
        # 选择主目录按钮
        self.select_dir_btn = ttk.Button(
            right_frame,
            text="📁 选择主目录",
            command=self._select_root_directory,
            width=14
        )
        self.select_dir_btn.pack(side=tk.RIGHT)
        
        # 项目路径标签
        self.path_label = tk.Label(
            right_frame,
            text=f"📁 {self.root_path}" if self.root_path else "尚未选择主目录",
            font=('SF Pro Text', 11),
            bg=self.colors['bg'],
            fg=self.colors['text_secondary'] if self.root_path else self.colors['warning']
        )
        self.path_label.pack(side=tk.RIGHT, padx=(0, 12))
        
        # ========== 布局设置区域 ==========
        settings_card = self._create_rounded_frame(self.root, bg=self.colors['card_bg'])
        settings_card.pack(fill=tk.X, padx=24, pady=(0, 16))
        
        # 内边距
        settings_inner = tk.Frame(settings_card, bg=self.colors['card_bg'], padx=20, pady=16)
        settings_inner.pack(fill=tk.X)
        
        # 布局类型选择 - 使用分段控件样式
        layout_row = tk.Frame(settings_inner, bg=self.colors['card_bg'])
        layout_row.pack(fill=tk.X, pady=(0, 12))
        
        tk.Label(
            layout_row,
            text="布局",
            font=('SF Pro Text', 13, 'bold'),
            bg=self.colors['card_bg'],
            fg=self.colors['text']
        ).pack(side=tk.LEFT)
        
        # 分段控件样式的布局选择
        self.layout_type = tk.StringVar(value="grid")
        
        segment_frame = tk.Frame(layout_row, bg=self.colors['card_bg'])
        segment_frame.pack(side=tk.RIGHT)
        
        # 分段控件样式的布局选择 - 使用圆角按钮
        self.layout_buttons = {}  # 存储按钮引用
        
        # 布局按钮颜色配置 - 简化为蓝色系
        self.layout_colors = {
            'grid': self.colors['accent'],       # 蓝色
            'horizontal': self.colors['accent'], # 蓝色
            'vertical': self.colors['accent'],   # 蓝色
            'custom': self.colors['accent']      # 蓝色
        }
        
        layouts = [
            ("网格", "grid"),
            ("水平", "horizontal"),
            ("垂直", "vertical"),
            ("不规则", "custom")
        ]
        
        for text, value in layouts:
            color = self.layout_colors[value]
            # 计算悬停颜色
            r = int(color[1:3], 16)
            g = int(color[3:5], 16)
            b = int(color[5:7], 16)
            hover_color = f'#{min(r+20, 255):02x}{min(g+20, 255):02x}{min(b+20, 255):02x}'
            
            # 使用圆角按钮
            btn = self._create_rounded_button(
                segment_frame,
                text,
                lambda v=value: self._select_layout(v),
                bg=color,
                fg='white',
                active_bg=hover_color,
                width=70  # 统一宽度
            )
            btn.pack(side=tk.LEFT, padx=4)
            self.layout_buttons[value] = btn
        
        # 初始化选中状态
        self._update_layout_button_style()
        
        # 行列设置行
        self.size_row = tk.Frame(settings_inner, bg=self.colors['card_bg'])
        self.size_row.pack(fill=tk.X)
        
        tk.Label(
            self.size_row,
            text="尺寸",
            font=('SF Pro Text', 13, 'bold'),
            bg=self.colors['card_bg'],
            fg=self.colors['text']
        ).pack(side=tk.LEFT)
        
        size_inputs = tk.Frame(self.size_row, bg=self.colors['card_bg'])
        size_inputs.pack(side=tk.RIGHT)
        
        # 行数 - 使用 trace 自动刷新
        tk.Label(size_inputs, text="行", font=('SF Pro Text', 11), bg=self.colors['card_bg'], fg=self.colors['text_secondary']).pack(side=tk.LEFT, padx=(0, 4))
        self.rows_var = tk.StringVar(value="2")
        self.rows_var.trace_add('write', lambda *args: self._auto_refresh_grid())
        rows_entry = tk.Entry(size_inputs, textvariable=self.rows_var, width=4, font=('SF Pro Text', 12), justify='center', relief='flat', bg=self.colors['button_bg'], fg=self.colors['text'], insertbackground=self.colors['text'])
        rows_entry.pack(side=tk.LEFT, padx=(0, 16))
        
        # 列数 - 使用 trace 自动刷新
        tk.Label(size_inputs, text="列", font=('SF Pro Text', 11), bg=self.colors['card_bg'], fg=self.colors['text_secondary']).pack(side=tk.LEFT, padx=(0, 4))
        self.cols_var = tk.StringVar(value="3")
        self.cols_var.trace_add('write', lambda *args: self._auto_refresh_grid())
        cols_entry = tk.Entry(size_inputs, textvariable=self.cols_var, width=4, font=('SF Pro Text', 12), justify='center', relief='flat', bg=self.colors['button_bg'], fg=self.colors['text'], insertbackground=self.colors['text'])
        cols_entry.pack(side=tk.LEFT)
        
        # 不规则布局配置（默认隐藏）
        self.custom_frame = tk.Frame(settings_inner, bg=self.colors['card_bg'])
        
        custom_row = tk.Frame(self.custom_frame, bg=self.colors['card_bg'])
        custom_row.pack(fill=tk.X, pady=(12, 0))
        
        tk.Label(
            custom_row,
            text="配置",
            font=('SF Pro Text', 13, 'bold'),
            bg=self.colors['card_bg'],
            fg=self.colors['text']
        ).pack(side=tk.LEFT)
        
        custom_inputs = tk.Frame(custom_row, bg=self.colors['card_bg'])
        custom_inputs.pack(side=tk.RIGHT)
        
        # 自定义配置 - 使用 trace 自动刷新
        self.custom_config_var = tk.StringVar(value="2, 3")
        self.custom_config_var.trace_add('write', lambda *args: self._auto_refresh_grid())
        tk.Label(custom_inputs, text="每行列数", font=('SF Pro Text', 11), bg=self.colors['card_bg'], fg=self.colors['text_secondary']).pack(side=tk.LEFT, padx=(0, 4))
        custom_entry = tk.Entry(custom_inputs, textvariable=self.custom_config_var, width=10, font=('SF Pro Text', 12), relief='flat', bg=self.colors['button_bg'], fg=self.colors['text'], insertbackground=self.colors['text'])
        custom_entry.pack(side=tk.LEFT, padx=(0, 12))
        
        self.custom_direction = tk.StringVar(value="vertical")
        self.custom_direction.trace_add('write', lambda *args: self._auto_refresh_grid())
        tk.Label(custom_inputs, text="方向", font=('SF Pro Text', 11), bg=self.colors['card_bg'], fg=self.colors['text_secondary']).pack(side=tk.LEFT, padx=(0, 4))
        tk.Radiobutton(custom_inputs, text="↕", variable=self.custom_direction, value="vertical", font=('SF Pro Text', 12), bg=self.colors['card_bg'], fg=self.colors['text'], selectcolor=self.colors['accent']).pack(side=tk.LEFT)
        tk.Radiobutton(custom_inputs, text="↔", variable=self.custom_direction, value="horizontal", font=('SF Pro Text', 12), bg=self.colors['card_bg'], fg=self.colors['text'], selectcolor=self.colors['accent']).pack(side=tk.LEFT)
        
        # ========== 提示信息 ==========
        self.hint_label = tk.Label(
            self.root,
            text="💡 拖拽左侧目录到右侧网格，或点击「自动填充」按钮",
            font=('SF Pro Text', 12),
            bg=self.colors['bg'],
            fg=self.colors['accent']
        )
        self.hint_label.pack(pady=8)
        
        # ========== 主内容区域 ==========
        main_frame = tk.Frame(self.root, bg=self.colors['bg'])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0, 16))
        
        # === 左侧：目录列表 ===
        left_card = self._create_rounded_frame(main_frame, bg=self.colors['sidebar_bg'])
        left_card.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))
        
        left_header = tk.Frame(left_card, bg=self.colors['sidebar_bg'], padx=16, pady=12)
        left_header.pack(fill=tk.X)
        
        tk.Label(
            left_header,
            text="可用目录",
            font=('SF Pro Text', 13, 'bold'),
            bg=self.colors['sidebar_bg'],
            fg=self.colors['text']
        ).pack(side=tk.LEFT)
        
        self.dir_count_label = tk.Label(
            left_header,
            text=f"{len(self.available_dirs)}",
            font=('SF Pro Text', 12),
            bg=self.colors['accent'],
            fg='white',
            padx=8,
            pady=2
        )
        self.dir_count_label.pack(side=tk.RIGHT)
        
        # 目录列表容器
        self.dir_list_frame = tk.Frame(left_card, bg=self.colors['sidebar_bg'], padx=8, pady=8)
        self.dir_list_frame.pack(fill=tk.BOTH, expand=True)
        
        self.dir_labels = {}
        self._rebuild_dir_list()
        
        # 自动填充按钮（放在目录列表下方）
        auto_fill_frame = tk.Frame(left_card, bg=self.colors['sidebar_bg'], padx=8, pady=8)
        auto_fill_frame.pack(fill=tk.X)
        
        auto_btn = self._create_button(auto_fill_frame, "⚡ 自动填充", self._auto_assign_dirs, style='warning')
        auto_btn.pack(fill=tk.X)
        
        # === 右侧：网格预览 ===
        right_card = self._create_rounded_frame(main_frame, bg=self.colors['card_bg'])
        right_card.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        right_header = tk.Frame(right_card, bg=self.colors['card_bg'], padx=16, pady=12)
        right_header.pack(fill=tk.X)
        
        tk.Label(
            right_header,
            text="布局预览",
            font=('SF Pro Text', 13, 'bold'),
            bg=self.colors['card_bg'],
            fg=self.colors['text']
        ).pack(side=tk.LEFT)
        
        # 预览容器 - 根据模式选择背景色（使用对比度更高的颜色）
        preview_bg = '#0A0A0A' if self._dark_mode else '#E0E0E0'
        self.terminal_preview = tk.Frame(right_card, bg=preview_bg, padx=8, pady=8)
        self.terminal_preview.pack(fill=tk.BOTH, expand=True)
        
        self.grid_container = tk.Frame(self.terminal_preview, bg=preview_bg)
        self.grid_container.pack(fill=tk.BOTH, expand=True, padx=3, pady=3)
        
        # ========== 底部操作栏 ==========
        bottom_frame = tk.Frame(self.root, bg=self.colors['bg'], padx=24, pady=16)
        bottom_frame.pack(fill=tk.X)
        
        # 左侧：状态信息
        status_frame = tk.Frame(bottom_frame, bg=self.colors['bg'])
        status_frame.pack(side=tk.LEFT)
        
        self.assigned_label = tk.Label(
            status_frame,
            text="已分配 0 个目录",
            font=('SF Pro Text', 12),
            bg=self.colors['bg'],
            fg=self.colors['success']
        )
        self.assigned_label.pack(side=tk.LEFT)
        
        # 配置按钮
        config_btn_frame = tk.Frame(bottom_frame, bg=self.colors['bg'])
        config_btn_frame.pack(side=tk.LEFT, padx=24)
        
        save_btn = self._create_button(config_btn_frame, "保存配置", self._save_config_dialog, style='accent')
        save_btn.pack(side=tk.LEFT, padx=4)
        
        load_btn = self._create_button(config_btn_frame, "加载配置", self._load_config_dialog, style='accent')
        load_btn.pack(side=tk.LEFT, padx=4)
        
        # 右侧：主要操作按钮
        action_frame = tk.Frame(bottom_frame, bg=self.colors['bg'])
        action_frame.pack(side=tk.RIGHT)
        
        # 清空按钮
        clear_btn = self._create_button(action_frame, "清空", self._clear_grid, style='secondary')
        clear_btn.pack(side=tk.RIGHT, padx=4)
        
        # 启动按钮
        launch_btn = self._create_button(action_frame, "启动 iTerm2", self._confirm, style='primary')
        launch_btn.pack(side=tk.RIGHT, padx=4)
        
        # 取消按钮
        cancel_btn = self._create_button(action_frame, "取消", self._cancel, style='secondary')
        cancel_btn.pack(side=tk.RIGHT, padx=4)
        
        # 颜色提示
        color_hint = tk.Label(
            bottom_frame,
            text="💡 右键点击可更改颜色",
            font=('SF Pro Text', 10),
            bg=self.colors['bg'],
            fg=self.colors['text_secondary']
        )
        color_hint.pack(side=tk.RIGHT, padx=(0, 16))
        
        # 初始化网格
        self.root.after(100, self._create_grid)
    
    def _rebuild_dir_list(self):
        """重建目录列表 - macOS 文件夹风格"""
        # 清除旧的
        for widget in self.dir_list_frame.winfo_children():
            widget.destroy()
        self.dir_labels = {}
        
        # 创建新的
        if not self.available_dirs:
            empty_label = tk.Label(
                self.dir_list_frame,
                text="✓ 所有目录已分配",
                font=('SF Pro Text', 11),
                bg=self.colors['sidebar_bg'],
                fg=self.colors['success']
            )
            empty_label.pack(pady=20)
            return
        
        # macOS 文件夹颜色
        folder_color = '#54AEFF' if self._dark_mode else '#007AFF'  # 蓝色文件夹
        hover_bg = '#3A3A3C' if self._dark_mode else '#F0F0F0'
        
        for subdir in self.available_dirs:
            # macOS 风格文件夹行
            folder_row = tk.Frame(
                self.dir_list_frame,
                bg=self.colors['sidebar_bg'],
                padx=8,
                pady=6
            )
            folder_row.pack(fill=tk.X, pady=2)
            
            # 文件夹图标（使用 Canvas 绘制 macOS 风格文件夹）
            icon_canvas = tk.Canvas(
                folder_row,
                width=24,
                height=20,
                bg=self.colors['sidebar_bg'],
                highlightthickness=0
            )
            icon_canvas.pack(side=tk.LEFT, padx=(0, 8))
            
            # 绘制 macOS 风格文件夹图标
            # 文件夹主体（圆角矩形）
            icon_canvas.create_polygon(
                2, 6,    # 左上
                10, 6,   # 文件夹标签右
                12, 4,   # 文件夹标签右上
                12, 4,   # 文件夹标签右上角
                14, 4,   # 文件夹标签右
                22, 4,   # 右上
                22, 16,  # 右下
                2, 16,   # 左下
                fill=folder_color,
                outline='#4080CC' if self._dark_mode else '#0055AA',
                smooth=True
            )
            # 文件夹标签
            icon_canvas.create_polygon(
                2, 6,
                8, 6,
                10, 4,
                12, 4,
                10, 6,
                2, 6,
                fill=folder_color,
                outline='#4080CC' if self._dark_mode else '#0055AA'
            )
            
            # 文件夹名称
            label = tk.Label(
                folder_row,
                text=subdir,
                bg=self.colors['sidebar_bg'],
                fg=self.colors['text'],
                font=('SF Pro Text', 12),
                anchor='w',
                cursor='hand2'
            )
            label.pack(side=tk.LEFT, fill=tk.X, expand=True)
            
            # 绑定拖拽事件 - 同时绑定到整个行
            def on_enter(e, row=folder_row, lbl=label, canvas=icon_canvas):
                row.config(bg=hover_bg)
                lbl.config(bg=hover_bg)
                canvas.config(bg=hover_bg)
            
            def on_leave(e, row=folder_row, lbl=label, canvas=icon_canvas):
                row.config(bg=self.colors['sidebar_bg'])
                lbl.config(bg=self.colors['sidebar_bg'])
                canvas.config(bg=self.colors['sidebar_bg'])
            
            label.bind('<Button-1>', lambda e, d=subdir: self._start_drag(e, d, None))
            label.bind('<B1-Motion>', self._on_drag)
            label.bind('<ButtonRelease-1>', self._end_drag)
            label.bind('<Enter>', on_enter)
            label.bind('<Leave>', on_leave)
            
            folder_row.bind('<Button-1>', lambda e, d=subdir: self._start_drag(e, d, None))
            folder_row.bind('<B1-Motion>', self._on_drag)
            folder_row.bind('<ButtonRelease-1>', self._end_drag)
            folder_row.bind('<Enter>', on_enter)
            folder_row.bind('<Leave>', on_leave)
            
            self.dir_labels[subdir] = label
        
        # 更新目录计数
        self.dir_count_label.config(text=f"{len(self.available_dirs)}")
    
    def _auto_refresh_grid(self):
        """自动刷新网格（带防抖）"""
        # 取消之前的延迟调用
        if hasattr(self, '_refresh_after_id'):
            self.root.after_cancel(self._refresh_after_id)
        # 延迟 200ms 后刷新，避免频繁刷新
        self._refresh_after_id = self.root.after(200, self._create_grid)
    
    def _create_grid(self):
        """创建网格"""
        # 清除旧的网格
        for widget in self.grid_container.winfo_children():
            widget.destroy()
        
        self.grid_labels = {}
        self.row_config = []  # 每行的列数
        
        # 如果没有选择目录，显示提示
        if not self.root_path or not self.subdirs:
            placeholder = tk.Frame(self.grid_container, bg=self.colors['card_bg'])
            placeholder.pack(expand=True, fill=tk.BOTH)
            
            tk.Label(
                placeholder,
                text="👆",
                font=('SF Pro Display', 48),
                bg=self.colors['card_bg'],
                fg=self.colors['text_secondary']
            ).pack(pady=(60, 10))
            
            tk.Label(
                placeholder,
                text="请点击右上角「选择主目录」按钮",
                font=('SF Pro Text', 14),
                bg=self.colors['card_bg'],
                fg=self.colors['text']
            ).pack(pady=5)
            
            tk.Label(
                placeholder,
                text="选择包含子目录的项目主目录",
                font=('SF Pro Text', 11),
                bg=self.colors['card_bg'],
                fg=self.colors['text_secondary']
            ).pack(pady=5)
            return
        
        layout_type = self.layout_type.get()
        
        if layout_type == "custom":
            # 不规则布局
            try:
                config_str = self.custom_config_var.get()
                self.row_config = [int(x.strip()) for x in config_str.split(',') if x.strip()]
                if not self.row_config:
                    self.row_config = [2, 3]  # 默认
            except ValueError:
                self.row_config = [2, 3]  # 默认
            
            rows = len(self.row_config)
            max_cols = max(self.row_config) if self.row_config else 3
            is_custom_layout = True
        else:
            # 规则布局
            try:
                rows = int(self.rows_var.get())
                cols = int(self.cols_var.get())
            except ValueError:
                return
            
            if rows < 1 or cols < 1 or rows > 6 or cols > 6:
                return
            
            max_cols = cols
            self.row_config = [cols] * rows  # 每行相同列数
            is_custom_layout = False
        
        # 配置网格权重
        for r in range(rows):
            self.grid_container.grid_rowconfigure(r, weight=1, minsize=70)
        for c in range(max_cols):
            self.grid_container.grid_columnconfigure(c, weight=1, minsize=110)
        
        # 创建网格标签 - 模拟真实终端窗口
        # 使用更亮的空格子颜色以便在深色背景下可见
        self.empty_bg = '#3A3A3C' if self._dark_mode else '#E8E8E8'
        self.empty_border = '#555555' if self._dark_mode else '#CCCCCC'
        self.empty_title_bg = '#48484A' if self._dark_mode else '#D0D0D0'
        self.empty_text = '#98989D' if self._dark_mode else '#888888'
        
        if is_custom_layout:
            # 不规则布局
            direction = self.custom_direction.get()
            
            if direction == "vertical":
                # 上下排列：每行的窗口占满整行宽度
                for r in range(rows):
                    cols_in_row = self.row_config[r] if r < len(self.row_config) else max_cols
                    
                    # 为当前行创建一个容器，占满整行
                    row_frame = tk.Frame(self.grid_container, bg='#0A0A0A' if self._dark_mode else '#E0E0E0')
                    row_frame.grid(row=r, column=0, columnspan=max_cols, padx=0, pady=0, sticky='nsew')
                    
                    # 在行容器内创建窗口
                    for c in range(cols_in_row):
                        pos = (r, c)
                        text = self.position_map.get(pos, "")
                        
                        # 获取颜色主题
                        if pos in self.position_map:
                            theme_name = self.color_map.get(text, 'blue')
                            theme = COLOR_THEMES.get(theme_name, COLOR_THEMES['blue'])
                            bg = theme['bg']
                            border_bg = theme['border']
                            text_color = theme['accent']
                            title_bg = '#3C3C3C'
                        else:
                            bg = self.empty_bg
                            title_bg = self.empty_title_bg
                            border_bg = self.empty_border
                            text_color = self.empty_text
                        
                        # 使用 Frame 模拟终端窗口
                        terminal = tk.Frame(
                            row_frame,
                            bg=border_bg,
                            padx=1,
                            pady=1
                        )
                        terminal.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=2, pady=2)
                        
                        # 存储终端框架引用
                        self.grid_frames[pos] = terminal
                        
                        # 终端内容区
                        content = tk.Frame(terminal, bg=bg)
                        content.pack(fill=tk.BOTH, expand=True)
                        
                        # 标题栏
                        title_bar = tk.Frame(content, bg=title_bg, height=20)
                        title_bar.pack(fill=tk.X)
                        title_bar.pack_propagate(False)
                        
                        # 窗口按钮
                        btn_frame = tk.Frame(title_bar, bg=title_bg)
                        btn_frame.pack(side=tk.LEFT, padx=5, pady=3)
                        tk.Label(btn_frame, text='●', bg=title_bg, fg='#FF5F56', font=('Arial', 8)).pack(side=tk.LEFT, padx=1)
                        tk.Label(btn_frame, text='●', bg=title_bg, fg='#FFBD2E', font=('Arial', 8)).pack(side=tk.LEFT, padx=1)
                        tk.Label(btn_frame, text='●', bg=title_bg, fg='#27CA40', font=('Arial', 8)).pack(side=tk.LEFT, padx=1)
                        
                        # 终端标题
                        title_text = text if text else "空终端"
                        title_label = tk.Label(
                            title_bar, 
                            text=title_text, 
                            bg=title_bg, 
                            fg=text_color if text else self.empty_text,
                            font=('Menlo', 9, 'bold' if text else 'normal')
                        )
                        title_label.pack(side=tk.LEFT, padx=10)
                        
                        # 终端内容区
                        body = tk.Frame(content, bg=bg)
                        body.pack(fill=tk.BOTH, expand=True)
                        
                        if text:
                            prompt = tk.Label(
                                body,
                                text=f"➜  ~/{text} ",
                                bg=bg,
                                fg=text_color,
                                font=('Menlo', 9),
                                anchor='w'
                            )
                            prompt.pack(fill=tk.X, padx=5, pady=5)
                            
                            cursor = tk.Label(
                                body,
                                text="▌",
                                bg=bg,
                                fg='#FFFFFF',
                                font=('Menlo', 10)
                            )
                            cursor.pack(padx=5, anchor='w')
                        else:
                            empty_hint = tk.Label(
                                body,
                                text="拖拽目录到此处",
                                bg=bg,
                                fg='#606060',
                                font=('Menlo', 9)
                            )
                            empty_hint.pack(expand=True)
                        
                        self.grid_labels[pos] = title_label
                        
                        # 绑定拖拽事件
                        for widget in [terminal, content, title_bar, body, title_label]:
                            widget.bind('<Button-1>', lambda e, row=r, col=c: self._on_cell_click(e, row, col))
                            widget.bind('<B1-Motion>', self._on_drag)
                            widget.bind('<ButtonRelease-1>', lambda e, row=r, col=c: self._end_drag_on_cell(e, row, col))
                            widget.bind('<Button-2>', lambda e, row=r, col=c: self._show_color_menu(e, row, col))
                            widget.bind('<Button-3>', lambda e, row=r, col=c: self._show_color_menu(e, row, col))
                            widget.bind('<Control-Button-1>', lambda e, row=r, col=c: self._show_color_menu(e, row, col))
                            widget.bind('<Enter>', lambda e, w=terminal: w.config(bg='#FFA726') if pos not in self.position_map else None)
                            widget.bind('<Leave>', lambda e, w=terminal, b=border_bg: w.config(bg=b))
            else:
                # 左右排列：每列的窗口占满整列高度
                # 配置直接表示每列的行数：2,3 表示第0列2个，第1列3个
                max_cols = len(self.row_config)  # 列数
                col_heights = self.row_config  # 每列的高度直接使用配置
                
                # 重新计算总行数
                total_rows = max(col_heights) if col_heights else 1
                
                # 配置网格权重（按列排列）
                for r in range(total_rows):
                    self.grid_container.grid_rowconfigure(r, weight=1, minsize=70)
                for c in range(max_cols):
                    self.grid_container.grid_columnconfigure(c, weight=1, minsize=110)
                
                for c in range(max_cols):
                    rows_in_col = col_heights[c] if c < len(col_heights) else 1
                    
                    # 为当前列创建一个容器，占满整列
                    col_frame = tk.Frame(self.grid_container, bg='#0A0A0A' if self._dark_mode else '#E0E0E0')
                    col_frame.grid(row=0, column=c, rowspan=total_rows, padx=0, pady=0, sticky='nsew')
                    
                    # 在列容器内创建窗口
                    for r in range(rows_in_col):
                        pos = (r, c)
                        text = self.position_map.get(pos, "")
                        
                        # 获取颜色主题
                        if pos in self.position_map:
                            theme_name = self.color_map.get(text, 'blue')
                            theme = COLOR_THEMES.get(theme_name, COLOR_THEMES['blue'])
                            bg = theme['bg']
                            border_bg = theme['border']
                            text_color = theme['accent']
                            title_bg = '#3C3C3C'
                        else:
                            bg = self.empty_bg
                            title_bg = self.empty_title_bg
                            border_bg = self.empty_border
                            text_color = self.empty_text
                        
                        # 使用 Frame 模拟终端窗口
                        terminal = tk.Frame(
                            col_frame,
                            bg=border_bg,
                            padx=1,
                            pady=1
                        )
                        terminal.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=2, pady=2)
                        
                        # 存储终端框架引用
                        self.grid_frames[pos] = terminal
                        
                        # 终端内容区
                        content = tk.Frame(terminal, bg=bg)
                        content.pack(fill=tk.BOTH, expand=True)
                        
                        # 标题栏
                        title_bar = tk.Frame(content, bg=title_bg, height=20)
                        title_bar.pack(fill=tk.X)
                        title_bar.pack_propagate(False)
                        
                        # 窗口按钮
                        btn_frame = tk.Frame(title_bar, bg=title_bg)
                        btn_frame.pack(side=tk.LEFT, padx=5, pady=3)
                        tk.Label(btn_frame, text='●', bg=title_bg, fg='#FF5F56', font=('Arial', 8)).pack(side=tk.LEFT, padx=1)
                        tk.Label(btn_frame, text='●', bg=title_bg, fg='#FFBD2E', font=('Arial', 8)).pack(side=tk.LEFT, padx=1)
                        tk.Label(btn_frame, text='●', bg=title_bg, fg='#27CA40', font=('Arial', 8)).pack(side=tk.LEFT, padx=1)
                        
                        # 终端标题
                        title_text = text if text else "空终端"
                        title_label = tk.Label(
                            title_bar, 
                            text=title_text, 
                            bg=title_bg, 
                            fg=text_color if text else self.empty_text,
                            font=('Menlo', 9, 'bold' if text else 'normal')
                        )
                        title_label.pack(side=tk.LEFT, padx=10)
                        
                        # 终端内容区
                        body = tk.Frame(content, bg=bg)
                        body.pack(fill=tk.BOTH, expand=True)
                        
                        if text:
                            prompt = tk.Label(
                                body,
                                text=f"➜  ~/{text} ",
                                bg=bg,
                                fg=text_color,
                                font=('Menlo', 9),
                                anchor='w'
                            )
                            prompt.pack(fill=tk.X, padx=5, pady=5)
                            
                            cursor = tk.Label(
                                body,
                                text="▌",
                                bg=bg,
                                fg='#FFFFFF',
                                font=('Menlo', 10)
                            )
                            cursor.pack(padx=5, anchor='w')
                        else:
                            empty_hint = tk.Label(
                                body,
                                text="拖拽目录到此处",
                                bg=bg,
                                fg='#606060',
                                font=('Menlo', 9)
                            )
                            empty_hint.pack(expand=True)
                        
                        self.grid_labels[pos] = title_label
                        
                        # 绑定拖拽事件
                        for widget in [terminal, content, title_bar, body, title_label]:
                            widget.bind('<Button-1>', lambda e, row=r, col=c: self._on_cell_click(e, row, col))
                            widget.bind('<B1-Motion>', self._on_drag)
                            widget.bind('<ButtonRelease-1>', lambda e, row=r, col=c: self._end_drag_on_cell(e, row, col))
                            widget.bind('<Button-2>', lambda e, row=r, col=c: self._show_color_menu(e, row, col))
                            widget.bind('<Button-3>', lambda e, row=r, col=c: self._show_color_menu(e, row, col))
                            widget.bind('<Control-Button-1>', lambda e, row=r, col=c: self._show_color_menu(e, row, col))
                            widget.bind('<Enter>', lambda e, w=terminal: w.config(bg='#FFA726') if pos not in self.position_map else None)
                            widget.bind('<Leave>', lambda e, w=terminal, b=border_bg: w.config(bg=b))
        else:
            # 规则布局：每个窗口占一个格子
            for r in range(rows):
                for c in range(max_cols):
                    pos = (r, c)
                    text = self.position_map.get(pos, "")
                    
                    # 获取颜色主题
                    if pos in self.position_map:
                        theme_name = self.color_map.get(text, 'blue')
                        theme = COLOR_THEMES.get(theme_name, COLOR_THEMES['blue'])
                        bg = theme['bg']
                        border_bg = theme['border']
                        text_color = theme['accent']
                        title_bg = '#3C3C3C'
                    else:
                        bg = self.empty_bg
                        title_bg = self.empty_title_bg
                        border_bg = self.empty_border
                        text_color = self.empty_text
                    
                    # 使用 Frame 模拟终端窗口
                    terminal = tk.Frame(
                        self.grid_container,
                        bg=border_bg,
                        padx=1,
                        pady=1
                    )
                    terminal.grid(row=r, column=c, padx=2, pady=2, sticky='nsew')
                    
                    # 存储终端框架引用
                    self.grid_frames[pos] = terminal
                    
                    # 终端内容区
                    content = tk.Frame(terminal, bg=bg)
                    content.pack(fill=tk.BOTH, expand=True)
                    
                    # 标题栏
                    title_bar = tk.Frame(content, bg=title_bg, height=20)
                    title_bar.pack(fill=tk.X)
                    title_bar.pack_propagate(False)
                    
                    # 窗口按钮
                    btn_frame = tk.Frame(title_bar, bg=title_bg)
                    btn_frame.pack(side=tk.LEFT, padx=5, pady=3)
                    tk.Label(btn_frame, text='●', bg=title_bg, fg='#FF5F56', font=('Arial', 8)).pack(side=tk.LEFT, padx=1)
                    tk.Label(btn_frame, text='●', bg=title_bg, fg='#FFBD2E', font=('Arial', 8)).pack(side=tk.LEFT, padx=1)
                    tk.Label(btn_frame, text='●', bg=title_bg, fg='#27CA40', font=('Arial', 8)).pack(side=tk.LEFT, padx=1)
                    
                    # 终端标题
                    title_text = text if text else "空终端"
                    title_label = tk.Label(
                        title_bar, 
                        text=title_text, 
                        bg=title_bg, 
                        fg=text_color if text else self.empty_text,
                        font=('Menlo', 9, 'bold' if text else 'normal')
                    )
                    title_label.pack(side=tk.LEFT, padx=10)
                    
                    # 终端内容区
                    body = tk.Frame(content, bg=bg)
                    body.pack(fill=tk.BOTH, expand=True)
                    
                    if text:
                        prompt = tk.Label(
                            body,
                            text=f"➜  ~/{text} ",
                            bg=bg,
                            fg=text_color,
                            font=('Menlo', 9),
                            anchor='w'
                        )
                        prompt.pack(fill=tk.X, padx=5, pady=5)
                        
                        cursor = tk.Label(
                            body,
                            text="▌",
                            bg=bg,
                            fg='#FFFFFF',
                            font=('Menlo', 10)
                        )
                        cursor.pack(padx=5, anchor='w')
                    else:
                        empty_hint = tk.Label(
                            body,
                            text="拖拽目录到此处",
                            bg=bg,
                            fg='#606060',
                            font=('Menlo', 9)
                        )
                        empty_hint.pack(expand=True)
                    
                    self.grid_labels[pos] = title_label
                    
                    # 绑定拖拽事件
                    for widget in [terminal, content, title_bar, body, title_label]:
                        widget.bind('<Button-1>', lambda e, row=r, col=c: self._on_cell_click(e, row, col))
                        widget.bind('<B1-Motion>', self._on_drag)
                        widget.bind('<ButtonRelease-1>', lambda e, row=r, col=c: self._end_drag_on_cell(e, row, col))
                        widget.bind('<Button-2>', lambda e, row=r, col=c: self._show_color_menu(e, row, col))  # macOS 双指点击
                        widget.bind('<Button-3>', lambda e, row=r, col=c: self._show_color_menu(e, row, col))  # Windows/Linux 右键
                        widget.bind('<Control-Button-1>', lambda e, row=r, col=c: self._show_color_menu(e, row, col))  # macOS Ctrl+点击
                        widget.bind('<Enter>', lambda e, w=terminal: w.config(bg='#FFA726') if pos not in self.position_map else None)
                        widget.bind('<Leave>', lambda e, w=terminal, b=border_bg: w.config(bg=b))
        
        self._update_status()
    
    def _on_cell_click(self, event, row: int, col: int):
        """点击网格单元"""
        pos = (row, col)
        if pos in self.position_map:
            # 从网格拖拽已分配的目录
            self._start_drag(event, self.position_map[pos], pos)
        else:
            # 空格子，不做拖拽
            self.dragging = False
            self.drag_dir = None
            self.drag_source_cell = None
    
    def _show_color_menu(self, event, row: int, col: int):
        """右键点击显示颜色选择菜单"""
        pos = (row, col)
        if pos not in self.position_map:
            return
        
        dir_name = self.position_map[pos]
        
        # 颜色中文名称映射
        color_names_cn = {
            'blue': '蓝色',
            'green': '绿色',
            'orange': '橙色',
            'purple': '紫色',
            'red': '红色',
            'cyan': '青色',
            'pink': '粉色',
            'yellow': '黄色'
        }
        
        # 创建弹出菜单
        menu = tk.Menu(self.root, tearoff=0, font=('PingFang SC', 10))
        menu.add_command(label=f"更改「{dir_name}」的颜色", state='disabled')
        menu.add_separator()
        
        # 存储图片引用防止被垃圾回收
        color_images = []
        
        # 添加颜色选项
        current_color = self.color_map.get(dir_name, 'blue')
        for color_name, theme in COLOR_THEMES.items():
            color_code = theme['border']
            cn_name = color_names_cn.get(color_name, color_name)
            is_current = color_name == current_color
            
            # 创建彩色圆角方块图标
            img = self._create_color_icon(color_code)
            color_images.append(img)  # 保持引用
            
            # 创建带颜色图标的菜单项
            menu.add_command(
                label=f"  {cn_name}" + ("  ✓" if is_current else ""),
                command=lambda c=color_name: self._set_dir_color(pos, c),
                image=img,
                compound='left'
            )
        
        # 存储图片引用到菜单对象
        menu._color_images = color_images
        
        menu.post(event.x_root, event.y_root)
    
    def _create_color_icon(self, color):
        """创建彩色圆角方块图标"""
        # 创建一个 Canvas 来绘制图标
        import base64
        import io
        
        # 使用 PIL 如果可用，否则使用简单的方法
        try:
            from PIL import Image, ImageDraw, ImageTk
            
            # 创建 16x16 的图片
            img = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            
            # 绘制圆角矩形
            draw.rounded_rectangle([2, 2, 13, 13], radius=3, fill=color)
            
            # 转换为 PhotoImage
            return ImageTk.PhotoImage(img)
        except ImportError:
            # PIL 不可用，使用简单的彩色方块
            # 创建一个小的 Canvas 并导出
            canvas = tk.Canvas(width=16, height=16, highlightthickness=0, bg=self.colors['card_bg'])
            canvas.create_rectangle(2, 2, 13, 13, fill=color, outline=color)
            
            # 由于 Canvas 不能直接用于菜单，使用 PhotoImage 创建纯色图片
            # 使用 GIF 格式的 base64 编码
            hex_color = color.lstrip('#')
            r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
            
            # 创建一个简单的彩色 GIF（动态生成）
            # GIF 文件格式比较复杂，这里使用简化的方法
            # 返回一个预先定义的彩色方块
            
            # 使用 Tkinter 的 create_bitmap 方法创建简单的彩色图标
            # 实际上我们使用一种变通方法：创建一个小的 Frame 作为图标
            
            # 最简单的方法：使用彩色文字符号
            photo = tk.PhotoImage(width=16, height=16)
            photo.put(color, to=(2, 2, 14, 14))
            return photo
    
    def _set_dir_color(self, pos: tuple, color_name: str):
        """设置目录的颜色"""
        if pos not in self.position_map:
            return
        
        # 颜色中文名称映射
        color_names_cn = {
            'blue': '蓝色',
            'green': '绿色',
            'orange': '橙色',
            'purple': '紫色',
            'red': '红色',
            'cyan': '青色',
            'pink': '粉色',
            'yellow': '黄色'
        }
        
        dir_name = self.position_map[pos]
        self.color_map[dir_name] = color_name
        
        # 更新显示
        self._restore_colors()
        cn_name = color_names_cn.get(color_name, color_name)
        self.hint_label.config(text=f"✅ 已将「{dir_name}」的颜色更改为{cn_name}")
    
    def _start_drag(self, event, dir_name: str, source_cell: tuple):
        """开始拖拽"""
        self.dragging = True
        self.drag_dir = dir_name
        self.drag_source_cell = source_cell
        
        # 创建拖拽预览窗口
        self.drag_window = tk.Toplevel(self.root)
        self.drag_window.overrideredirect(True)
        self.drag_window.attributes('-topmost', True)
        self.drag_window.attributes('-alpha', 0.8)
        
        label = tk.Label(
            self.drag_window,
            text=f"  {dir_name}  ",
            bg='#4CAF50',
            fg='white',
            font=('', 11, 'bold'),
            padx=10,
            pady=5
        )
        label.pack()
        
        # 设置初始位置
        self.drag_window.geometry(f'+{event.x_root + 10}+{event.y_root + 10}')
        
        # 高亮源元素
        if source_cell and source_cell in self.grid_labels:
            self.grid_labels[source_cell].config(bg='#FFECB3')
        elif dir_name in self.dir_labels:
            self.dir_labels[dir_name].config(bg='#BBDEFB', relief='sunken')
        
        self.hint_label.config(text=f"🎯 正在拖拽: {dir_name} - 释放到目标格子")
    
    def _on_drag(self, event):
        """拖拽移动中"""
        if self.dragging and self.drag_window:
            # 更新拖拽窗口位置
            self.drag_window.geometry(f'+{event.x_root + 15}+{event.y_root + 15}')
            
            # 高亮鼠标下的网格单元 - 使用终端框架而非标签
            highlight_color = '#FFA726'  # 橙色高亮
            for pos, terminal in self.grid_frames.items():
                if pos != self.drag_source_cell:
                    # 检查鼠标是否在该终端上
                    x1 = terminal.winfo_rootx()
                    y1 = terminal.winfo_rooty()
                    x2 = x1 + terminal.winfo_width()
                    y2 = y1 + terminal.winfo_height()
                    
                    if x1 <= event.x_root <= x2 and y1 <= event.y_root <= y2:
                        terminal.config(bg=highlight_color)
                    else:
                        # 恢复原色
                        if pos in self.position_map:
                            theme_name = self.color_map.get(self.position_map[pos], 'blue')
                            theme = COLOR_THEMES.get(theme_name, COLOR_THEMES['blue'])
                            terminal.config(bg=theme['border'])
                        else:
                            terminal.config(bg=self.empty_border)
    
    def _end_drag(self, event):
        """拖拽结束（从目录列表释放）"""
        if not self.drag_dir:
            return
        
        # 检查是否释放在某个网格单元上
        # 使用最外层容器(terminal)来检测，扩大检测范围
        target_pos = None
        for pos, title_label in self.grid_labels.items():
            try:
                # 获取最外层容器 (terminal): row_frame -> terminal
                title_bar = title_label.master
                content = title_bar.master
                terminal = content.master
            except:
                continue
            
            x1 = terminal.winfo_rootx()
            y1 = terminal.winfo_rooty()
            x2 = x1 + terminal.winfo_width()
            y2 = y1 + terminal.winfo_height()
            
            if x1 <= event.x_root <= x2 and y1 <= event.y_root <= y2:
                target_pos = pos
                break
        
        if target_pos:
            self._place_dir_at_cell(target_pos)
        else:
            # 没有释放在有效位置，恢复原状
            self._restore_colors()
            self.hint_label.config(text="⚠️ 请将目录拖放到网格格子中")
        
        self._cleanup_drag()
    
    def _end_drag_on_cell(self, event, row: int, col: int):
        """拖拽结束到网格单元（从网格内拖拽）"""
        if not self.drag_dir:
            return
        
        target_pos = (row, col)
        self._place_dir_at_cell(target_pos)
        self._cleanup_drag()
    
    def _place_dir_at_cell(self, target_pos: tuple):
        """将目录放置到目标位置"""
        if not self.drag_dir:
            self._restore_colors()
            return
        
        source_pos = self.drag_source_cell
        target_dir = self.position_map.get(target_pos)
        
        # 情况1: 从目录列表拖到空格子
        if source_pos is None and target_dir is None:
            self.position_map[target_pos] = self.drag_dir
            self.available_dirs.remove(self.drag_dir)
        
        # 情况2: 从目录列表拖到已有目录的格子（替换）
        elif source_pos is None and target_dir:
            self.position_map[target_pos] = self.drag_dir
            self.available_dirs.remove(self.drag_dir)
            self.available_dirs.append(target_dir)  # 原目录回到列表
        
        # 情况3: 从网格拖到空格子
        elif source_pos and target_dir is None:
            del self.position_map[source_pos]
            self.position_map[target_pos] = self.drag_dir
        
        # 情况4: 从网格拖到另一个已有目录的格子（交换）
        elif source_pos and target_dir:
            self.position_map[source_pos] = target_dir
            self.position_map[target_pos] = self.drag_dir
        
        # 情况5: 拖到自己位置，不做任何操作
        elif source_pos == target_pos:
            self._restore_colors()
            return
        
        # 自动分配颜色（如果没有的话）
        if self.drag_dir not in self.color_map:
            # 使用已分配颜色的数量来确定新颜色
            used_colors = set(self.color_map.values())
            for color in DEFAULT_COLOR_ORDER:
                if color not in used_colors:
                    self.color_map[self.drag_dir] = color
                    break
            else:
                # 如果所有颜色都用完了，循环使用
                self.color_map[self.drag_dir] = DEFAULT_COLOR_ORDER[len(self.color_map) % len(DEFAULT_COLOR_ORDER)]
        
        # 更新显示
        self._rebuild_dir_list()
        self._restore_colors()
        self._update_status()
        
        # 更新提示
        self.hint_label.config(text=f"✅ 已将 {self.drag_dir} 放置到位置 {target_pos}")
    
    def _cleanup_drag(self):
        """清理拖拽状态"""
        self.dragging = False
        self.drag_dir = None
        self.drag_source_cell = None
        
        if self.drag_window:
            self.drag_window.destroy()
            self.drag_window = None
    
    def _restore_colors(self):
        """恢复所有颜色"""
        for pos, title_label in self.grid_labels.items():
            # 获取各个组件 (新结构: terminal -> content -> title_bar -> title_label)
            # 但是现在有 row_frame，所以: row_frame -> terminal -> content -> title_bar -> title_label
            try:
                title_bar = title_label.master
                content = title_bar.master
                terminal = content.master
                body = content.winfo_children()[1] if len(content.winfo_children()) > 1 else None
            except:
                continue
            
            if pos in self.position_map:
                # 已分配 - 获取颜色主题
                dir_name = self.position_map[pos]
                theme_name = self.color_map.get(dir_name, 'blue')
                theme = COLOR_THEMES.get(theme_name, COLOR_THEMES['blue'])
                border_bg = theme['border']
                bg = theme['bg']
                title_bg = '#3C3C3C'
                text_color = theme['accent']
                title_text = dir_name
            else:
                # 空格子 - 使用预定义的颜色变量
                border_bg = self.empty_border
                bg = self.empty_bg
                title_bg = self.empty_title_bg
                text_color = self.empty_text
                title_text = "空终端"
            
            terminal.config(bg=border_bg)
            
            # 更新标题
            title_label.config(text=title_text, fg=text_color if pos in self.position_map else self.empty_text)
            
            # 更新 body 内容
            if body:
                for widget in body.winfo_children():
                    widget.destroy()
                
                if pos in self.position_map:
                    prompt = tk.Label(
                        body,
                        text=f"➜  ~/{self.position_map[pos]} ",
                        bg=bg,
                        fg=text_color,
                        font=('Menlo', 9),
                        anchor='w'
                    )
                    prompt.pack(fill=tk.X, padx=5, pady=5)
                    
                    cursor = tk.Label(
                        body,
                        text="▌",
                        bg=bg,
                        fg='#FFFFFF',
                        font=('Menlo', 10)
                    )
                    cursor.pack(padx=5, anchor='w')
                else:
                    empty_hint = tk.Label(
                        body,
                        text="拖拽目录到此处",
                        bg=bg,
                        fg='#606060',
                        font=('Menlo', 9)
                    )
                    empty_hint.pack(expand=True)
    
    def _update_status(self):
        """更新状态"""
        count = len(self.position_map)
        total = len(self.subdirs)
        self.assigned_label.config(text=f"已分配 {count} 个目录")
        # 更新目录计数
        if hasattr(self, 'dir_count_label'):
            self.dir_count_label.config(text=f"{len(self.available_dirs)}")
    
    def _select_root_directory(self):
        """选择主目录"""
        path = select_directory_applescript("选择项目主目录")
        if path:
            self.root_path = path
            # 扫描子目录
            self.subdirs = scan_subdirectories(path)
            if not self.subdirs:
                self.subdirs = [os.path.basename(path) or "root"]
            self.available_dirs = list(self.subdirs)
            
            # 清空已分配的目录和颜色
            self.position_map = {}
            self.color_map = {}
            
            # 更新路径标签
            self.path_label.config(text=f"📁 {path}", fg=self.colors['text_secondary'])
            
            # 重建目录列表
            self._rebuild_dir_list()
            
            # 重新创建网格
            self._create_grid()
            
            # 更新目录计数
            if hasattr(self, 'dir_count_label'):
                self.dir_count_label.config(text=f"{len(self.available_dirs)}")
    
    def _select_layout(self, layout_type):
        """选择布局类型"""
        self.layout_type.set(layout_type)
        self._update_layout_button_style()
        self._on_layout_change()
    
    def _update_layout_button_style(self):
        """更新布局按钮样式 - 选中高亮，未选中变暗"""
        current = self.layout_type.get()
        for value, btn in self.layout_buttons.items():
            color = self.layout_colors[value]
            if value == current:
                # 选中状态：正常颜色
                btn.set_bg(color)
            else:
                # 未选中状态：变暗50%
                r = int(color[1:3], 16)
                g = int(color[3:5], 16)
                b = int(color[5:7], 16)
                dimmed = f'#{r//2:02x}{g//2:02x}{b//2:02x}'
                btn.set_bg(dimmed)
    
    def _on_layout_change(self):
        """布局类型改变时"""
        layout_type = self.layout_type.get()
        
        if layout_type == "custom":
            # 显示不规则布局配置，隐藏尺寸设置
            self.custom_frame.pack(fill=tk.X, pady=5)
            self.size_row.pack_forget()
        else:
            # 隐藏不规则布局配置，显示尺寸设置
            self.custom_frame.pack_forget()
            self.size_row.pack(fill=tk.X)
        
        self._create_grid()
    
    def _clear_grid(self):
        """清空网格"""
        self.position_map = {}
        self.available_dirs = list(self.subdirs)
        self._rebuild_dir_list()
        self._create_grid()
        self.hint_label.config(text="✅ 已清空网格")
    
    def _auto_calculate(self):
        """自动计算行列"""
        count = len(self.subdirs)
        rows, cols = calculate_grid_layout(count)
        self.rows_var.set(str(rows))
        self.cols_var.set(str(cols))
        self._create_grid()
        self._auto_assign_dirs()
    
    def _auto_assign_dirs(self):
        """自动填充目录"""
        self._clear_grid()
        
        idx = 0
        for r, cols_in_row in enumerate(self.row_config):
            for c in range(cols_in_row):
                if idx < len(self.subdirs):
                    dir_name = self.subdirs[idx]
                    self.position_map[(r, c)] = dir_name
                    idx += 1
        
        # 更新可用目录列表
        self.available_dirs = [d for d in self.subdirs if d not in self.position_map.values()]
        
        self._rebuild_dir_list()
        self._restore_colors()
        self._update_status()
        self.hint_label.config(text=f"✅ 已自动填充 {idx} 个目录")
    
    def _save_config_dialog(self):
        """保存配置对话框"""
        if not self.position_map:
            messagebox.showwarning("提示", "请先配置布局后再保存")
            return
        
        # 获取配置名称
        name = simpledialog.askstring("保存配置", "请输入配置名称:", parent=self.root)
        if not name:
            return
        
        # 检查是否存在同名配置
        configs = load_saved_configs()
        existing_index = None
        for i, cfg in enumerate(configs):
            if cfg['name'] == name:
                existing_index = i
                break
        
        if existing_index is not None:
            # 同名配置存在，询问是否覆盖
            if not messagebox.askyesno("确认覆盖", f"配置 '{name}' 已存在，是否覆盖？", parent=self.root):
                return
            # 删除旧配置
            configs.pop(existing_index)
        
        # 构建布局配置
        layout_type_map = {"horizontal": 1, "vertical": 2, "grid": 3, "custom": 4}
        layout_type = layout_type_map.get(self.layout_type.get(), 3)
        rows = len(self.row_config) if self.row_config else 1
        max_cols = max(self.row_config) if self.row_config else 1
        direction = getattr(self, 'custom_direction', None)
        direction_val = direction.get() if direction else "vertical"
        
        # 确保颜色映射已设置
        if not self.color_map:
            self.color_map = get_auto_color_map(list(self.position_map.values()))
        
        # 将 position_map 的 tuple 键转换为字符串（JSON 兼容）
        position_map_serializable = {}
        for k, v in self.position_map.items():
            position_map_serializable[str(k)] = v
        
        new_config = {
            'name': name,
            'root_path': self.root_path,
            'layout_type': layout_type,
            'rows': rows,
            'cols': max_cols,
            'row_config': list(self.row_config),
            'direction': direction_val,
            'position_map': position_map_serializable,
            'color_map': dict(self.color_map)
        }
        
        configs.append(new_config)
        save_configs(configs)
        messagebox.showinfo("成功", f"配置 '{name}' 已保存")
    
    def _load_config_dialog(self):
        """加载配置对话框"""
        configs = load_saved_configs()
        if not configs:
            messagebox.showinfo("提示", "没有保存的配置")
            return
        
        # 创建选择对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("加载配置")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 居中
        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - 400) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 300) // 2
        dialog.geometry(f"+{x}+{y}")
        
        ttk.Label(dialog, text="选择要加载的配置:", font=('PingFang SC', 11)).pack(pady=10)
        
        # 配置列表
        list_frame = ttk.Frame(dialog)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        listbox = tk.Listbox(list_frame, font=('PingFang SC', 10), yscrollcommand=scrollbar.set)
        listbox.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=listbox.yview)
        
        for cfg in configs:
            listbox.insert(tk.END, f"{cfg['name']} - {os.path.basename(cfg['root_path'])}")
        
        # 按钮区域
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10)
        
        def do_load():
            sel = listbox.curselection()
            if not sel:
                return
            cfg = configs[sel[0]]
            self._apply_config(cfg)
            dialog.destroy()
        
        def do_delete():
            sel = listbox.curselection()
            if not sel:
                return
            cfg = configs[sel[0]]
            if messagebox.askyesno("确认删除", f"确定删除配置 '{cfg['name']}' 吗？", parent=dialog):
                delete_saved_config(cfg['name'])
                listbox.delete(sel[0])
                if listbox.size() == 0:
                    dialog.destroy()
        
        ttk.Button(btn_frame, text="加载", command=do_load, width=8).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除", command=do_delete, width=8).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy, width=8).pack(side=tk.LEFT, padx=5)
    
    def _apply_config(self, cfg: dict):
        """应用配置"""
        # 设置布局类型
        layout_type_map = {1: "horizontal", 2: "vertical", 3: "grid", 4: "custom"}
        self.layout_type.set(layout_type_map.get(cfg.get('layout_type', 3), "grid"))
        
        # 设置行列
        self.rows_var.set(str(cfg.get('rows', 2)))
        self.cols_var.set(str(cfg.get('cols', 3)))
        
        # 设置不规则布局配置
        if cfg.get('row_config'):
            self.custom_config_var.set(', '.join(map(str, cfg['row_config'])))
        
        # 设置方向
        if cfg.get('direction'):
            self.custom_direction.set(cfg['direction'])
        
        # 恢复位置映射（字符串键转回 tuple）
        position_map_raw = cfg.get('position_map', {})
        self.position_map = {}
        for k, v in position_map_raw.items():
            # 将字符串 "(r, c)" 转换为 tuple (r, c)
            try:
                # 格式: "(0, 1)" -> (0, 1)
                coords = k.strip('()').split(',')
                r, c = int(coords[0].strip()), int(coords[1].strip())
                self.position_map[(r, c)] = v
            except:
                pass
        
        # 恢复颜色映射
        self.color_map = dict(cfg.get('color_map', {}))
        
        # 更新可用目录
        self.available_dirs = [d for d in self.subdirs if d not in self.position_map.values()]
        
        # 重建界面
        self._rebuild_dir_list()
        self._create_grid()
        self.hint_label.config(text=f"✅ 已加载配置")
    
    def _cancel(self):
        """取消"""
        self.result = None
        self.root.destroy()
    
    def _confirm(self):
        """确认"""
        if not self.position_map:
            messagebox.showwarning("提示", "请先分配目录到网格\n从左侧拖拽目录到右侧格子")
            return
        
        # 获取布局类型
        layout_type_map = {"horizontal": 1, "vertical": 2, "grid": 3, "custom": 4}
        layout_type = layout_type_map.get(self.layout_type.get(), 3)
        
        # 计算行数和最大列数
        rows = len(self.row_config) if self.row_config else 1
        max_cols = max(self.row_config) if self.row_config else 1
        
        # 获取已分配的目录列表（按位置排序）
        selected_dirs = []
        for r, cols_in_row in enumerate(self.row_config):
            for c in range(cols_in_row):
                if (r, c) in self.position_map:
                    selected_dirs.append(self.position_map[(r, c)])
        
        # 获取方向
        direction = getattr(self, 'custom_direction', None)
        direction_val = direction.get() if direction else "vertical"
        
        # 确保颜色映射已设置（自动分配颜色）
        if not self.color_map:
            self.color_map = get_auto_color_map(selected_dirs)
        
        self.result = LayoutConfig(
            selected_dirs=selected_dirs,
            rows=rows,
            cols=max_cols,
            layout_type=layout_type,
            position_map=dict(self.position_map),
            row_config=list(self.row_config),
            direction=direction_val,
            color_map=self.color_map
        )
        self.root.destroy()
    
    def show(self) -> Optional[LayoutConfig]:
        """显示窗口并返回结果"""
        self.root.mainloop()
        return self.result
        
        # 确定布局类型
        layout_type_map = {"horizontal": 1, "vertical": 2, "grid": 3, "custom": 4}
        layout_type = layout_type_map.get(self.layout_type.get(), 3)
        
        self.result = LayoutConfig(
            selected_dirs=selected_dirs,
            rows=rows,
            cols=cols,
            layout_type=layout_type
        )
        self.root.destroy()
    
    def show(self) -> Optional[LayoutConfig]:
        """显示窗口并返回结果"""
        self.root.mainloop()
        return self.result


# ============ 目录扫描模块 ============

def scan_subdirectories(root_path: str) -> List[str]:
    """
    扫描根目录下的一级子目录
    
    Args:
        root_path: 根目录路径
        
    Returns:
        子目录名称列表（排除隐藏目录）
    """
    if not os.path.isdir(root_path):
        return []
    
    subdirs = []
    for item in os.listdir(root_path):
        item_path = os.path.join(root_path, item)
        # 排除隐藏目录和非目录文件
        if os.path.isdir(item_path) and not item.startswith('.'):
            subdirs.append(item)
    
    return sorted(subdirs)


# ============ 配置管理模块 ============

def ensure_config_dir():
    """确保配置目录存在"""
    if not os.path.exists(CONFIG_DIR):
        os.makedirs(CONFIG_DIR)


def load_saved_configs() -> List[dict]:
    """加载所有保存的配置"""
    ensure_config_dir()
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    return []


def save_configs(configs: List[dict]):
    """保存所有配置到文件"""
    ensure_config_dir()
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(configs, f, ensure_ascii=False, indent=2)


def add_saved_config(name: str, root_path: str, layout_config: LayoutConfig) -> bool:
    """添加新配置"""
    configs = load_saved_configs()
    
    # 检查是否已存在同名配置
    for cfg in configs:
        if cfg['name'] == name:
            return False
    
    # 将 position_map 的 tuple 键转换为字符串（JSON 兼容）
    position_map_serializable = {}
    if layout_config.position_map:
        for k, v in layout_config.position_map.items():
            position_map_serializable[str(k)] = v
    
    new_config = {
        'name': name,
        'root_path': root_path,
        'layout_type': layout_config.layout_type,
        'rows': layout_config.rows,
        'cols': layout_config.cols,
        'row_config': layout_config.row_config,
        'direction': layout_config.direction,
        'position_map': position_map_serializable,
        'color_map': layout_config.color_map
    }
    configs.append(new_config)
    save_configs(configs)
    return True


def delete_saved_config(name: str) -> bool:
    """删除配置"""
    configs = load_saved_configs()
    for i, cfg in enumerate(configs):
        if cfg['name'] == name:
            configs.pop(i)
            save_configs(configs)
            return True
    return False


def get_auto_color_map(dirs: List[str]) -> Dict[str, str]:
    """自动为目录分配颜色"""
    color_map = {}
    for i, d in enumerate(dirs):
        color_map[d] = DEFAULT_COLOR_ORDER[i % len(DEFAULT_COLOR_ORDER)]
    return color_map


def validate_directory(path: str) -> bool:
    """验证目录是否存在"""
    return os.path.isdir(path)


def expand_path(path: str) -> str:
    """展开路径（支持 ~ 和 .）"""
    if path == '.':
        return os.getcwd()
    return os.path.abspath(os.path.expanduser(path))


# ============ 布局计算模块 ============

def calculate_grid_layout(count: int) -> tuple:
    """
    根据标签页数量计算网格布局的行列数
    
    Args:
        count: 标签页数量
        
    Returns:
        (行数, 列数)
    """
    if count <= 2:
        return (1, count)
    elif count <= 4:
        return (2, 2)
    elif count <= 6:
        return (2, 3)
    elif count <= 9:
        return (3, 3)
    else:
        return (3, 4)


# ============ 用户交互模块 ============

def select_directory_applescript(prompt: str = "选择项目根目录", default_path: str = None) -> Optional[str]:
    """
    使用 AppleScript 弹出目录选择对话框
    
    Args:
        prompt: 对话框提示文字
        default_path: 默认目录路径，None 则使用脚本运行目录
        
    Returns:
        选择的目录路径，取消则返回 None
    """
    # 默认使用脚本运行目录
    if default_path is None:
        default_path = os.getcwd()
    
    # 转义路径中的特殊字符
    escaped_path = default_path.replace('"', '\\"')
    
    script = f'''
    set defaultFolder to POSIX file "{escaped_path}"
    set selectedFolder to choose folder with prompt "{prompt}" default location defaultFolder
    return POSIX path of selectedFolder
    '''
    try:
        result = subprocess.run(
            ['osascript', '-e', script],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode == 0:
            return result.stdout.strip()
        return None
    except subprocess.TimeoutExpired:
        print("✗ 选择超时")
        return None
    except Exception as e:
        print(f"✗ 选择对话框错误: {e}")
        return None


def select_multiple_applescript(title: str, prompt: str, items: List[str]) -> List[int]:
    """
    使用 AppleScript 弹出多选对话框
    
    Args:
        title: 对话框标题
        prompt: 提示文字
        items: 可选项列表
        
    Returns:
        选中的索引列表（0-based），取消返回空列表
    """
    # 构建 AppleScript 列表
    items_str = ', '.join(f'"{item}"' for item in items)
    
    # 转义 prompt 和 title 中的特殊字符
    escaped_prompt = prompt.replace('\\', '\\\\').replace('"', '\\"')
    escaped_title = title.replace('\\', '\\\\').replace('"', '\\"')
    
    script = f'''
    set itemList to {{{items_str}}}
    set selectedItems to choose from list itemList with prompt "{escaped_prompt}" with title "{escaped_title}" with multiple selections allowed
    if selectedItems is false then
        return ""
    else
        set output to ""
        repeat with anItem in selectedItems
            set output to output & anItem & "|||"
        end repeat
        return output
    end if
    '''
    
    try:
        result = subprocess.run(
            ['osascript', '-e', script],
            capture_output=True,
            text=True,
            timeout=120
        )
        if result.returncode == 0 and result.stdout.strip():
            # 解析选中的项目
            selected = [s.strip() for s in result.stdout.strip().split('|||') if s.strip()]
            # 返回索引
            indices = [items.index(s) for s in selected if s in items]
            return indices
        return []
    except subprocess.TimeoutExpired:
        print("✗ 选择超时")
        return []
    except Exception as e:
        print(f"✗ 选择对话框错误: {e}")
        return []


def get_root_directory() -> Optional[str]:
    """获取用户选择的根目录"""
    print("\n" + "=" * 50)
    print("  Step 1: 选择根目录")
    print("=" * 50)
    print("\n📂 正在打开目录选择对话框...")
    
    path = select_directory_applescript("选择项目根目录")
    
    if path:
        print(f"✓ 已选择目录: {path}")
        return path
    else:
        print("✗ 未选择目录")
        return None


def select_layout_with_custom(subdir_count: int) -> tuple:
    """
    让用户选择布局方式，自定义布局时可输入 tab 数量和行列数
    
    Args:
        subdir_count: 子目录数量
        
    Returns:
        (布局类型, tab数量, 行数, 列数) 元组
    """
    rows, cols = calculate_grid_layout(subdir_count)
    
    script = f'''
    set layoutOptions to {{"水平分屏 (上下排列)", "垂直分屏 (左右排列)", "网格布局 ({rows}行{cols}列)", "自定义布局..."}}
    set selectedLayout to choose from list layoutOptions with prompt "子目录数量: {subdir_count}\\n请选择布局方式：" with title "选择布局" default items {{"网格布局 ({rows}行{cols}列)"}}
    if selectedLayout is false then
        return "3|||{subdir_count}|||{rows}|||{cols}"
    else
        set layoutName to item 1 of selectedLayout
        if layoutName begins with "水平" then
            return "1|||{subdir_count}|||{subdir_count}|||1"
        else if layoutName begins with "垂直" then
            return "2|||{subdir_count}|||1|||{subdir_count}"
        else if layoutName begins with "网格" then
            return "3|||{subdir_count}|||{rows}|||{cols}"
        else
            return "4|||0|||0|||0"
        end if
    end if
    '''
    
    try:
        result = subprocess.run(
            ['osascript', '-e', script],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode == 0 and result.stdout.strip():
            parts = result.stdout.strip().split('|||')
            layout_type = int(parts[0])
            
            # 如果选择自定义布局，获取用户输入
            if layout_type == 4:
                return get_custom_layout_params(subdir_count)
            
            return (layout_type, int(parts[1]), int(parts[2]), int(parts[3]))
        
        return (3, subdir_count, rows, cols)
    except Exception as e:
        print(f"⚠ 布局选择失败，使用默认网格布局: {e}")
        return (3, subdir_count, rows, cols)


def get_custom_layout_params(subdir_count: int) -> tuple:
    """
    获取自定义布局参数：tab 数量、行数、列数
    
    Args:
        subdir_count: 子目录数量（用于提示）
        
    Returns:
        (布局类型, tab数量, 行数, 列数)
    """
    # 输入 tab 数量
    tab_script = f'''
    display dialog "请输入标签页数量\\n子目录数量: {subdir_count}" default answer "{subdir_count}" with title "自定义布局 - 标签页数量" buttons {{"取消", "确定"}} default button "确定"
    set dialogResult to result
    set userInput to text returned of dialogResult
    return userInput
    '''
    
    try:
        result = subprocess.run(
            ['osascript', '-e', tab_script],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode != 0 or not result.stdout.strip():
            print("⚠ 取消自定义布局，使用默认网格布局")
            rows, cols = calculate_grid_layout(subdir_count)
            return (3, subdir_count, rows, cols)
        
        tab_count = int(result.stdout.strip())
        if tab_count < 1:
            tab_count = 1
        elif tab_count > MAX_TABS:
            tab_count = MAX_TABS
            print(f"⚠ 标签页数量已限制为 {MAX_TABS}")
    except (ValueError, subprocess.TimeoutExpired):
        print("⚠ 输入无效，使用子目录数量")
        tab_count = subdir_count
    
    # 输入行数
    rows_script = f'''
    display dialog "请输入行数\\n标签页数量: {tab_count}" default answer "2" with title "自定义布局 - 行数" buttons {{"取消", "确定"}} default button "确定"
    set dialogResult to result
    set userInput to text returned of dialogResult
    return userInput
    '''
    
    try:
        result = subprocess.run(
            ['osascript', '-e', rows_script],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode != 0 or not result.stdout.strip():
            print("⚠ 取消自定义布局，使用默认网格布局")
            rows, cols = calculate_grid_layout(tab_count)
            return (3, tab_count, rows, cols)
        
        rows = int(result.stdout.strip())
        if rows < 1:
            rows = 1
    except (ValueError, subprocess.TimeoutExpired):
        print("⚠ 行数输入无效，使用默认值")
        rows = 2
    
    # 输入列数
    cols_script = f'''
    display dialog "请输入列数\\n标签页数量: {tab_count}" default answer "3" with title "自定义布局 - 列数" buttons {{"取消", "确定"}} default button "确定"
    set dialogResult to result
    set userInput to text returned of dialogResult
    return userInput
    '''
    
    try:
        result = subprocess.run(
            ['osascript', '-e', cols_script],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode != 0 or not result.stdout.strip():
            print("⚠ 取消自定义布局，使用默认网格布局")
            cols = 3
        else:
            cols = int(result.stdout.strip())
            if cols < 1:
                cols = 1
    except (ValueError, subprocess.TimeoutExpired):
        print("⚠ 列数输入无效，使用默认值")
        cols = 3
    
    print(f"✓ 自定义布局: {tab_count} 个标签页, {rows}行{cols}列")
    return (4, tab_count, rows, cols)


def select_layout_applescript(tab_count: int) -> tuple:
    """
    使用 AppleScript 让用户选择布局方式
    
    Args:
        tab_count: 标签页数量
        
    Returns:
        (布局类型, 行数, 列数) 元组，布局类型 (1-4)，取消返回 (3, rows, cols)
    """
    rows, cols = calculate_grid_layout(tab_count)
    
    script = f'''
    set layoutOptions to {{"水平分屏 (上下排列)", "垂直分屏 (左右排列)", "网格布局 ({rows}行{cols}列)", "自定义布局..."}}
    set selectedLayout to choose from list layoutOptions with prompt "当前标签页数量: {tab_count}\\n请选择布局方式：" with title "选择布局" default items {{"网格布局 ({rows}行{cols}列)"}}
    if selectedLayout is false then
        return "3"
    else
        set layoutName to item 1 of selectedLayout
        if layoutName begins with "水平" then
            return "1"
        else if layoutName begins with "垂直" then
            return "2"
        else if layoutName begins with "网格" then
            return "3"
        else
            return "4"
        end if
    end if
    '''
    
    try:
        result = subprocess.run(
            ['osascript', '-e', script],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode == 0 and result.stdout.strip():
            layout_type = int(result.stdout.strip())
            
            # 如果选择自定义布局，弹出输入对话框
            if layout_type == 4:
                return get_custom_layout(tab_count)
            
            return (layout_type, rows, cols)
        return (3, rows, cols)
    except Exception as e:
        print(f"⚠ 布局选择失败，使用默认网格布局: {e}")
        return (3, rows, cols)


def get_custom_layout(tab_count: int) -> tuple:
    """
    让用户输入自定义的行列数
    
    Args:
        tab_count: 标签页数量
        
    Returns:
        (布局类型, 行数, 列数)
    """
    # 输入行数
    rows_script = f'''
    display dialog "请输入行数\\n当前标签页数量: {tab_count}" default answer "2" with title "自定义布局 - 行数" buttons {{"取消", "确定"}} default button "确定"
    set dialogResult to result
    set userInput to text returned of dialogResult
    return userInput
    '''
    
    try:
        result = subprocess.run(
            ['osascript', '-e', rows_script],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode != 0 or not result.stdout.strip():
            print("⚠ 取消自定义布局，使用默认网格布局")
            rows, cols = calculate_grid_layout(tab_count)
            return (3, rows, cols)
        
        rows = int(result.stdout.strip())
    except (ValueError, subprocess.TimeoutExpired):
        print("⚠ 行数输入无效，使用默认网格布局")
        rows, cols = calculate_grid_layout(tab_count)
        return (3, rows, cols)
    
    # 输入列数
    cols_script = f'''
    display dialog "请输入列数\\n当前标签页数量: {tab_count}" default answer "3" with title "自定义布局 - 列数" buttons {{"取消", "确定"}} default button "确定"
    set dialogResult to result
    set userInput to text returned of dialogResult
    return userInput
    '''
    
    try:
        result = subprocess.run(
            ['osascript', '-e', cols_script],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode != 0 or not result.stdout.strip():
            print("⚠ 取消自定义布局，使用默认网格布局")
            rows, cols = calculate_grid_layout(tab_count)
            return (3, rows, cols)
        
        cols = int(result.stdout.strip())
    except (ValueError, subprocess.TimeoutExpired):
        print("⚠ 列数输入无效，使用默认网格布局")
        rows, cols = calculate_grid_layout(tab_count)
        return (3, rows, cols)
    
    # 检查行列数是否足够容纳所有标签页
    total_panes = rows * cols
    if total_panes < tab_count:
        print(f"⚠ 警告: {rows}行{cols}列只能容纳 {total_panes} 个标签页，但需要 {tab_count} 个")
        print(f"   部分标签页可能无法正确显示")
    
    print(f"✓ 自定义布局: {rows}行{cols}列 (可容纳 {total_panes} 个标签页)")
    return (4, rows, cols)


def build_tab_configs(root_path: str, selected_subdirs: List[str]) -> List[TabConfig]:
    """
    根据选择的子目录构建标签页配置
    
    Args:
        root_path: 根目录路径
        selected_subdirs: 选中的子目录列表
        
    Returns:
        标签页配置列表
    """
    configs = []
    
    for subdir in selected_subdirs:
        name = subdir
        directory = os.path.join(root_path, subdir)
        configs.append(TabConfig(name=name, directory=directory))
    
    return configs


# ============ iTerm2 操作模块 ============

async def create_tab_with_session(window, index: int) -> tuple:
    """
    创建标签页并返回 tab 和 session
    
    Args:
        window: iTerm2 窗口对象
        index: 标签页索引
        
    Returns:
        (tab, session) 元组
    """
    if index == 0:
        # 第一个标签页使用当前标签页
        tab = window.current_tab
    else:
        # 创建新标签页
        tab = await window.async_create_tab()
    
    session = tab.current_session
    return tab, session


async def split_session_horizontally(session) -> object:
    """水平分屏（上下）"""
    return await session.async_split_pane(vertical=False)


async def split_session_vertically(session) -> object:
    """垂直分屏（左右）"""
    return await session.async_split_pane(vertical=True)


async def apply_layout(sessions: List, layout_type: int, tab_count: int):
    """
    应用布局到会话列表
    
    Args:
        sessions: 已创建的会话列表
        layout_type: 布局类型 (1-4)
        tab_count: 标签页数量
    """
    if layout_type == 1:
        # 水平分屏（上下）
        for i in range(1, tab_count):
            await split_session_horizontally(sessions[i-1])
            
    elif layout_type == 2:
        # 垂直分屏（左右）
        for i in range(1, tab_count):
            await split_session_vertically(sessions[i-1])
            
    elif layout_type == 3:
        # 网格布局
        rows, cols = calculate_grid_layout(tab_count)
        
        # 创建第一列的分屏（垂直）
        for i in range(1, rows):
            if i <= len(sessions) - 1:
                await split_session_vertically(sessions[0])
        
        # 需要重新获取 sessions，因为分屏后 session 列表会变化
        # 这里简化处理，使用网格布局时先创建所有分屏再设置


async def setup_session(session, config: TabConfig, color_theme: str = 'blue'):
    """
    设置会话的名称、工作目录和颜色主题
    
    Args:
        session: iTerm2 会话对象
        config: 标签页配置
        color_theme: 颜色主题名称
    """
    # 设置会话名称为文件夹名称
    try:
        await session.async_set_name(config.name)
    except:
        pass
    
    # 设置颜色主题
    try:
        # 获取颜色主题
        theme = COLOR_THEMES.get(color_theme, COLOR_THEMES['blue'])
        
        # 解析 hex 颜色为 RGB 分量 (0-255)
        def hex_to_rgb(hex_str):
            hex_str = hex_str.lstrip('#')
            return (
                int(hex_str[0:2], 16),
                int(hex_str[2:4], 16),
                int(hex_str[4:6], 16)
            )
        
        # 设置背景色
        bg_r, bg_g, bg_b = hex_to_rgb(theme['bg'])
        bg_color = iterm2.Color(bg_r, bg_g, bg_b)
        
        # 设置边框/高亮色
        border_r, border_g, border_b = hex_to_rgb(theme['border'])
        border_color = iterm2.Color(border_r, border_g, border_b)
        
        # 设置 accent 色
        accent_r, accent_g, accent_b = hex_to_rgb(theme['accent'])
        accent_color = iterm2.Color(accent_r, accent_g, accent_b)
        
        # 获取 profile 并设置颜色
        profile = await session.async_get_profile()
        if profile:
            await profile.async_set_background_color(bg_color)
            await profile.async_set_cursor_color(border_color)
            # 设置前景色（文字颜色）
            await profile.async_set_foreground_color(accent_color)
    except Exception as e:
        print(f"  设置颜色主题失败: {e}")
    
    # 设置目录
    await session.async_send_text(f"cd {config.directory}\n")
    
    # 清屏
    await session.async_send_text("clear\n")


# 全局变量存储配置
_layout_config: Optional[LayoutConfig] = None
_dry_run_mode = False


async def create_iterm2_instance(connection, configs: List[TabConfig], layout_type: int, layout_rows: int = None, layout_cols: int = None, layout_config: LayoutConfig = None):
    """
    创建 iTerm2 实例
    
    Args:
        connection: iTerm2 连接对象
        configs: 标签页配置列表
        layout_type: 布局类型
        layout_rows: 布局行数（可选）
        layout_cols: 布局列数（可选）
    """
    print("\n" + "=" * 50)
    print("  Step 3: 启动实例")
    print("=" * 50)
    
    layout_names = {
        1: "水平分屏",
        2: "垂直分屏", 
        3: "网格布局",
        4: "自定义布局"
    }
    
    tab_count = len(configs)
    
    # 使用传入的行列数，或自动计算
    if layout_rows is None or layout_cols is None:
        layout_rows, layout_cols = calculate_grid_layout(tab_count)
    
    print(f"\n📋 配置摘要:")
    print(f"   标签页数量: {tab_count}")
    print(f"   布局方式: {layout_names.get(layout_type, '未知')} ({layout_rows}行{layout_cols}列)")
    print(f"\n   标签页配置:")
    for i, config in enumerate(configs, 1):
        print(f"   [{i}] {config.name} -> {config.directory}")
    
    # 获取 iTerm2 应用
    app = await iterm2.async_get_app(connection)
    
    # 创建新窗口
    print("\n✓ 创建新窗口...")
    window = await iterm2.Window.async_create(connection)
    
    if window is None:
        print("✗ 无法创建窗口")
        return
    
    tab_count = len(configs)
    tabs = []
    sessions = []
    
    # 创建标签页
    print(f"✓ 创建 {tab_count} 个标签页...")
    
    # 获取不规则布局配置
    row_config = getattr(configs[0], 'row_config', None) if configs else None
    if hasattr(layout_config, 'row_config') and layout_config.row_config:
        row_config = layout_config.row_config
    
    if layout_type == 1:
        # 水平分屏模式：在一个 tab 内分屏
        tab = window.current_tab
        tabs.append(tab)
        sessions.append(tab.current_session)
        
        for i in range(1, tab_count):
            new_session = await split_session_horizontally(sessions[-1])
            sessions.append(new_session)
            
    elif layout_type == 2:
        # 垂直分屏模式：在一个 tab 内分屏
        tab = window.current_tab
        tabs.append(tab)
        sessions.append(tab.current_session)
        
        for i in range(1, tab_count):
            new_session = await split_session_vertically(sessions[-1])
            sessions.append(new_session)
            
    elif layout_type == 4 and row_config:
        # 不规则网格布局 - 每行窗口占满整行宽度
        tab = window.current_tab
        tabs.append(tab)
        
        # 获取方向设置
        direction = getattr(layout_config, 'direction', 'vertical') if layout_config else 'vertical'
        
        # 按行创建分屏
        session_grid = {}  # {(r, c): session}
        
        if direction == "vertical":
            # 上下排列
            # 第一步：创建所有行（每行一个 session，水平分屏 - 上下）
            session_grid[(0, 0)] = tab.current_session
            
            for r in range(1, len(row_config)):
                session_grid[(r, 0)] = await split_session_horizontally(session_grid[(r-1, 0)])
            
            # 第二步：在每行内创建列（垂直分屏 - 左右），每个窗口平分该行宽度
            for r, cols_in_row in enumerate(row_config):
                for c in range(1, cols_in_row):
                    session_grid[(r, c)] = await split_session_vertically(session_grid[(r, c-1)])
        else:
            # 左右排列：配置直接表示每列的行数
            # 第一步：创建所有列的第一个 session（垂直分屏 - 左右）
            num_cols = len(row_config)  # 列数
            session_grid[(0, 0)] = tab.current_session
            
            for c in range(1, num_cols):
                session_grid[(0, c)] = await split_session_vertically(session_grid[(0, c-1)])
            
            # 第二步：在每列内创建行（水平分屏 - 上下）
            for c, rows_in_col in enumerate(row_config):
                for r in range(1, rows_in_col):
                    if (r-1, c) in session_grid:
                        session_grid[(r, c)] = await split_session_horizontally(session_grid[(r-1, c)])
        
        # 等待分屏完成
        await asyncio.sleep(0.3)
        
        # 按顺序获取 sessions
        sessions = []
        if direction == "vertical":
            for r, cols_in_row in enumerate(row_config):
                for c in range(cols_in_row):
                    if (r, c) in session_grid:
                        sessions.append(session_grid[(r, c)])
        else:
            # 左右排列：按列优先顺序
            for c, rows_in_col in enumerate(row_config):
                for r in range(rows_in_col):
                    if (r, c) in session_grid:
                        sessions.append(session_grid[(r, c)])
        
    else:
        # 默认网格布局
        tab = window.current_tab
        tabs.append(tab)
        
        # 首先获取初始 session
        initial_session = tab.current_session
        all_sessions = [initial_session]
        
        # 先做垂直分屏（创建列）
        for c in range(1, layout_cols):
            new_session = await split_session_vertically(all_sessions[0])
            all_sessions.append(new_session)
        
        # 然后每列做水平分屏（创建行）
        for c in range(layout_cols):
            for r in range(1, layout_rows):
                idx = c * layout_rows + r
                if idx < tab_count and c < len(all_sessions):
                    base_session = all_sessions[c]
                    new_session = await split_session_horizontally(base_session)
        
        # 等待分屏完成，获取所有 sessions
        await asyncio.sleep(0.3)
        sessions = list(tab.sessions)
    
    # 等待分屏完成
    await asyncio.sleep(0.2)
    
    # 重新获取 sessions（分屏后可能变化）
    if layout_type in [1, 2, 3]:
        sessions = list(window.current_tab.sessions)
    
    # 设置每个标签页
    print(f"✓ 应用布局...")
    print(f"✓ 设置标签页名称、颜色和工作目录...")
    
    # 获取颜色映射
    color_map = getattr(layout_config, 'color_map', {}) if layout_config else {}
    
    for i, config in enumerate(configs):
        if i < len(sessions):
            # 设置标签页名称
            if i < len(tabs):
                try:
                    await tabs[0].async_set_title(configs[0].name)
                except:
                    pass
            
            # 获取该目录的颜色主题
            color_theme = color_map.get(config.name, 'blue')
            
            # 设置目录和颜色
            await setup_session(sessions[i], config, color_theme)
    
    print(f"\n🚀 开发环境已就绪！")


# ============ 全局变量 ============

_layout_config: Optional[LayoutConfig] = None
_root_path: str = ""


# ============ 主函数 ============

async def main(connection):
    """
    主函数：创建 iTerm2 实例
    
    Args:
        connection: iTerm2 连接对象（由 run_until_complete 传入）
    """
    global _layout_config, _root_path
    
    if _layout_config is None:
        print("✗ 没有有效的配置")
        return
    
    # 构建标签页配置
    configs = build_tab_configs(_root_path, _layout_config.selected_dirs)
    
    # 创建 iTerm2 实例
    await create_iterm2_instance(
        connection, 
        configs, 
        _layout_config.layout_type, 
        _layout_config.rows, 
        _layout_config.cols,
        _layout_config
    )


def collect_config() -> Optional[LayoutConfig]:
    """
    收集用户配置
    
    Returns:
        LayoutConfig 或 None
    """
    global _root_path
    
    print("\n" + "╔" + "═" * 48 + "╗")
    print("║" + " " * 10 + "iTerm2 项目启动器" + " " * 20 + "║")
    print("╚" + "═" * 48 + "╝")
    
    try:
        # 直接打开配置窗口，让用户在界面中选择目录
        print("\n📊 正在打开配置窗口...")
        
        config_window = ConfigWindow()
        layout_config = config_window.show()
        
        if not layout_config:
            print("✗ 用户取消操作")
            return None
        
        # 更新全局路径
        _root_path = config_window.root_path
        
        if not _root_path:
            print("✗ 未选择目录")
            return None
        
        return layout_config
        
    except KeyboardInterrupt:
        print("\n\n已取消操作")
        return None
    except Exception as e:
        print(f"\n✗ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        return None


# ============ 入口点 ============

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='iTerm2 项目启动器')
    parser.add_argument('--dry-run', action='store_true', help='测试模式，不实际创建 iTerm2 实例')
    args = parser.parse_args()
    
    # 收集配置
    _layout_config = collect_config()
    
    if _layout_config is None:
        sys.exit(0)
    
    if args.dry_run:
        # 测试模式
        print("\n🧪 测试模式")
        print(f"\n📋 配置摘要:")
        print(f"   根目录: {_root_path}")
        print(f"   标签页数量: {len(_layout_config.selected_dirs)}")
        print(f"   布局: {_layout_config.rows}行{_layout_config.cols}列")
        print(f"   目录: {', '.join(_layout_config.selected_dirs)}")
        print("\n🚀 配置验证成功！")
    else:
        # 正式模式：连接 iTerm2
        print("\n正在连接 iTerm2...")
        iterm2.run_until_complete(main)
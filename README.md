# 🚀 iTerm2 Launcher

<div align="center">

![iTerm2 Launcher](assets/banner.png)

**一个优雅的 iTerm2 多窗口启动器，支持多种布局模式和自定义配置**

[![macOS](https://img.shields.io/badge/macOS-10.15%2B-blue?logo=apple)](https://www.apple.com/macos)
[![Python](https://img.shields.io/badge/Python-3.8%2B-green?logo=python)](https://www.python.org)
[![iTerm2](https://img.shields.io/badge/iTerm2-3.3%2B-orange?logo=terminal)](https://iterm2.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[功能特性](#-功能特性) • [截图展示](#-截图展示) • [快速开始](#-快速开始) • [使用指南](#-使用指南) • [配置说明](#-配置说明)

</div>

---

## ✨ 功能特性

- 🎨 **macOS Tahoe 风格界面** - 支持深色/浅色模式自动适配
- 🖱️ **友好交互设计** - 启动后直接进入主界面，点击按钮选择主目录
- 📐 **多种布局模式** - 网格、水平、垂直、不规则布局
- 🎯 **智能目录扫描** - 自动扫描项目子目录
- 🎨 **颜色主题支持** - 为不同终端窗口设置独特颜色标识
- 🖱️ **拖拽分配** - 直观地拖拽目录到布局位置
- ⚡ **一键自动填充** - 快速将目录分配到布局格子
- 💾 **配置持久化** - 保存常用配置，一键加载

---

## 📸 截图展示

### 初始界面
![初始界面](assets/screenshot-init.png)

### 选择主目录后
![主界面](assets/screenshot-main.png)

### 深色模式
![深色模式](assets/screenshot-dark.png)

### 浅色模式
![浅色模式](assets/screenshot-light.png)

### 拖拽分配目录
![拖拽分配](assets/screenshot-drag.png)

### iTerm2 运行效果
![运行效果](assets/screenshot-result.png)

---

## 🚀 快速开始

### 系统要求

- macOS 10.15 (Catalina) 或更高版本
- iTerm2 3.3+ (需启用 Python API)
- Python 3.8+

### 安装步骤

#### 1. 安装 iTerm2 Python 模块

```bash
pip3 install iterm2
```

#### 2. 启用 iTerm2 Python API

打开 iTerm2 → Preferences → General → Magic → 勾选 `Python API`

![启用 API](assets/enable-api.png)

#### 3. 下载项目

```bash
git clone https://github.com/your-username/iterm2-launcher.git
cd iterm2-launcher
```

#### 4. 运行

```bash
python3 scripts/items2-launcher.py
```

或者直接运行编译好的应用：

```bash
open dist/iTerm2\ Launcher.app
```

---

## 📖 使用指南

### 基本操作流程

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  1. 点击选择     │    │  2. 选择布局     │    │  3. 分配目录     │
│     主目录       │ -> │     模式        │ -> │   (拖拽/自动)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                      │
                                                      v
                                              ┌─────────────────┐
                                              │  4. 启动 iTerm2  │
                                              └─────────────────┘
```

### 操作步骤

1. **选择主目录** - 点击右上角「选择主目录」按钮，选择包含子目录的项目目录
2. **选择布局** - 点击顶部布局按钮（网格/水平/垂直/不规则）
3. **分配目录** - 有两种方式：
   - **拖拽分配**：从左侧目录列表拖拽到右侧布局格子
   - **自动填充**：点击左下角「自动填充」按钮一键分配
4. **启动** - 点击底部「启动 iTerm2」按钮

### 布局模式说明

| 布局模式 | 描述 | 适用场景 |
|:-------:|------|---------|
| **网格** | 自动计算最优行列数 | 多项目同时查看 |
| **水平** | 上下分屏排列 | 宽屏显示器 |
| **垂直** | 左右分屏排列 | 纵向查看日志 |
| **不规则** | 自定义每行/列数量 | 特殊需求 |

### 不规则布局配置

在"不规则"模式下，可以自定义布局结构：

- **纵向排列 (↕)**: 输入 `2,3` 表示第一行 2 个窗口，第二行 3 个窗口（从上到下排列）
- **横向排列 (↔)**: 输入 `2,3` 表示第一列 2 个窗口，第二列 3 个窗口（从左到右排列）

```
纵向排列 2,3:                    横向排列 2,3:
┌──────────────┬──────────────┐  ┌──────────────┬──────────────┐
│              │              │  │              │      3       │
│      1       │      2       │  │      1       │    (33%)     │
│    (50%)     │    (50%)     │  │    (50%)     ├──────────────┤
│              │              │  │              │      4       │
├────────┬─────┴──────┬───────┤  ├──────────────┤    (33%)     │
│        │            │       │  │              ├──────────────┤
│   3    │     4      │   5   │  │      2       │      5       │
│ (33%)  │   (33%)    │ (33%) │  │    (50%)     │    (33%)     │
│        │            │       │  │              │              │
└────────┴────────────┴───────┘  └──────────────┴──────────────┘
```

### 颜色主题

支持 8 种预设颜色主题，用于区分不同的终端窗口。右键点击已分配的格子可更改颜色：

| 颜色 | 预览 | 用途建议 |
|:----:|:----:|---------|
| 🔵 蓝色 | `#007ACC` | 默认/开发环境 |
| 🟢 绿色 | `#4CAF50` | 测试环境 |
| 🟠 橙色 | `#FF9800` | 日志监控 |
| 🟣 紫色 | `#9C27B0` | 数据库 |
| 🔴 红色 | `#F44336` | 生产环境 |
| 🔵 青色 | `#00BCD4` | 部署脚本 |
| 🩷 粉色 | `#E91E63` | 文档编辑 |
| 🟡 黄色 | `#FFEB3B` | 其他 |

---

## ⚙️ 配置说明

### 配置文件位置

配置文件保存在: `~/.iterm2-launcher/saved_configs.json`

### 配置文件格式

```json
{
  "configs": [
    {
      "name": "我的项目",
      "root_path": "/Users/xxx/projects/my-project",
      "layout_type": 3,
      "rows": 2,
      "cols": 3,
      "color_map": {
        "frontend": "blue",
        "backend": "green"
      }
    }
  ]
}
```

### 布局类型代码

| 代码 | 布局类型 |
|:----:|---------|
| 1 | 水平分屏 |
| 2 | 垂直分屏 |
| 3 | 网格布局 |
| 4 | 不规则布局 |

---

## 🛠️ 从源码构建

### 依赖安装

```bash
pip3 install py2app
```

### 编译 macOS 应用

```bash
cd scripts
python3 setup.py py2app
```

编译后的应用位于 `dist/iTerm2 Launcher.app`

---

## 📁 项目结构

```
iterm2-launcher/
├── 📁 scripts/
│   ├── 📄 items2-launcher.py    # 主程序
│   └── 📄 setup.py              # 构建配置
├── 📁 test-project/             # 示例项目目录
├── 📁 roles/
│   └── 📄 iterm2-expert.md      # iTerm2 API 参考
├── 📁 assets/
│   ├── 🖼️ banner.png            # 项目 Banner
│   └── 🖼️ screenshot-*.png      # 截图
├── 📄 README.md                 # 项目说明
├── 📄 LICENSE                   # 许可证
└── 📄 .gitignore               # Git 忽略配置
```

---

## ❓ 常见问题

<details>
<summary><b>Q: 提示 "未安装 iterm2 模块"？</b></summary>

运行以下命令安装：
```bash
pip3 install iterm2
```
</details>

<details>
<summary><b>Q: 提示 "iTerm2 未运行"？</b></summary>

请先打开 iTerm2 应用，然后再运行本脚本。
</details>

<details>
<summary><b>Q: 如何添加到 iTerm2 脚本菜单？</b></summary>

将脚本复制到 iTerm2 脚本目录：
```bash
mkdir -p ~/Library/Application\ Support/iTerm2/Scripts
cp scripts/items2-launcher.py ~/Library/Application\ Support/iTerm2/Scripts/
```
然后在 iTerm2 菜单栏中选择 Scripts → items2-launcher
</details>

<details>
<summary><b>Q: 支持哪些 macOS 版本？</b></summary>

支持 macOS 10.15 (Catalina) 及以上版本。深度适配 macOS Tahoe 设计语言。
</details>

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 🙏 致谢

- [iTerm2](https://iterm2.com) - 强大的 macOS 终端
- [iTerm2 Python API](https://iterm2.com/python-api/) - 优秀的自动化接口

---

<div align="center">

**如果这个项目对你有帮助，请给一个 ⭐️ Star！**

Made with ❤️ for macOS developers

</div>
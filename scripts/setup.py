"""
py2app setup script for iTerm2 Launcher

Usage:
    python3 setup.py py2app
"""

from setuptools import setup
import os
import shutil

APP = ['items2-launcher.py']
DATA_FILES = []
OPTIONS = {
    'argv_emulation': False,
    'packages': ['iterm2'],
    'includes': ['tkinter', 'tkinter.ttk', 'asyncio', 'json', 'subprocess'],
    'excludes': ['PyQt5', 'PyQt6', 'PySide2', 'PySide6', 'wx', 'matplotlib', 'numpy', 'pandas'],
    'iconfile': None,
    'plist': {
        'CFBundleName': 'iTerm2 Launcher',
        'CFBundleDisplayName': 'iTerm2 Launcher',
        'CFBundleIdentifier': 'com.iterm2.launcher',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'CFBundleExecutable': 'iTerm2 Launcher',
        'NSHighResolutionCapable': True,
        'LSMinimumSystemVersion': '10.15.0',
        'NSRequiresAquaSystemAppearance': False,
    }
}

setup(
    app=APP,
    name='iTerm2 Launcher',
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)


def fix_dylibs():
    """修复缺失的动态库"""
    app_path = 'dist/iTerm2 Launcher.app'
    frameworks_path = os.path.join(app_path, 'Contents/Frameworks')
    resources_path = os.path.join(app_path, 'Contents/Resources')
    os.makedirs(frameworks_path, exist_ok=True)
    
    # 需要复制的库列表
    libs_to_copy = [
        # libffi
        ('/Users/sky/pinokio/bin/miniconda/lib/libffi.8.dylib', 'libffi.8.dylib'),
        # Tcl/Tk
        ('/Users/sky/pinokio/bin/miniconda/pkgs/tk-8.6.15-hcd8a7d5_0/lib/libtcl8.6.dylib', 'libtcl8.6.dylib'),
        ('/Users/sky/pinokio/bin/miniconda/pkgs/tk-8.6.15-hcd8a7d5_0/lib/libtk8.6.dylib', 'libtk8.6.dylib'),
        # OpenSSL
        ('/Users/sky/pinokio/bin/miniconda/pkgs/openssl-3.4.1-h81ee809_0/lib/libssl.3.dylib', 'libssl.3.dylib'),
        ('/Users/sky/pinokio/bin/miniconda/pkgs/openssl-3.4.1-h81ee809_0/lib/libcrypto.3.dylib', 'libcrypto.3.dylib'),
    ]
    
    for src, dst_name in libs_to_copy:
        if os.path.exists(src):
            dst = os.path.join(frameworks_path, dst_name)
            if not os.path.exists(dst):
                shutil.copy2(src, dst)
                print(f"Copied {dst_name} to {frameworks_path}")
        else:
            print(f"Warning: {src} not found")
    
    # 复制 Tcl/Tk 的库目录
    tcl_lib_src = '/Users/sky/pinokio/bin/miniconda/pkgs/tk-8.6.15-hcd8a7d5_0/lib'
    
    for lib_name in ['tcl8', 'tk8.6']:
        src_lib = os.path.join(tcl_lib_src, lib_name)
        dst_lib = os.path.join(resources_path, lib_name)
        if os.path.exists(src_lib) and not os.path.exists(dst_lib):
            shutil.copytree(src_lib, dst_lib)
            print(f"Copied {lib_name} to {resources_path}")


if __name__ == '__main__' or 'py2app' in os.sys.argv:
    import atexit
    atexit.register(fix_dylibs)
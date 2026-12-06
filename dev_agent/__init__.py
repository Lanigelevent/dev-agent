# -*- coding: utf-8 -*-
"""dev-agent 包入口（D-182 M3）。

仅支持 editable 安装（自用口径）：包放在仓库根，CLI 通过自身路径定位仓库根；
非 editable 安装若不在仓库内，需设置 DEV_AGENT_ROOT。
"""

__all__ = ["__version__"]

__version__ = "2.111.0"
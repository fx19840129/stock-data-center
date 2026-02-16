"""
Tushare API utilities.
"""

import tushare as ts
from typing import Optional

def get_pro_api(token: Optional[str], http_url: Optional[str] = None):
    """
    统一封装的 Tushare Pro API 初始化方法。
    支持手动注入 token 和自定义 HTTP URL（用于代理/私有部署）。
    """
    if not token:
        print("Error: Tushare token is required.")
        return None
    
    try:
        # 1. 基础初始化
        ts.set_token(token)
        pro = ts.pro_api(token)
        
        # 2. 强行注入私有属性（参考老项目的特殊配置）
        # 这种方式可以确保即便 Tushare SDK 更新，手动设置的 Token 和 URL 依然生效
        pro._DataApi__token = token
        
        if http_url:
            pro._DataApi__http_url = http_url
            print(f"Tushare API initialized with custom URL: {http_url}")
        else:
            print("Tushare API initialized with default settings.")
            
        return pro
    except Exception as e:
        print(f"Error initializing Tushare API: {e}")
        return None

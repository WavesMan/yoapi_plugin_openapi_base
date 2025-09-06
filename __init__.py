"""
yoapi_plugin_openapi_base - WaveYo-API 插件
提供OpenAPI基础功能，支持其他基于OpenAPI规范的HTTP API基础设施
"""

import os
from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI
from typing import Dict, Any, Optional

# 加载环境变量
env_path = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(env_path):
    load_dotenv(env_path)

# 全局服务实例
_log_service = None
_openapi_service = None

# 导入OpenAPI模块
from .openapi_service import OpenAPIService, OpenAPIConfig, get_openapi_service, register_openapi_service
from .openapi_utils import (
    openapi_operation, validate_response, api_key_auth, pagination_params,
    SuccessResponse, ErrorResponse, PaginatedResponse
)

router = APIRouter(prefix="/openapi_base", tags=["openapi_base"])

@router.get("/")
@openapi_operation(
    summary="获取OpenAPI基础插件状态",
    description="返回OpenAPI基础插件的基本信息和可用功能",
    responses={
        "200": {
            "description": "成功响应",
            "model": SuccessResponse
        }
    }
)
@validate_response(SuccessResponse)
async def root():
    """插件根端点 - 返回OpenAPI基础插件基本信息"""
    logger = _log_service.get_logger(__name__) if _log_service else None
    if logger:
        logger.info("OpenAPI基础插件端点被调用")
    
    return SuccessResponse(
        message="Hello from yoapi_plugin_openapi_base",
        data={
            "plugin": "openapi_base",
            "version": "0.1.0",
            "description": "OpenAPI基础功能插件，提供标准化的API文档和响应格式",
            "features": [
                "OpenAPI规范生成",
                "标准响应模型",
                "API认证支持",
                "分页工具",
                "验证装饰器"
            ]
        }
    )

@router.get("/info")
@openapi_operation(
    summary="获取OpenAPI配置信息",
    description="返回当前OpenAPI服务的配置信息",
    tags=["openapi"]
)
@validate_response(SuccessResponse)
async def get_openapi_info():
    """获取OpenAPI配置信息"""
    if _openapi_service:
        return SuccessResponse(
            message="OpenAPI配置信息获取成功",
            data={
                "title": _openapi_service.config.title,
                "version": _openapi_service.config.version,
                "description": _openapi_service.config.description,
                "contact": _openapi_service.config.contact,
                "license_info": _openapi_service.config.license_info,
                "servers": _openapi_service.config.servers
            }
        )
    return ErrorResponse(error="OpenAPI服务未初始化", message="OpenAPI服务尚未初始化")

def register(app: FastAPI, **dependencies) -> Dict[str, Any]:
    """
    插件注册函数
    初始化OpenAPI基础服务
    
    Returns:
        注册的服务字典，包含openapi_service供其他插件使用
    """
    global _log_service, _openapi_service
    
    # 通过依赖注入获取日志服务
    _log_service = dependencies.get('log_service')
    if _log_service is None:
        raise RuntimeError("日志服务依赖未找到")
    
    logger = _log_service.get_logger(__name__)
    
    try:
        # 初始化OpenAPI服务
        openapi_config = OpenAPIConfig(
            title="WaveYo-API OpenAPI基础服务",
            version="0.1.0",
            description="OpenAPI基础功能插件，提供标准化的API文档、响应格式和工具函数"
        )
        _openapi_service = register_openapi_service(openapi_config)
        
        # 注册路由到OpenAPI服务
        _openapi_service.register_router(router)
        
        # 注册标准响应模型
        from .openapi_utils import SuccessResponse, ErrorResponse, PaginatedResponse
        _openapi_service.register_model("SuccessResponse", SuccessResponse)
        _openapi_service.register_model("ErrorResponse", ErrorResponse)
        _openapi_service.register_model("PaginatedResponse", PaginatedResponse)
        
        # 包含路由
        app.include_router(router)
        
        logger.info("插件 yoapi_plugin_openapi_base 已成功注册")
        logger.info("OpenAPI基础服务已初始化，可供其他插件调用")
                
        # 返回注册的服务供其他插件使用
        return {
            "openapi_service": _openapi_service,
            "openapi_utils": {
                "openapi_operation": openapi_operation,
                "validate_response": validate_response,
                "api_key_auth": api_key_auth,
                "pagination_params": pagination_params
            }
        }
        
    except Exception as e:
        logger.error(f"插件注册失败: {e}")
        raise

# 导出OpenAPI相关功能供其他插件直接导入
__all__ = [
    'OpenAPIService', 'OpenAPIConfig', 'get_openapi_service',
    'openapi_operation', 'validate_response', 'api_key_auth', 'pagination_params',
    'SuccessResponse', 'ErrorResponse', 'PaginatedResponse'
]

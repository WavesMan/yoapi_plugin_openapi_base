"""
OpenAPI核心服务模块
提供OpenAPI规范生成和管理功能，供其他插件调用
"""

from typing import Dict, List, Any, Optional, Type
from fastapi import APIRouter, FastAPI
from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel
import inspect
import json

class OpenAPIConfig(BaseModel):
    """OpenAPI配置模型"""
    title: str = "WaveYo-API"
    version: str = "0.1.0"
    description: str = "WaveYo-API OpenAPI规范"
    contact: Optional[Dict[str, str]] = None
    license_info: Optional[Dict[str, str]] = None
    servers: List[Dict[str, str]] = [{"url": "/", "description": "本地服务器"}]

class OpenAPIResponse(BaseModel):
    """标准OpenAPI响应模型"""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    message: Optional[str] = None

class OpenAPIService:
    """OpenAPI核心服务类"""
    
    def __init__(self, config: Optional[OpenAPIConfig] = None):
        self.config = config or OpenAPIConfig()
        self._registered_routers: List[APIRouter] = []
        self._custom_schemas: Dict[str, Type[BaseModel]] = {}
    
    def register_router(self, router: APIRouter) -> None:
        """注册路由到OpenAPI服务"""
        self._registered_routers.append(router)
    
    def register_model(self, name: str, model: Type[BaseModel]) -> None:
        """注册自定义模型到OpenAPI"""
        self._custom_schemas[name] = model
    
    def generate_openapi_schema(self, app: FastAPI) -> Dict[str, Any]:
        """生成OpenAPI规范"""
        # 获取基础OpenAPI schema
        openapi_schema = get_openapi(
            title=self.config.title,
            version=self.config.version,
            description=self.config.description,
            routes=app.routes,
        )
        
        # 添加自定义配置
        if self.config.contact:
            openapi_schema["info"]["contact"] = self.config.contact
        if self.config.license_info:
            openapi_schema["info"]["license"] = self.config.license_info
        if self.config.servers:
            openapi_schema["servers"] = self.config.servers
        
        # 添加自定义组件
        if self._custom_schemas:
            if "components" not in openapi_schema:
                openapi_schema["components"] = {}
            if "schemas" not in openapi_schema["components"]:
                openapi_schema["components"]["schemas"] = {}
            
            for name, model in self._custom_schemas.items():
                openapi_schema["components"]["schemas"][name] = model.schema()
        
        return openapi_schema
    
    def get_openapi_json(self, app: FastAPI) -> str:
        """获取OpenAPI规范的JSON字符串"""
        schema = self.generate_openapi_schema(app)
        return json.dumps(schema, indent=2, ensure_ascii=False)
    
    def create_error_response(self, error_message: str, status_code: int = 400) -> Dict[str, Any]:
        """创建标准错误响应"""
        return {
            "success": False,
            "error": error_message,
            "message": f"操作失败: {error_message}",
            "status_code": status_code
        }
    
    def create_success_response(self, data: Any = None, message: str = "操作成功") -> Dict[str, Any]:
        """创建标准成功响应"""
        return {
            "success": True,
            "data": data,
            "message": message
        }

# 全局OpenAPI服务实例
_openapi_service = None

def get_openapi_service() -> OpenAPIService:
    """获取OpenAPI服务实例"""
    global _openapi_service
    if _openapi_service is None:
        _openapi_service = OpenAPIService()
    return _openapi_service

def register_openapi_service(config: Optional[OpenAPIConfig] = None) -> OpenAPIService:
    """注册OpenAPI服务"""
    global _openapi_service
    _openapi_service = OpenAPIService(config)
    return _openapi_service

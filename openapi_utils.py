"""
OpenAPI工具模块
提供装饰器和辅助函数，简化OpenAPI集成
"""

from typing import Callable, Any, Dict, List, Optional, Type, Generic, TypeVar
from functools import wraps
from fastapi import Depends, HTTPException, status
from fastapi.params import Param
from fastapi.routing import APIRoute
from pydantic import BaseModel, Field
import inspect

# 定义泛型类型变量
T = TypeVar('T')
D = TypeVar('D')

def openapi_operation(
    summary: str = None,
    description: str = None,
    tags: List[str] = None,
    responses: Dict[str, Any] = None,
    deprecated: bool = None,
    parameters: List[Dict[str, Any]] = None,
    security: List[Dict[str, Any]] = None,
    requestBody: Dict[str, Any] = None
):
    """
    OpenAPI操作装饰器，为路由添加详细的OpenAPI文档
    
    Args:
        summary: 操作摘要
        description: 操作详细描述
        tags: 操作标签
        responses: 自定义响应定义
        deprecated: 是否已弃用
        parameters: 自定义参数定义
        security: 安全方案定义
        requestBody: 请求体定义
    """
    def decorator(func: Callable) -> Callable:
        # 获取函数的文档字符串作为默认描述
        if description is None and func.__doc__:
            func.__doc__ = func.__doc__.strip()
        
        # 设置OpenAPI元数据
        if not hasattr(func, '__openapi_extra__'):
            func.__openapi_extra__ = {}
        
        if summary:
            func.__openapi_extra__['summary'] = summary
        if description:
            func.__openapi_extra__['description'] = description
        if tags:
            func.__openapi_extra__['tags'] = tags
        if responses:
            func.__openapi_extra__['responses'] = responses
        if deprecated is not None:
            func.__openapi_extra__['deprecated'] = deprecated
        if parameters:
            func.__openapi_extra__['parameters'] = parameters
        if security:
            func.__openapi_extra__['security'] = security
        if requestBody:
            func.__openapi_extra__['requestBody'] = requestBody
        
        return func
    return decorator

def validate_response(model: Type[BaseModel] = None, status_code: int = 200):
    """
    响应验证装饰器，确保响应符合指定的模型
    
    Args:
        model: 响应模型类
        status_code: HTTP状态码
    """
    def decorator(func: Callable) -> Callable:
        if not hasattr(func, '__openapi_extra__'):
            func.__openapi_extra__ = {}
        
        if model:
            # 设置响应模型
            func.__openapi_extra__.setdefault('responses', {})
            func.__openapi_extra__['responses'][str(status_code)] = {
                'description': '成功响应',
                'model': model
            }
        
        @wraps(func)
        async def wrapper(*args, **kwargs):
            result = await func(*args, **kwargs)
            
            # 如果指定了模型，验证响应
            if model and not isinstance(result, model):
                try:
                    # 尝试将结果转换为模型实例
                    if isinstance(result, dict):
                        return model(**result)
                    else:
                        return model(result)
                except Exception as e:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=f"响应验证失败: {str(e)}"
                    )
            
            return result
        
        return wrapper
    return decorator

def api_key_auth(api_key: str = Depends(lambda: None)) -> str:
    """
    API密钥认证依赖
    
    Args:
        api_key: API密钥（从Header获取）
    
    Returns:
        验证后的API密钥
    
    Raises:
        HTTPException: 认证失败
    """
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API密钥必填",
            headers={"WWW-Authenticate": "APIKey"}
        )
    
    # 这里可以添加更复杂的API密钥验证逻辑
    # 例如检查数据库或环境变量中的有效密钥
    
    return api_key

def pagination_params(
    page: int = Field(1, ge=1, description="页码"),
    page_size: int = Field(20, ge=1, le=100, description="每页数量")
) -> Dict[str, int]:
    """
    分页参数依赖
    
    Returns:
        包含分页参数的字典
    """
    return {"page": page, "page_size": page_size}

class PaginatedResponse(BaseModel, Generic[T]):
    """分页响应模型"""
    success: bool = True
    data: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int
    
    @classmethod
    def create(cls, data: List[T], total: int, page: int, page_size: int):
        """创建分页响应"""
        total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
        return cls(
            data=data,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )

def create_openapi_tags(tags: List[str]) -> List[Dict[str, str]]:
    """
    创建OpenAPI标签定义
    
    Args:
        tags: 标签名称列表
    
    Returns:
        OpenAPI标签定义
    """
    return [{"name": tag, "description": f"{tag}相关API"} for tag in tags]

def extract_openapi_info_from_docstring(docstring: str) -> Dict[str, str]:
    """
    从文档字符串提取OpenAPI信息
    
    Args:
        docstring: 函数的文档字符串
    
    Returns:
        包含摘要和描述的字典
    """
    if not docstring:
        return {}
    
    lines = docstring.strip().split('\n')
    summary = lines[0].strip() if lines else ""
    
    description = ""
    if len(lines) > 1:
        description = '\n'.join(line.strip() for line in lines[1:] if line.strip())
    
    return {
        "summary": summary,
        "description": description
    }

# 常用响应模型
class SuccessResponse(BaseModel, Generic[T]):
    """成功响应模型"""
    success: bool = True
    message: str = "操作成功"
    data: Optional[T] = None

class ErrorResponse(BaseModel, Generic[D]):
    """错误响应模型"""
    success: bool = False
    error: str
    message: str
    code: Optional[int] = None
    details: Optional[D] = None

class ValidationErrorResponse(BaseModel):
    """验证错误响应模型"""
    success: bool = False
    error: str = "验证失败"
    details: List[Dict[str, Any]]

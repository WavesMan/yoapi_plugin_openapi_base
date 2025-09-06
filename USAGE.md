# OpenAPI基础插件使用指南

## 📋 目录

- [基础使用](#-基础使用)
- [OpenAPI服务](#-openapi服务)
- [装饰器使用](#-装饰器使用)
- [响应模型](#-响应模型)
- [认证和分页](#-认证和分页)
- [高级功能](#-高级功能)
- [最佳实践](#-最佳实践)

## 🎯 基础使用

### 导入方式

#### 方式一：直接导入（推荐）
```python
from yoapi_plugin_openapi_base import (
    OpenAPIService, OpenAPIConfig,
    openapi_operation, validate_response,
    SuccessResponse, ErrorResponse, PaginatedResponse,
    api_key_auth, pagination_params
)
```

#### 方式二：模块导入
```python
from yoapi_plugin_openapi_base.openapi_service import OpenAPIService, OpenAPIConfig
from yoapi_plugin_openapi_base.openapi_utils import (
    openapi_operation, validate_response,
    SuccessResponse, ErrorResponse, PaginatedResponse,
    api_key_auth, pagination_params
)
```

#### 方式三：依赖注入
```python
def register(app, **dependencies):
    # 获取OpenAPI服务
    openapi_service = dependencies.get('openapi_service')
    openapi_utils = dependencies.get('openapi_utils', {})
    
    # 使用工具函数
    op_operation = openapi_utils.get('openapi_operation')
    val_response = openapi_utils.get('validate_response')
```

## 🛠️ OpenAPI服务

### 服务初始化

```python
# 基本初始化
from yoapi_plugin_openapi_base import OpenAPIService, OpenAPIConfig

# 使用默认配置
service = OpenAPIService()

# 使用自定义配置
config = OpenAPIConfig(
    title="我的API服务",
    version="0.1.0",
    description="自定义API服务描述",
    contact={"name": "技术支持", "email": "support@example.com"},
    license_info={"name": "MIT", "url": "https://opensource.org/licenses/MIT"},
    servers=[{"url": "/api/v1", "description": "API v1 端点"}]
)
service = OpenAPIService(config)
```

### 模型注册

```python
from pydantic import BaseModel
from datetime import datetime

class UserCreate(BaseModel):
    username: str
    email: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    created_at: datetime

# 注册模型到OpenAPI
service.register_model("UserCreate", UserCreate)
service.register_model("UserResponse", UserResponse)
```

### 路由注册

```python
from fastapi import APIRouter

router = APIRouter(prefix="/users", tags=["users"])

@router.get("/")
async def get_users():
    return {"users": []}

# 注册路由到OpenAPI服务
service.register_router(router)
```

## 🎨 装饰器使用

### @openapi_operation 装饰器

```python
from fastapi import APIRouter, Depends
from yoapi_plugin_openapi_base import openapi_operation, validate_response, SuccessResponse

router = APIRouter(prefix="/products", tags=["products"])

@router.get("/")
@openapi_operation(
    summary="获取产品列表",
    description="返回分页的产品列表，支持搜索和过滤",
    tags=["products", "inventory"],
    responses={
        "200": {"description": "成功获取产品列表", "model": SuccessResponse},
        "400": {"description": "参数验证失败"},
        "500": {"description": "服务器内部错误"}
    },
    deprecated=False
)
@validate_response(SuccessResponse)
async def get_products():
    """
    获取所有产品的详细信息
    
    支持分页和搜索功能，返回标准化的产品列表
    """
    return SuccessResponse(
        data={"products": [], "total": 0},
        message="产品列表获取成功"
    )
```

### @validate_response 装饰器

```python
from yoapi_plugin_openapi_base import validate_response, SuccessResponse, ErrorResponse

@router.post("/products")
@openapi_operation(summary="创建新产品")
@validate_response(SuccessResponse, status_code=201)  # 自定义状态码
async def create_product(product_data: dict):
    try:
        # 业务逻辑
        new_product = create_product_in_db(product_data)
        return SuccessResponse(
            data=new_product,
            message="产品创建成功",
            status_code=201
        )
    except Exception as e:
        return ErrorResponse(
            error=str(e),
            message="产品创建失败",
            code=500
        )
```

## 📦 响应模型

### SuccessResponse 使用

```python
from yoapi_plugin_openapi_base import SuccessResponse

# 基本使用
response = SuccessResponse(message="操作成功")

# 带数据
response = SuccessResponse(
    data={"id": 1, "name": "测试产品"},
    message="产品获取成功"
)

# 自定义状态码
response = SuccessResponse(
    data={"created": True},
    message="资源创建成功",
    status_code=201
)
```

### ErrorResponse 使用

```python
from yoapi_plugin_openapi_base import ErrorResponse

# 基本错误
response = ErrorResponse(
    error="资源未找到",
    message="请求的资源不存在"
)

# 带错误码
response = ErrorResponse(
    error="验证失败",
    message="输入参数验证失败",
    code=400
)

# 详细错误信息
response = ErrorResponse(
    error="数据库错误",
    message="无法连接到数据库",
    code=503,
    details={"database": "mysql", "error_code": "CONNECTION_TIMEOUT"}
)
```

### PaginatedResponse 使用

```python
from yoapi_plugin_openapi_base import PaginatedResponse

# 创建分页响应
data = [{"id": i, "name": f"Item {i}"} for i in range(1, 21)]
total_items = 100
page = 2
page_size = 20

response = PaginatedResponse.create(
    data=data,
    total=total_items,
    page=page,
    page_size=page_size
)

# 响应格式
{
    "success": true,
    "data": [...],          # 当前页数据
    "total": 100,           # 总记录数
    "page": 2,              # 当前页码
    "page_size": 20,        # 每页数量
    "total_pages": 5        # 总页数
}
```

## 🔐 认证和分页

### API密钥认证

```python
from fastapi import Depends, HTTPException
from yoapi_plugin_openapi_base import api_key_auth, SuccessResponse

@router.get("/secure-data")
@openapi_operation(summary="获取安全数据")
@validate_response(SuccessResponse)
async def get_secure_data(api_key: str = Depends(api_key_auth)):
    """
    需要API密钥认证的端点
    
    Header中需要包含: X-API-Key: your_api_key_here
    """
    # 验证逻辑（可自定义）
    if not is_valid_api_key(api_key):
        raise HTTPException(status_code=401, detail="无效的API密钥")
    
    return SuccessResponse(
        data={"secure": "data"},
        message="安全数据获取成功"
    )
```

### 分页参数

```python
from fastapi import Depends
from yoapi_plugin_openapi_base import pagination_params, PaginatedResponse

@router.get("/items")
@openapi_operation(summary="获取分页项目列表")
@validate_response(PaginatedResponse)
async def get_items(pagination: dict = Depends(pagination_params)):
    page = pagination["page"]
    page_size = pagination["page_size"]
    
    # 业务逻辑 - 获取分页数据
    items, total = get_items_from_db(page, page_size)
    
    return PaginatedResponse.create(
        data=items,
        total=total,
        page=page,
        page_size=page_size
    )
```

### 自定义分页参数

```python
from fastapi import Query
from pydantic import Field

def custom_pagination(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(50, ge=1, le=200, description="每页数量"),
    sort: str = Query("created_at", description="排序字段")
):
    return {
        "page": page,
        "size": size,
        "sort": sort,
        "offset": (page - 1) * size
    }
```

## 🚀 高级功能

### 自定义OpenAPI配置

```python
from yoapi_plugin_openapi_base import OpenAPIConfig, OpenAPIService

# 完整配置示例
config = OpenAPIConfig(
    title="企业API平台",
    version="2.1.0",
    description="""
    # 企业级API平台
    
    提供完整的RESTful API服务，包含：
    - 用户管理
    - 产品目录
    - 订单系统
    - 支付集成
    """,
    contact={
        "name": "企业技术支持",
        "url": "https://support.example.com",
        "email": "api-support@example.com"
    },
    license_info={
        "name": "商业许可证",
        "url": "https://example.com/license"
    },
    servers=[
        {"url": "https://api.example.com", "description": "生产环境"},
        {"url": "https://staging-api.example.com", "description": "预发布环境"},
        {"url": "http://localhost:8000", "description": "开发环境"}
    ],
    terms_of_service="https://example.com/terms",
    external_docs={
        "description": "API文档",
        "url": "https://docs.example.com"
    }
)

service = OpenAPIService(config)
```

### 响应模型验证

```python
from pydantic import BaseModel, EmailStr
from datetime import datetime

class UserDetail(BaseModel):
    id: int
    username: str
    email: EmailStr
    created_at: datetime
    is_active: bool = True

@router.get("/users/{user_id}")
@openapi_operation(summary="获取用户详情")
@validate_response(SuccessResponse)  # 外层响应包装
async def get_user_detail(user_id: int):
    user = get_user_from_db(user_id)
    
    # 手动验证和转换
    user_detail = UserDetail(**user.__dict__)
    
    return SuccessResponse(
        data=user_detail,
        message="用户详情获取成功"
    )
```

### 错误处理中间件

```python
from fastapi import Request
from fastapi.responses import JSONResponse
from yoapi_plugin_openapi_base import ErrorResponse

async def global_error_handler(request: Request, exc: Exception):
    """全局错误处理中间件"""
    if isinstance(exc, HTTPException):
        error_response = ErrorResponse(
            error=exc.detail,
            message=f"HTTP错误: {exc.detail}",
            code=exc.status_code
        )
    else:
        error_response = ErrorResponse(
            error="服务器内部错误",
            message="处理请求时发生意外错误",
            code=500
        )
    
    return JSONResponse(
        status_code=error_response.code or 500,
        content=error_response.dict()
    )
```

## 📝 最佳实践

### 1. 统一的响应格式

```python
# 所有API端点都使用标准响应模型
@router.get("/data")
@validate_response(SuccessResponse)
async def get_data():
    return SuccessResponse(data={}, message="成功")

@router.post("/data")
@validate_response(SuccessResponse, status_code=201)
async def create_data():
    return SuccessResponse(data={}, message="创建成功", status_code=201)
```

### 2. 详细的OpenAPI文档

```python
@router.put("/items/{item_id}")
@openapi_operation(
    summary="更新项目",
    description="""
    ## 更新项目信息
    
    支持更新项目的以下字段：
    - name: 项目名称
    - description: 项目描述
    - status: 项目状态
    
    ### 权限要求
    - 需要项目编辑权限
    - API密钥认证
    """,
    tags=["items", "management"],
    responses={
        "200": {"description": "项目更新成功"},
        "404": {"description": "项目不存在"},
        "403": {"description": "权限不足"}
    }
)
@validate_response(SuccessResponse)
async def update_item(item_id: int, item_data: dict):
    # 业务逻辑
    pass
```

### 3. 合理的错误处理

```python
from fastapi import HTTPException

@router.delete("/items/{item_id}")
@openapi_operation(summary="删除项目")
@validate_response(SuccessResponse)
async def delete_item(item_id: int):
    try:
        item = get_item(item_id)
        if not item:
            raise HTTPException(status_code=404, detail="项目不存在")
        
        if not can_delete_item(item):
            raise HTTPException(status_code=403, detail="无权删除此项目")
        
        delete_item_from_db(item_id)
        return SuccessResponse(message="项目删除成功")
        
    except HTTPException:
        raise
    except Exception as e:
        # 记录日志但返回用户友好的错误信息
        logger.error(f"删除项目失败: {e}")
        raise HTTPException(status_code=500, detail="删除项目时发生错误")
```

### 4. 性能优化

```python
# 延迟加载服务实例
def get_openapi_service():
    global _openapi_service
    if _openapi_service is None:
        _openapi_service = OpenAPIService()
    return _openapi_service

# 批量注册模型
def register_models(service: OpenAPIService):
    models = {
        "User": User,
        "Product": Product,
        "Order": Order,
        "Category": Category
    }
    
    for name, model in models.items():
        service.register_model(name, model)
```

## 🔧 故障排除

### 常见问题

1. **导入错误**: 确保插件已正确安装和加载
2. **依赖缺失**: 检查 requirements.txt 中的依赖
3. **配置错误**: 验证 .env 文件格式正确
4. **服务未初始化**: 确保在 register 函数中正确获取服务

### 调试技巧

```python
# 启用详细日志
import logging
logging.basicConfig(level=logging.DEBUG)

# 检查服务状态
def check_service_status(service: OpenAPIService):
    print(f"服务配置: {service.config}")
    print(f"注册路由数: {len(service._registered_routers)}")
    print(f"注册模型数: {len(service._custom_schemas)}")
```

---

*最后更新: 2025-09-06*  
*版本: 0.1.0*

# OpenAPI基础插件 API 参考

## 📋 目录

- [OpenAPIService](#openapiservice)
- [OpenAPIConfig](#openapiconfig)
- [装饰器](#装饰器)
- [响应模型](#响应模型)
- [工具函数](#工具函数)
- [依赖注入](#依赖注入)

## OpenAPIService

OpenAPI核心服务类，负责OpenAPI规范的生成和管理。

### 类定义
```python
class OpenAPIService:
    def __init__(self, config: Optional[OpenAPIConfig] = None)
```

### 构造函数参数

| 参数 | 类型 | 描述 | 默认值 |
|------|------|------|--------|
| config | OpenAPIConfig | OpenAPI配置对象 | None |

### 方法

#### register_router
```python
def register_router(self, router: APIRouter) -> None
```
注册FastAPI路由到OpenAPI服务。

**参数:**
- `router` (APIRouter): 要注册的FastAPI路由

**示例:**
```python
router = APIRouter(prefix="/api", tags=["api"])
service.register_router(router)
```

#### register_model
```python
def register_model(self, name: str, model: Type[BaseModel]) -> None
```
注册Pydantic模型到OpenAPI规范。

**参数:**
- `name` (str): 模型在OpenAPI中的名称
- `model` (Type[BaseModel]): Pydantic模型类

**示例:**
```python
class User(BaseModel):
    id: int
    name: str

service.register_model("User", User)
```

#### generate_openapi_schema
```python
def generate_openapi_schema(self, app: FastAPI) -> Dict[str, Any]
```
生成完整的OpenAPI规范。

**参数:**
- `app` (FastAPI): FastAPI应用实例

**返回:**
- `Dict[str, Any]`: OpenAPI规范字典

**示例:**
```python
schema = service.generate_openapi_schema(app)
```

#### get_openapi_json
```python
def get_openapi_json(self, app: FastAPI) -> str
```
获取OpenAPI规范的JSON字符串。

**参数:**
- `app` (FastAPI): FastAPI应用实例

**返回:**
- `str`: JSON格式的OpenAPI规范

**示例:**
```python
json_schema = service.get_openapi_json(app)
```

#### create_error_response
```python
def create_error_response(self, error_message: str, status_code: int = 400) -> Dict[str, Any]
```
创建标准错误响应。

**参数:**
- `error_message` (str): 错误消息
- `status_code` (int): HTTP状态码，默认400

**返回:**
- `Dict[str, Any]`: 错误响应字典

**示例:**
```python
error_response = service.create_error_response("资源未找到", 404)
```

#### create_success_response
```python
def create_success_response(self, data: Any = None, message: str = "操作成功") -> Dict[str, Any]
```
创建标准成功响应。

**参数:**
- `data` (Any): 响应数据
- `message` (str): 成功消息，默认"操作成功"

**返回:**
- `Dict[str, Any]`: 成功响应字典

**示例:**
```python
success_response = service.create_success_response(
    data={"id": 1, "name": "测试"},
    message="创建成功"
)
```

### 属性

| 属性 | 类型 | 描述 |
|------|------|------|
| config | OpenAPIConfig | OpenAPI配置对象 |
| _registered_routers | List[APIRouter] | 已注册的路由列表 |
| _custom_schemas | Dict[str, Type[BaseModel]] | 已注册的模型字典 |

## OpenAPIConfig

OpenAPI配置模型，用于配置OpenAPI文档的元数据。

### 类定义
```python
class OpenAPIConfig(BaseModel):
    title: str = "WaveYo-API"
    version: str = "0.1.0"
    description: str = "WaveYo-API OpenAPI规范"
    contact: Optional[Dict[str, str]] = None
    license_info: Optional[Dict[str, str]] = None
    servers: List[Dict[str, str]] = [{"url": "/", "description": "本地服务器"}]
```

### 字段说明

| 字段 | 类型 | 描述 | 默认值 |
|------|------|------|--------|
| title | str | API标题 | "WaveYo-API" |
| version | str | API版本 | "0.1.0" |
| description | str | API描述 | "WaveYo-API OpenAPI规范" |
| contact | Optional[Dict[str, str]] | 联系信息 | None |
| license_info | Optional[Dict[str, str]] | 许可证信息 | None |
| servers | List[Dict[str, str]] | 服务器列表 | [{"url": "/", "description": "本地服务器"}] |

### 示例
```python
config = OpenAPIConfig(
    title="我的API",
    version="0.1.0",
    description="这是我的API服务",
    contact={
        "name": "技术支持",
        "email": "support@example.com",
        "url": "https://example.com"
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT"
    },
    servers=[
        {"url": "https://api.example.com", "description": "生产环境"},
        {"url": "https://staging.example.com", "description": "预发布环境"}
    ]
)
```

## 装饰器

### @openapi_operation

为FastAPI路由添加详细的OpenAPI文档。

```python
def openapi_operation(
    summary: str = None,
    description: str = None,
    tags: List[str] = None,
    responses: Dict[str, Any] = None,
    deprecated: bool = None
) -> Callable
```

**参数:**
- `summary` (str): 操作摘要
- `description` (str): 操作详细描述
- `tags` (List[str]): 操作标签列表
- `responses` (Dict[str, Any]): 自定义响应定义
- `deprecated` (bool): 是否已弃用

**示例:**
```python
@router.get("/items")
@openapi_operation(
    summary="获取项目列表",
    description="返回所有项目的列表",
    tags=["items", "inventory"],
    responses={
        "200": {"description": "成功获取项目列表"},
        "500": {"description": "服务器错误"}
    }
)
async def get_items():
    return {"items": []}
```

### @validate_response

验证响应是否符合指定的模型。

```python
def validate_response(model: Type[BaseModel] = None, status_code: int = 200) -> Callable
```

**参数:**
- `model` (Type[BaseModel]): 响应模型类
- `status_code` (int): HTTP状态码，默认200

**示例:**
```python
@router.get("/users")
@validate_response(SuccessResponse)
async def get_users():
    return SuccessResponse(data=[], message="成功")
```

## 响应模型

### SuccessResponse

成功响应模型。

```python
class SuccessResponse(BaseModel):
    success: bool = True
    message: str = "操作成功"
    data: Optional[Any] = None
```

**字段:**
- `success` (bool): 是否成功，总是True
- `message` (str): 成功消息
- `data` (Any): 响应数据

### ErrorResponse

错误响应模型。

```python
class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    message: str
    code: Optional[int] = None
```

**字段:**
- `success` (bool): 是否成功，总是False
- `error` (str): 错误描述
- `message` (str): 错误消息
- `code` (Optional[int]): 错误代码

### PaginatedResponse

分页响应模型。

```python
class PaginatedResponse(BaseModel):
    success: bool = True
    data: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int
```

**字段:**
- `success` (bool): 是否成功
- `data` (List[Any]): 当前页数据
- `total` (int): 总记录数
- `page` (int): 当前页码
- `page_size` (int): 每页数量
- `total_pages` (int): 总页数

**类方法:**
- `create(data: List[Any], total: int, page: int, page_size: int) -> PaginatedResponse`

## 工具函数

### api_key_auth

API密钥认证依赖函数。

```python
def api_key_auth(api_key: str = Depends(lambda: None)) -> str
```

**参数:**
- `api_key` (str): 从Header获取的API密钥

**返回:**
- `str`: 验证后的API密钥

**异常:**
- `HTTPException`: 401状态码，当API密钥缺失时

**示例:**
```python
@router.get("/secure")
async def secure_endpoint(api_key: str = Depends(api_key_auth)):
    return {"message": "认证成功"}
```

### pagination_params

分页参数依赖函数。

```python
def pagination_params(
    page: int = Field(1, ge=1, description="页码"),
    page_size: int = Field(20, ge=1, le=100, description="每页数量")
) -> Dict[str, int]
```

**参数:**
- `page` (int): 页码，默认1，最小1
- `page_size` (int): 每页数量，默认20，范围1-100

**返回:**
- `Dict[str, int]`: 包含分页参数的字典

**示例:**
```python
@router.get("/items")
async def get_items(pagination: dict = Depends(pagination_params)):
    page = pagination["page"]
    size = pagination["page_size"]
    # 业务逻辑
```

### create_openapi_tags

创建OpenAPI标签定义。

```python
def create_openapi_tags(tags: List[str]) -> List[Dict[str, str]]
```

**参数:**
- `tags` (List[str]): 标签名称列表

**返回:**
- `List[Dict[str, str]]`: OpenAPI标签定义列表

**示例:**
```python
tags = create_openapi_tags(["users", "products"])
# 返回: [{"name": "users", "description": "users相关API"}, ...]
```

### extract_openapi_info_from_docstring

从文档字符串提取OpenAPI信息。

```python
def extract_openapi_info_from_docstring(docstring: str) -> Dict[str, str]
```

**参数:**
- `docstring` (str): 函数的文档字符串

**返回:**
- `Dict[str, str]`: 包含摘要和描述的字典

## 依赖注入

### 获取服务

在插件注册函数中通过依赖注入获取OpenAPI服务：

```python
def register(app, **dependencies):
    # 获取OpenAPI服务实例
    openapi_service = dependencies.get('openapi_service')
    
    # 获取工具函数字典
    openapi_utils = dependencies.get('openapi_utils', {})
    
    # 使用具体的工具函数
    openapi_operation_func = openapi_utils.get('openapi_operation')
    validate_response_func = openapi_utils.get('validate_response')
```

### 提供的服务

插件注册后提供以下服务：

| 服务名称 | 类型 | 描述 |
|----------|------|------|
| openapi_service | OpenAPIService | OpenAPI服务实例 |
| openapi_utils | Dict[str, Callable] | 工具函数字典 |

### 工具函数字典内容

openapi_utils字典包含以下工具函数：

| 键名 | 函数 | 描述 |
|------|------|------|
| openapi_operation | `openapi_operation` | OpenAPI操作装饰器 |
| validate_response | `validate_response` | 响应验证装饰器 |
| api_key_auth | `api_key_auth` | API密钥认证 |
| pagination_params | `pagination_params` | 分页参数 |

## 全局函数

### get_openapi_service

获取全局OpenAPI服务实例。

```python
def get_openapi_service() -> OpenAPIService
```

**返回:**
- `OpenAPIService`: 全局OpenAPI服务实例

**示例:**
```python
service = get_openapi_service()
```

### register_openapi_service

注册全局OpenAPI服务。

```python
def register_openapi_service(config: Optional[OpenAPIConfig] = None) -> OpenAPIService
```

**参数:**
- `config` (Optional[OpenAPIConfig]): OpenAPI配置

**返回:**
- `OpenAPIService`: 注册的OpenAPI服务实例

**示例:**
```python
service = register_openapi_service(OpenAPIConfig(
    title="自定义API",
    version="0.1.0"
))
```

## 导出列表

插件导出的主要功能：

```python
__all__ = [
    'OpenAPIService', 'OpenAPIConfig', 'get_openapi_service',
    'openapi_operation', 'validate_response', 'api_key_auth', 'pagination_params',
    'SuccessResponse', 'ErrorResponse', 'PaginatedResponse'
]
```

---

*最后更新: 2025-09-06*  
*版本: 0.1.0*

# yoapi_plugin_openapi_base

WaveYo-API OpenAPI基础功能插件

## 📖 文档索引

- [快速开始](#-快速开始)
- [核心功能](#-核心功能) 
- [安装配置](#-安装配置)
- [详细使用指南](USAGE.md) - 完整的使用方法和示例
- [API参考文档](API_REFERENCE.md) - 完整的API接口说明
- [示例代码](EXAMPLES/) - 实际应用示例

## 🚀 快速开始

### 基本使用

```python
# 在其他插件中导入和使用OpenAPI功能
from yoapi_plugin_openapi_base import (
    OpenAPIService, openapi_operation, validate_response,
    SuccessResponse, ErrorResponse, api_key_auth
)

# 通过依赖注入获取OpenAPI服务
def register(app, **dependencies):
    openapi_service = dependencies.get('openapi_service')
    
    # 注册自定义模型
    openapi_service.register_model("UserModel", UserModel)
    
    # 使用OpenAPI装饰器创建标准化API
    @app.get("/users")
    @openapi_operation(summary="获取用户列表", tags=["users"])
    @validate_response(SuccessResponse)
    async def get_users():
        return SuccessResponse(data=[], message="用户列表获取成功")
```

### 响应格式示例

```python
# 成功响应
{
    "success": true,
    "message": "操作成功",
    "data": {...}
}

# 错误响应  
{
    "success": false,
    "error": "错误描述",
    "message": "操作失败: 错误描述",
    "code": 400
}
```

## 🎯 核心功能

### OpenAPI规范管理
- 自动生成OpenAPI/Swagger文档
- 支持自定义配置和元数据
- 模型注册和schema管理

### 标准化工具
- **装饰器**: `@openapi_operation`, `@validate_response`
- **认证**: API密钥认证依赖
- **分页**: 标准分页参数和响应
- **响应模型**: SuccessResponse, ErrorResponse, PaginatedResponse

### 插件集成
- 通过依赖注入提供服务
- 支持其他插件调用和扩展
- 统一的错误处理和日志记录

## ⚙️ 安装配置

### 环境变量配置

在插件目录下创建 `.env` 文件：

```env
# OpenAPI基础配置
OPENAPI_TITLE=WaveYo-API OpenAPI服务
OPENAPI_VERSION=0.1.0
OPENAPI_DESCRIPTION=提供标准化的OpenAPI文档和工具函数

# 可选配置
OPENAPI_CONTACT_NAME=技术支持
OPENAPI_CONTACT_EMAIL=support@example.com
OPENAPI_LICENSE_NAME=MIT
OPENAPI_SERVERS=[{"url": "/api", "description": "API服务器"}]
```

### 插件配置 (plugin.json)

```json
{
  "name": "yoapi_plugin_openapi_base",
  "version": "0.1.0",
  "description": "OpenAPI基础功能插件",
  "author": "WaveYo Team",
  "priority": 90,
  "dependencies": ["yoapi_plugin_log"],
  "tags": ["openapi", "api", "documentation"]
}
```

## 📋 API端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/openapi_base/` | GET | 获取插件状态和信息 |
| `/openapi_base/info` | GET | 获取OpenAPI配置信息 |

## 🔗 相关文档

- [详细使用指南](USAGE.md) - 完整的使用方法和代码示例
- [API参考文档](API_REFERENCE.md) - 所有类和函数的详细说明
- [示例代码](EXAMPLES/) - 实际应用场景示例

## 🛠️ 开发说明

### 优先级设置
此插件设置为高优先级（90），确保在其他API插件之前加载，为整个系统提供OpenAPI基础服务。

### 依赖管理
- **必需依赖**: `yoapi_plugin_log` (日志服务)
- **可选依赖**: 无
- **被依赖**: 其他API插件可以依赖此插件

### 服务提供
注册后提供以下服务供其他插件使用：
- `openapi_service`: OpenAPIService实例
- `openapi_utils`: 工具函数字典

---

*最后更新: 2025-09-06*  
*版本: 0.1.0*

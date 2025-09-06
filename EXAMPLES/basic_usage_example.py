"""
基础使用示例 - 展示如何快速集成和使用OpenAPI基础功能
"""

from fastapi import APIRouter, Depends
from typing import List, Optional
from pydantic import BaseModel

# 导入OpenAPI基础功能
import sys
import os

# 添加当前目录到Python路径，以便直接运行时可以导入模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 假设这是在其他插件中导入OpenAPI基础功能
from yoapi_plugin_openapi_base.openapi_service import OpenAPIService, OpenAPIConfig
from yoapi_plugin_openapi_base.openapi_utils import (
    openapi_operation, validate_response, SuccessResponse, ErrorResponse
)

# 示例数据模型
class UserCreate(BaseModel):
    username: str
    email: str
    age: Optional[int] = None

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    age: Optional[int] = None
    created_at: str

class UserListResponse(BaseModel):
    users: List[UserResponse]
    total: int
    page: int
    page_size: int

# 创建路由
router = APIRouter(prefix="/users", tags=["users"])

# 模拟用户数据存储
users_db = []
user_id_counter = 1

@router.post("/", response_model=SuccessResponse)
@openapi_operation(
    summary="创建用户",
    description="创建一个新用户并返回用户信息",
    tags=["users"]
)
async def create_user(user: UserCreate):
    """
    创建用户端点示例
    
    Args:
        user: 用户创建数据
        
    Returns:
        包含用户信息的成功响应
    """
    global user_id_counter
    
    # 模拟创建用户
    new_user = {
        "id": user_id_counter,
        "username": user.username,
        "email": user.email,
        "age": user.age,
        "created_at": "2024-01-01T00:00:00Z"
    }
    users_db.append(new_user)
    user_id_counter += 1
    
    return SuccessResponse(
        data=UserResponse(**new_user),
        message="用户创建成功"
    )

@router.get("/{user_id}", response_model=SuccessResponse)
@openapi_operation(
    summary="获取用户",
    description="根据用户ID获取用户信息",
    tags=["users"]
)
async def get_user(user_id: int):
    """
    获取用户端点示例
    
    Args:
        user_id: 用户ID
        
    Returns:
        包含用户信息的成功响应
    """
    user = next((u for u in users_db if u["id"] == user_id), None)
    if not user:
        return ErrorResponse(
            code="USER_NOT_FOUND",
            message=f"用户ID {user_id} 不存在"
        )
    
    return SuccessResponse(
        data=UserResponse(**user),
        message="用户信息获取成功"
    )

@router.get("/", response_model=SuccessResponse)
@openapi_operation(
    summary="获取用户列表",
    description="获取分页的用户列表",
    tags=["users"]
)
async def list_users(
    page: int = 1,
    page_size: int = 10,
    username: Optional[str] = None
):
    """
    用户列表端点示例
    
    Args:
        page: 页码
        page_size: 每页数量
        username: 用户名筛选（可选）
        
    Returns:
        包含用户列表的成功响应
    """
    # 筛选逻辑
    filtered_users = users_db
    if username:
        filtered_users = [u for u in users_db if username.lower() in u["username"].lower()]
    
    # 分页逻辑
    start = (page - 1) * page_size
    end = start + page_size
    paginated_users = filtered_users[start:end]
    
    return SuccessResponse(
        data=UserListResponse(
            users=[UserResponse(**user) for user in paginated_users],
            total=len(filtered_users),
            page=page,
            page_size=page_size
        ),
        message="用户列表获取成功"
    )

# 插件注册示例
def register_user_plugin(app, **dependencies):
    """
    用户插件注册函数示例
    
    Args:
        app: FastAPI应用实例
        **dependencies: 依赖注入的服务
    """
    # 获取OpenAPI服务（如果可用）
    openapi_service = dependencies.get('openapi_service')
    
    if openapi_service:
        # 注册自定义schema（可选）
        openapi_service.add_custom_schema("UserCreate", UserCreate.schema())
        openapi_service.add_custom_schema("UserResponse", UserResponse.schema())
    
    # 包含路由
    app.include_router(router)
    
    # 获取日志服务记录信息
    log_service = dependencies.get('log_service')
    if log_service:
        logger = log_service.get_logger(__name__)
        logger.info("用户插件已成功注册并集成OpenAPI功能")

if __name__ == "__main__":
    # 示例：快速测试
    import json
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    
    app = FastAPI()
    app.include_router(router)
    
    client = TestClient(app)
    
    # 测试创建用户
    response = client.post("/users/", json={
        "username": "testuser",
        "email": "test@example.com",
        "age": 25
    })
    print("创建用户响应:", response.json())
    
    # 测试获取用户
    response = client.get("/users/1")
    print("获取用户响应:", response.json())
    
    # 测试获取OpenAPI文档
    response = client.get("/openapi.json")
    print("OpenAPI文档已生成")

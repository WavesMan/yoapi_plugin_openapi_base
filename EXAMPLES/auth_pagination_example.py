"""
认证和分页示例 - 展示OpenAPI认证和分页功能的高级用法
"""

from fastapi import APIRouter, Depends, Query, Path, Header, HTTPException, status
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from datetime import datetime, timedelta
import jwt
from jwt.exceptions import JWTDecodeError
import secrets

# 假设这是在其他插件中导入OpenAPI基础功能
from yoapi_plugin_openapi_base.openapi_utils import (
    openapi_operation, validate_response, api_key_auth, 
    SuccessResponse, ErrorResponse, PaginatedResponse,
    create_pagination_links, get_pagination_params
)

# 示例数据模型
class UserLogin(BaseModel):
    username: str
    password: str

class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., regex=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = Field(None, max_length=100)

class UserProfile(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str]
    created_at: datetime
    last_login: Optional[datetime]

class BlogPostCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=10)
    tags: List[str] = Field(default_factory=list)
    is_published: bool = False

class BlogPostResponse(BaseModel):
    id: int
    title: str
    content: str
    tags: List[str]
    author_id: int
    author_name: str
    is_published: bool
    views: int
    likes: int
    created_at: datetime
    updated_at: datetime

class CommentCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=1000)
    post_id: int

class CommentResponse(BaseModel):
    id: int
    content: str
    author_id: int
    author_name: str
    post_id: int
    created_at: datetime

# 创建路由
router = APIRouter(prefix="/blog", tags=["blog"])

# 模拟数据存储
users_db = {}
posts_db = {}
comments_db = {}
user_id_counter = 1
post_id_counter = 1
comment_id_counter = 1

# JWT密钥（生产环境应该从环境变量获取）
JWT_SECRET = secrets.token_urlsafe(32)
JWT_ALGORITHM = "HS256"

# 认证依赖
async def get_current_user(token: str = Header(..., description="JWT令牌")):
    """
    获取当前用户 - JWT认证示例
    """
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise ErrorResponse(
                code="INVALID_TOKEN",
                message="无效的令牌",
                status_code=401
            )
        
        user = users_db.get(int(user_id))
        if not user:
            raise ErrorResponse(
                code="USER_NOT_FOUND",
                message="用户不存在",
                status_code=401
            )
        
        return user
    except JWTDecodeError:
        raise ErrorResponse(
            code="INVALID_TOKEN",
            message="令牌验证失败",
            status_code=401
        )

# 示例1: 用户注册和登录
@router.post("/register", response_model=SuccessResponse[dict])
@openapi_operation(
    summary="用户注册",
    description="注册新用户账号",
    tags=["auth"]
)
async def register_user(user_data: UserRegister):
    """
    用户注册 - 展示基础认证流程
    """
    global user_id_counter
    
    # 检查用户名是否已存在
    if any(u["username"] == user_data.username for u in users_db.values()):
        return ErrorResponse(
            code="USERNAME_EXISTS",
            message="用户名已存在",
            status_code=400
        )
    
    # 检查邮箱是否已存在
    if any(u["email"] == user_data.email for u in users_db.values()):
        return ErrorResponse(
            code="EMAIL_EXISTS",
            message="邮箱已存在",
            status_code=400
        )
    
    # 创建用户
    user_id = user_id_counter
    new_user = {
        "id": user_id,
        "username": user_data.username,
        "email": user_data.email,
        "password": user_data.password,  # 生产环境应该哈希密码
        "full_name": user_data.full_name,
        "created_at": datetime.now(),
        "last_login": None
    }
    
    users_db[user_id] = new_user
    user_id_counter += 1
    
    return SuccessResponse(
        data={"user_id": user_id},
        message="用户注册成功",
        status_code=201
    )

@router.post("/login", response_model=SuccessResponse[dict])
@openapi_operation(
    summary="用户登录",
    description="用户登录并获取JWT令牌",
    tags=["auth"]
)
async def login_user(login_data: UserLogin):
    """
    用户登录 - JWT令牌生成
    """
    # 查找用户
    user = next((u for u in users_db.values() if u["username"] == login_data.username), None)
    if not user or user["password"] != login_data.password:
        return ErrorResponse(
            code="INVALID_CREDENTIALS",
            message="用户名或密码错误",
            status_code=401
        )
    
    # 更新最后登录时间
    user["last_login"] = datetime.now()
    
    # 生成JWT令牌
    token_payload = {
        "sub": str(user["id"]),
        "username": user["username"],
        "exp": datetime.now() + timedelta(hours=24)
    }
    token = jwt.encode(token_payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    
    return SuccessResponse(
        data={
            "access_token": token,
            "token_type": "bearer",
            "user_id": user["id"],
            "username": user["username"]
        },
        message="登录成功"
    )

# 示例2: 需要认证的端点
@router.get("/profile", response_model=SuccessResponse[UserProfile])
@openapi_operation(
    summary="获取用户资料",
    description="获取当前登录用户的资料信息",
    tags=["auth", "profile"],
    security=[{"BearerAuth": []}]
)
async def get_user_profile(current_user: dict = Depends(get_current_user)):
    """
    获取用户资料 - 需要JWT认证
    """
    return SuccessResponse(
        data=UserProfile(
            id=current_user["id"],
            username=current_user["username"],
            email=current_user["email"],
            full_name=current_user["full_name"],
            created_at=current_user["created_at"],
            last_login=current_user["last_login"]
        ),
        message="用户资料获取成功"
    )

# 示例3: 高级分页 - 博客文章列表
@router.get("/posts", response_model=SuccessResponse[PaginatedResponse[BlogPostResponse]])
@openapi_operation(
    summary="获取博客文章列表",
    description="获取分页的博客文章列表，支持多种筛选和排序",
    tags=["posts"]
)
async def list_blog_posts(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    author_id: Optional[int] = Query(None, description="按作者ID筛选"),
    tag: Optional[str] = Query(None, description="按标签筛选"),
    published_only: bool = Query(True, description="是否只显示已发布文章"),
    sort_by: str = Query("created_at", description="排序字段: created_at, views, likes"),
    sort_order: str = Query("desc", description="排序顺序: asc, desc")
):
    """
    博客文章列表 - 高级分页和筛选
    """
    # 获取分页参数
    pagination = get_pagination_params(page, page_size)
    
    # 筛选逻辑
    filtered_posts = list(posts_db.values())
    
    if author_id:
        filtered_posts = [p for p in filtered_posts if p["author_id"] == author_id]
    
    if tag:
        filtered_posts = [p for p in filtered_posts if tag in p["tags"]]
    
    if published_only:
        filtered_posts = [p for p in filtered_posts if p["is_published"]]
    
    # 排序逻辑
    reverse = sort_order.lower() == "desc"
    filtered_posts.sort(key=lambda x: x[sort_by], reverse=reverse)
    
    # 分页逻辑
    total = len(filtered_posts)
    start = (pagination.page - 1) * pagination.page_size
    end = start + pagination.page_size
    paginated_posts = filtered_posts[start:end]
    
    # 生成分页链接
    base_url = "/blog/posts"
    query_params = {
        "author_id": author_id,
        "tag": tag,
        "published_only": published_only,
        "sort_by": sort_by,
        "sort_order": sort_order
    }
    links = create_pagination_links(base_url, pagination.page, pagination.page_size, total, query_params)
    
    return SuccessResponse(
        data=PaginatedResponse(
            items=[BlogPostResponse(**post) for post in paginated_posts],
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            links=links
        ),
        message="博客文章列表获取成功"
    )

# 示例4: 创建需要认证的博客文章
@router.post("/posts", response_model=SuccessResponse[BlogPostResponse])
@openapi_operation(
    summary="创建博客文章",
    description="创建新的博客文章（需要登录）",
    tags=["posts"],
    security=[{"BearerAuth": []}]
)
async def create_blog_post(
    post_data: BlogPostCreate,
    current_user: dict = Depends(get_current_user)
):
    """
    创建博客文章 - 需要认证
    """
    global post_id_counter
    
    # 创建文章
    post_id = post_id_counter
    new_post = {
        "id": post_id,
        "title": post_data.title,
        "content": post_data.content,
        "tags": post_data.tags,
        "author_id": current_user["id"],
        "author_name": current_user["username"],
        "is_published": post_data.is_published,
        "views": 0,
        "likes": 0,
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }
    
    posts_db[post_id] = new_post
    post_id_counter += 1
    
    return SuccessResponse(
        data=BlogPostResponse(**new_post),
        message="博客文章创建成功",
        status_code=201
    )

# 示例5: 评论系统（嵌套分页）
@router.get("/posts/{post_id}/comments", response_model=SuccessResponse[PaginatedResponse[CommentResponse]])
@openapi_operation(
    summary="获取文章评论",
    description="获取指定文章的评论列表（分页）",
    tags=["comments"]
)
async def get_post_comments(
    post_id: int = Path(..., description="文章ID"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=50, description="每页数量")
):
    """
    获取文章评论 - 嵌套分页示例
    """
    # 检查文章是否存在
    if post_id not in posts_db:
        return ErrorResponse(
            code="POST_NOT_FOUND",
            message=f"文章ID {post_id} 不存在",
            status_code=404
        )
    
    # 获取该文章的所有评论
    post_comments = [c for c in comments_db.values() if c["post_id"] == post_id]
    
    # 按时间倒序排序
    post_comments.sort(key=lambda x: x["created_at"], reverse=True)
    
    # 分页
    total = len(post_comments)
    start = (page - 1) * page_size
    end = start + page_size
    paginated_comments = post_comments[start:end]
    
    return SuccessResponse(
        data=PaginatedResponse(
            items=[CommentResponse(**comment) for comment in paginated_comments],
            total=total,
            page=page,
            page_size=page_size
        ),
        message="评论列表获取成功"
    )

@router.post("/posts/{post_id}/comments", response_model=SuccessResponse[CommentResponse])
@openapi_operation(
    summary="添加评论",
    description="为指定文章添加评论（需要登录）",
    tags=["comments"],
    security=[{"BearerAuth": []}]
)
async def add_comment(
    post_id: int = Path(..., description="文章ID"),
    comment_data: CommentCreate = Body(..., description="评论内容"),
    current_user: dict = Depends(get_current_user)
):
    """
    添加评论 - 需要认证
    """
    global comment_id_counter
    
    # 检查文章是否存在
    if post_id not in posts_db:
        return ErrorResponse(
            code="POST_NOT_FOUND",
            message=f"文章ID {post_id} 不存在",
            status_code=404
        )
    
    # 创建评论
    comment_id = comment_id_counter
    new_comment = {
        "id": comment_id,
        "content": comment_data.content,
        "author_id": current_user["id"],
        "author_name": current_user["username"],
        "post_id": post_id,
        "created_at": datetime.now()
    }
    
    comments_db[comment_id] = new_comment
    comment_id_counter += 1
    
    return SuccessResponse(
        data=CommentResponse(**new_comment),
        message="评论添加成功",
        status_code=201
    )

# 示例6: API密钥认证示例
@router.get("/stats/summary", response_model=SuccessResponse[dict])
@openapi_operation(
    summary="获取博客统计摘要",
    description="获取博客的统计信息（需要API密钥）",
    tags=["stats"],
    security=[{"ApiKeyAuth": []}]
)
async def get_blog_stats(api_key: str = Depends(api_key_auth)):
    """
    获取博客统计 - API密钥认证
    """
    total_posts = len(posts_db)
    total_users = len(users_db)
    total_comments = len(comments_db)
    published_posts = len([p for p in posts_db.values() if p["is_published"]])
    
    # 计算总浏览量和点赞量
    total_views = sum(p["views"] for p in posts_db.values())
    total_likes = sum(p["likes"] for p in posts_db.values())
    
    return SuccessResponse(
        data={
            "total_posts": total_posts,
            "published_posts": published_posts,
            "total_users": total_users,
            "total_comments": total_comments,
            "total_views": total_views,
            "total_likes": total_likes,
            "average_views_per_post": total_views / total_posts if total_posts > 0 else 0,
            "average_likes_per_post": total_likes / total_posts if total_posts > 0 else 0
        },
        message="博客统计获取成功"
    )

# 测试函数
if __name__ == "__main__":
    # 测试认证和分页功能
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    
    app = FastAPI()
    app.include_router(router)
    
    # 添加JWT认证方案到OpenAPI文档
    app.openapi_schema = app.openapi()
    if app.openapi_schema and "components" in app.openapi_schema:
        app.openapi_schema["components"]["securitySchemes"] = {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT"
            },
            "ApiKeyAuth": {
                "type": "apiKey",
                "in": "header",
                "name": "X-API-Key"
            }
        }
    
    client = TestClient(app)
    
    # 测试注册和登录
    response = client.post("/blog/register", json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "password123",
        "full_name": "Test User"
    })
    print("注册响应:", response.json())
    
    print("认证和分页示例代码已准备就绪")

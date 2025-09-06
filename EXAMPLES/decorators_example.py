"""
装饰器使用示例 - 展示OpenAPI装饰器的各种用法
"""

from fastapi import APIRouter, Depends, Query, Path, Body, Header
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from datetime import datetime

# 假设这是在其他插件中导入OpenAPI基础功能
from yoapi_plugin_openapi_base.openapi_utils import (
    openapi_operation, validate_response, api_key_auth, 
    SuccessResponse, ErrorResponse, PaginatedResponse
)

# 示例数据模型
class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="产品名称")
    price: float = Field(..., gt=0, description="产品价格")
    description: Optional[str] = Field(None, max_length=500, description="产品描述")
    category: str = Field(..., description="产品类别")
    tags: List[str] = Field(default_factory=list, description="产品标签")
    
    @validator('name')
    def name_must_contain_letters(cls, v):
        if not any(c.isalpha() for c in v):
            raise ValueError('名称必须包含字母')
        return v

class ProductResponse(BaseModel):
    id: int
    name: str
    price: float
    description: Optional[str]
    category: str
    tags: List[str]
    created_at: datetime
    updated_at: datetime

class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    price: Optional[float] = Field(None, gt=0)
    description: Optional[str] = Field(None, max_length=500)
    category: Optional[str] = None
    tags: Optional[List[str]] = None

# 创建路由
router = APIRouter(prefix="/products", tags=["products"])

# 模拟产品数据存储
products_db = {}
product_id_counter = 1

# 示例1: 基础装饰器使用
@router.post("/", response_model=SuccessResponse[ProductResponse])
@openapi_operation(
    summary="创建产品",
    description="创建一个新产品",
    tags=["products", "management"],
    responses={
        201: {"description": "产品创建成功"},
        400: {"description": "无效的输入数据"},
        401: {"description": "未授权访问"}
    }
)
async def create_product(
    product: ProductCreate,
    authorization: str = Header(..., description="认证令牌")
):
    """
    创建产品端点 - 展示基础装饰器用法
    """
    global product_id_counter
    
    # 模拟认证检查
    if authorization != "Bearer secret-token":
        return ErrorResponse(
            code="UNAUTHORIZED",
            message="无效的认证令牌",
            status_code=401
        )
    
    # 创建产品
    new_product = {
        "id": product_id_counter,
        "name": product.name,
        "price": product.price,
        "description": product.description,
        "category": product.category,
        "tags": product.tags,
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }
    
    products_db[product_id_counter] = new_product
    product_id_counter += 1
    
    return SuccessResponse(
        data=ProductResponse(**new_product),
        message="产品创建成功",
        status_code=201
    )

# 示例2: 复杂参数验证
@router.get("/{product_id}", response_model=SuccessResponse[ProductResponse])
@openapi_operation(
    summary="获取产品详情",
    description="根据产品ID获取详细信息",
    tags=["products"],
    parameters=[
        {
            "name": "product_id",
            "in": "path",
            "required": True,
            "schema": {"type": "integer", "minimum": 1},
            "description": "产品ID"
        },
        {
            "name": "include_details",
            "in": "query",
            "required": False,
            "schema": {"type": "boolean", "default": False},
            "description": "是否包含详细信息"
        }
    ]
)
async def get_product(
    product_id: int = Path(..., gt=0, description="产品ID"),
    include_details: bool = Query(False, description="是否包含详细信息"),
    x_request_id: Optional[str] = Header(None, description="请求ID")
):
    """
    获取产品详情 - 展示复杂参数验证
    """
    product = products_db.get(product_id)
    if not product:
        return ErrorResponse(
            code="PRODUCT_NOT_FOUND",
            message=f"产品ID {product_id} 不存在"
        )
    
    # 模拟根据include_details返回不同数据
    response_data = product.copy()
    if include_details:
        response_data["detailed_info"] = {
            "views": 150,
            "rating": 4.5,
            "reviews_count": 23
        }
    
    return SuccessResponse(
        data=ProductResponse(**response_data),
        message="产品详情获取成功"
    )

# 示例3: 分页和筛选
@router.get("/", response_model=SuccessResponse[PaginatedResponse[ProductResponse]])
@openapi_operation(
    summary="获取产品列表",
    description="获取分页的产品列表，支持多种筛选条件",
    tags=["products"],
    parameters=[
        {
            "name": "page",
            "in": "query",
            "required": False,
            "schema": {"type": "integer", "minimum": 1, "default": 1},
            "description": "页码"
        },
        {
            "name": "page_size",
            "in": "query",
            "required": False,
            "schema": {"type": "integer", "minimum": 1, "maximum": 100, "default": 10},
            "description": "每页数量"
        },
        {
            "name": "category",
            "in": "query",
            "required": False,
            "schema": {"type": "string"},
            "description": "按类别筛选"
        },
        {
            "name": "min_price",
            "in": "query",
            "required": False,
            "schema": {"type": "number", "minimum": 0},
            "description": "最低价格"
        },
        {
            "name": "max_price",
            "in": "query",
            "required": False,
            "schema": {"type": "number", "minimum": 0},
            "description": "最高价格"
        }
    ]
)
async def list_products(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    category: Optional[str] = Query(None, description="产品类别"),
    min_price: Optional[float] = Query(None, ge=0, description="最低价格"),
    max_price: Optional[float] = Query(None, ge=0, description="最高价格")
):
    """
    产品列表 - 展示分页和筛选功能
    """
    # 筛选逻辑
    filtered_products = list(products_db.values())
    
    if category:
        filtered_products = [p for p in filtered_products if p["category"].lower() == category.lower()]
    
    if min_price is not None:
        filtered_products = [p for p in filtered_products if p["price"] >= min_price]
    
    if max_price is not None:
        filtered_products = [p for p in filtered_products if p["price"] <= max_price]
    
    # 分页逻辑
    total = len(filtered_products)
    start = (page - 1) * page_size
    end = start + page_size
    paginated_products = filtered_products[start:end]
    
    return SuccessResponse(
        data=PaginatedResponse(
            items=[ProductResponse(**product) for product in paginated_products],
            total=total,
            page=page,
            page_size=page_size
        ),
        message="产品列表获取成功"
    )

# 示例4: 使用api_key_auth依赖
@router.put("/{product_id}", response_model=SuccessResponse[ProductResponse])
@openapi_operation(
    summary="更新产品",
    description="更新产品信息（需要API密钥认证）",
    tags=["products", "management"],
    security=[{"ApiKeyAuth": []}]
)
async def update_product(
    product_id: int = Path(..., gt=0, description="产品ID"),
    product_update: ProductUpdate = Body(..., description="产品更新数据"),
    api_key: str = Depends(api_key_auth)
):
    """
    更新产品 - 展示API密钥认证
    """
    product = products_db.get(product_id)
    if not product:
        return ErrorResponse(
            code="PRODUCT_NOT_FOUND",
            message=f"产品ID {product_id} 不存在"
        )
    
    # 更新产品信息
    update_data = product_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        if value is not None:
            product[key] = value
    
    product["updated_at"] = datetime.now()
    
    return SuccessResponse(
        data=ProductResponse(**product),
        message="产品更新成功"
    )

# 示例5: 批量操作
@router.post("/batch", response_model=SuccessResponse[List[ProductResponse]])
@openapi_operation(
    summary="批量创建产品",
    description="一次性创建多个产品",
    tags=["products", "management"],
    requestBody={
        "content": {
            "application/json": {
                "schema": {
                    "type": "array",
                    "items": {"$ref": "#/components/schemas/ProductCreate"}
                }
            }
        }
    }
)
async def batch_create_products(
    products: List[ProductCreate] = Body(..., description="产品列表")
):
    """
    批量创建产品 - 展示数组参数处理
    """
    global product_id_counter
    created_products = []
    
    for product_data in products:
        new_product = {
            "id": product_id_counter,
            "name": product_data.name,
            "price": product_data.price,
            "description": product_data.description,
            "category": product_data.category,
            "tags": product_data.tags,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
        
        products_db[product_id_counter] = new_product
        created_products.append(new_product)
        product_id_counter += 1
    
    return SuccessResponse(
        data=[ProductResponse(**p) for p in created_products],
        message=f"成功创建 {len(created_products)} 个产品"
    )

# 测试函数
if __name__ == "__main__":
    # 快速测试装饰器功能
    import inspect
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    
    app = FastAPI()
    app.include_router(router)
    
    # 检查端点是否正确注册
    for route in app.routes:
        if hasattr(route, 'endpoint'):
            endpoint = route.endpoint
            if hasattr(endpoint, '__wrapped__'):  # 检查是否有装饰器
                print(f"端点 {route.path} 使用了装饰器")
    
    print("装饰器示例代码已准备就绪")

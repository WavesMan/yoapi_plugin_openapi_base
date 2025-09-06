"""
响应模型示例 - 展示各种标准响应模型的使用
"""

from fastapi import APIRouter, HTTPException, status
from typing import List, Optional, Generic, TypeVar
from pydantic import BaseModel, Field
from datetime import datetime
import uuid

# 假设这是在其他插件中导入OpenAPI基础功能
from yoapi_plugin_openapi_base.openapi_utils import (
    SuccessResponse, ErrorResponse, PaginatedResponse, 
    validate_response, openapi_operation
)

# 泛型类型变量
T = TypeVar('T')

# 示例数据模型
class OrderItem(BaseModel):
    product_id: int
    quantity: int
    price: float

class OrderCreate(BaseModel):
    customer_name: str
    customer_email: str
    items: List[OrderItem]
    shipping_address: str

class OrderResponse(BaseModel):
    id: str
    customer_name: str
    customer_email: str
    items: List[OrderItem]
    total_amount: float
    status: str
    shipping_address: str
    created_at: datetime
    updated_at: datetime

class OrderStatusUpdate(BaseModel):
    status: str = Field(..., description="订单状态: pending, processing, shipped, delivered, cancelled")

class AnalyticsData(BaseModel):
    total_orders: int
    total_revenue: float
    average_order_value: float
    orders_by_status: dict

# 创建路由
router = APIRouter(prefix="/orders", tags=["orders"])

# 模拟订单数据存储
orders_db = {}

# 示例1: 基础成功响应
@router.post("/", response_model=SuccessResponse[OrderResponse])
@openapi_operation(
    summary="创建订单",
    description="创建一个新订单并返回订单详情",
    tags=["orders"]
)
async def create_order(order: OrderCreate):
    """
    创建订单 - 展示基础成功响应
    """
    # 计算总金额
    total_amount = sum(item.quantity * item.price for item in order.items)
    
    # 创建订单
    order_id = str(uuid.uuid4())
    new_order = {
        "id": order_id,
        "customer_name": order.customer_name,
        "customer_email": order.customer_email,
        "items": [item.dict() for item in order.items],
        "total_amount": total_amount,
        "status": "pending",
        "shipping_address": order.shipping_address,
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }
    
    orders_db[order_id] = new_order
    
    return SuccessResponse(
        data=OrderResponse(**new_order),
        message="订单创建成功",
        status_code=201
    )

# 示例2: 自定义错误响应
@router.get("/{order_id}", response_model=SuccessResponse[OrderResponse])
@openapi_operation(
    summary="获取订单详情",
    description="根据订单ID获取订单详情",
    tags=["orders"],
    responses={
        404: {"description": "订单不存在"},
        500: {"description": "服务器内部错误"}
    }
)
async def get_order(order_id: str):
    """
    获取订单详情 - 展示自定义错误响应
    """
    order = orders_db.get(order_id)
    if not order:
        return ErrorResponse(
            code="ORDER_NOT_FOUND",
            message=f"订单ID {order_id} 不存在",
            status_code=404,
            details={"order_id": order_id}
        )
    
    return SuccessResponse(
        data=OrderResponse(**order),
        message="订单详情获取成功"
    )

# 示例3: 分页响应
@router.get("/", response_model=SuccessResponse[PaginatedResponse[OrderResponse]])
@openapi_operation(
    summary="获取订单列表",
    description="获取分页的订单列表，支持状态筛选",
    tags=["orders"]
)
async def list_orders(
    page: int = 1,
    page_size: int = 10,
    status: Optional[str] = None
):
    """
    订单列表 - 展示分页响应
    """
    # 筛选逻辑
    filtered_orders = list(orders_db.values())
    if status:
        filtered_orders = [order for order in filtered_orders if order["status"] == status]
    
    # 分页逻辑
    total = len(filtered_orders)
    start = (page - 1) * page_size
    end = start + page_size
    paginated_orders = filtered_orders[start:end]
    
    return SuccessResponse(
        data=PaginatedResponse(
            items=[OrderResponse(**order) for order in paginated_orders],
            total=total,
            page=page,
            page_size=page_size
        ),
        message="订单列表获取成功"
    )

# 示例4: 批量操作响应
@router.post("/batch/status", response_model=SuccessResponse[dict])
@openapi_operation(
    summary="批量更新订单状态",
    description="批量更新多个订单的状态",
    tags=["orders", "management"]
)
async def batch_update_order_status(
    order_ids: List[str],
    status_update: OrderStatusUpdate
):
    """
    批量更新订单状态 - 展示批量操作响应
    """
    updated_count = 0
    failed_updates = []
    
    for order_id in order_ids:
        order = orders_db.get(order_id)
        if order:
            order["status"] = status_update.status
            order["updated_at"] = datetime.now()
            updated_count += 1
        else:
            failed_updates.append(order_id)
    
    return SuccessResponse(
        data={
            "updated_count": updated_count,
            "failed_updates": failed_updates,
            "new_status": status_update.status
        },
        message=f"成功更新 {updated_count} 个订单状态"
    )

# 示例5: 复杂数据响应
@router.get("/analytics/summary", response_model=SuccessResponse[AnalyticsData])
@openapi_operation(
    summary="获取订单分析摘要",
    description="获取订单相关的统计分析数据",
    tags=["orders", "analytics"]
)
async def get_order_analytics():
    """
    订单分析 - 展示复杂数据响应
    """
    orders = list(orders_db.values())
    
    if not orders:
        return SuccessResponse(
            data=AnalyticsData(
                total_orders=0,
                total_revenue=0.0,
                average_order_value=0.0,
                orders_by_status={}
            ),
            message="暂无订单数据"
        )
    
    # 计算统计数据
    total_orders = len(orders)
    total_revenue = sum(order["total_amount"] for order in orders)
    average_order_value = total_revenue / total_orders if total_orders > 0 else 0
    
    # 按状态统计
    orders_by_status = {}
    for order in orders:
        status = order["status"]
        orders_by_status[status] = orders_by_status.get(status, 0) + 1
    
    return SuccessResponse(
        data=AnalyticsData(
            total_orders=total_orders,
            total_revenue=total_revenue,
            average_order_value=average_order_value,
            orders_by_status=orders_by_status
        ),
        message="订单分析数据获取成功"
    )

# 示例6: 空数据响应
@router.delete("/{order_id}", response_model=SuccessResponse[None])
@openapi_operation(
    summary="删除订单",
    description="根据订单ID删除订单",
    tags=["orders", "management"]
)
async def delete_order(order_id: str):
    """
    删除订单 - 展示空数据响应
    """
    if order_id not in orders_db:
        return ErrorResponse(
            code="ORDER_NOT_FOUND",
            message=f"订单ID {order_id} 不存在",
            status_code=404
        )
    
    del orders_db[order_id]
    
    return SuccessResponse(
        data=None,
        message="订单删除成功"
    )

# 示例7: 验证响应模型
@router.put("/{order_id}/status", response_model=SuccessResponse[OrderResponse])
@openapi_operation(
    summary="更新订单状态",
    description="更新指定订单的状态",
    tags=["orders"]
)
@validate_response  # 使用响应验证装饰器
async def update_order_status(
    order_id: str,
    status_update: OrderStatusUpdate
):
    """
    更新订单状态 - 展示响应验证
    """
    order = orders_db.get(order_id)
    if not order:
        return ErrorResponse(
            code="ORDER_NOT_FOUND",
            message=f"订单ID {order_id} 不存在",
            status_code=404
        )
    
    # 更新状态
    order["status"] = status_update.status
    order["updated_at"] = datetime.now()
    
    return SuccessResponse(
        data=OrderResponse(**order),
        message="订单状态更新成功"
    )

# 示例8: 混合响应类型
@router.get("/search", response_model=SuccessResponse)
@openapi_operation(
    summary="搜索订单",
    description="根据多种条件搜索订单，返回灵活的结果格式",
    tags=["orders"]
)
async def search_orders(
    query: str,
    search_type: str = "basic"  # basic 或 advanced
):
    """
    搜索订单 - 展示混合响应类型
    """
    results = []
    
    # 基本搜索
    if search_type == "basic":
        for order in orders_db.values():
            if (query.lower() in order["customer_name"].lower() or
                query.lower() in order["customer_email"].lower() or
                query in order["id"]):
                results.append(OrderResponse(**order))
    
    # 高级搜索（这里简化实现）
    else:
        for order in orders_db.values():
            if (query.lower() in order["customer_name"].lower() or
                query.lower() in order["customer_email"].lower() or
                query in order["id"] or
                query in order["status"]):
                results.append(OrderResponse(**order))
    
    # 根据结果类型返回不同的数据结构
    if search_type == "advanced":
        return SuccessResponse(
            data={
                "results": results,
                "total_count": len(results),
                "search_query": query,
                "search_type": search_type
            },
            message="高级搜索完成"
        )
    else:
        return SuccessResponse(
            data=results,
            message="基本搜索完成"
        )

# 测试函数
if __name__ == "__main__":
    # 测试各种响应模型
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    
    app = FastAPI()
    app.include_router(router)
    
    client = TestClient(app)
    
    # 测试创建订单
    response = client.post("/orders/", json={
        "customer_name": "张三",
        "customer_email": "zhangsan@example.com",
        "items": [
            {"product_id": 1, "quantity": 2, "price": 100.0},
            {"product_id": 2, "quantity": 1, "price": 50.0}
        ],
        "shipping_address": "北京市朝阳区"
    })
    
    print("创建订单响应:", response.json())
    print("响应模型测试完成")

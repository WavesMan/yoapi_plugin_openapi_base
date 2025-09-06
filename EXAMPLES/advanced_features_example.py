"""
高级功能示例 - 展示OpenAPI基础功能的高级用法和最佳实践
"""

from fastapi import APIRouter, Depends, Query, Path, Body, Header, BackgroundTasks
from typing import List, Optional, Dict, Any, Union, Callable
from pydantic import BaseModel, Field, validator, conint, confloat
from datetime import datetime, timedelta
import asyncio
import time
import json
from enum import Enum

# 假设这是在其他插件中导入OpenAPI基础功能
from yoapi_plugin_openapi_base.openapi_service import OpenAPIService, OpenAPIConfig
from yoapi_plugin_openapi_base.openapi_utils import (
    openapi_operation, validate_response, api_key_auth, 
    SuccessResponse, ErrorResponse, PaginatedResponse,
    create_pagination_links, get_pagination_params,
    rate_limit, cache_response, validate_input
)

# 枚举类型示例
class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

# 复杂数据模型示例
class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, description="任务标题")
    description: Optional[str] = Field(None, max_length=1000, description="任务描述")
    priority: TaskPriority = Field(TaskPriority.MEDIUM, description="任务优先级")
    due_date: Optional[datetime] = Field(None, description="截止日期")
    assignee_ids: List[int] = Field(default_factory=list, description="分配的用户ID列表")
    tags: List[str] = Field(default_factory=list, description="任务标签")
    
    @validator('due_date')
    def due_date_must_be_future(cls, v):
        if v and v < datetime.now():
            raise ValueError('截止日期必须在未来')
        return v

class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    priority: TaskPriority
    status: TaskStatus
    due_date: Optional[datetime]
    assignee_ids: List[int]
    tags: List[str]
    created_by: int
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]

class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    due_date: Optional[datetime] = None
    assignee_ids: Optional[List[int]] = None
    tags: Optional[List[str]] = None

class TaskFilter(BaseModel):
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    assignee_id: Optional[int] = None
    created_by: Optional[int] = None
    tags: Optional[List[str]] = None
    due_date_from: Optional[datetime] = None
    due_date_to: Optional[datetime] = None

class AnalyticsQuery(BaseModel):
    metrics: List[str] = Field(..., description="要计算的指标")
    dimensions: Optional[List[str]] = Field(None, description="分组维度")
    filters: Optional[Dict[str, Any]] = Field(None, description="筛选条件")
    time_range: Optional[Dict[str, datetime]] = Field(None, description="时间范围")

class WebhookEvent(BaseModel):
    event_type: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    source: str = "task-service"

# 创建路由
router = APIRouter(prefix="/tasks", tags=["tasks"])

# 模拟数据存储
tasks_db = {}
task_id_counter = 1
webhook_subscribers = []

# 示例1: 复杂筛选和排序
@router.get("/", response_model=SuccessResponse[PaginatedResponse[TaskResponse]])
@openapi_operation(
    summary="获取任务列表",
    description="获取分页的任务列表，支持复杂的筛选、排序和搜索",
    tags=["tasks"]
)
@cache_response(ttl=60)  # 缓存60秒
async def list_tasks(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    status: Optional[TaskStatus] = Query(None, description="按状态筛选"),
    priority: Optional[TaskPriority] = Query(None, description="按优先级筛选"),
    assignee_id: Optional[int] = Query(None, description="按分配人筛选"),
    created_by: Optional[int] = Query(None, description="按创建人筛选"),
    tags: Optional[str] = Query(None, description="按标签筛选（逗号分隔）"),
    due_date_from: Optional[datetime] = Query(None, description="截止日期从"),
    due_date_to: Optional[datetime] = Query(None, description="截止日期到"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    sort_by: str = Query("created_at", description="排序字段"),
    sort_order: str = Query("desc", description="排序顺序")
):
    """
    任务列表 - 复杂筛选和排序
    """
    # 获取分页参数
    pagination = get_pagination_params(page, page_size)
    
    # 筛选逻辑
    filtered_tasks = list(tasks_db.values())
    
    if status:
        filtered_tasks = [t for t in filtered_tasks if t["status"] == status]
    
    if priority:
        filtered_tasks = [t for t in filtered_tasks if t["priority"] == priority]
    
    if assignee_id:
        filtered_tasks = [t for t in filtered_tasks if assignee_id in t["assignee_ids"]]
    
    if created_by:
        filtered_tasks = [t for t in filtered_tasks if t["created_by"] == created_by]
    
    if tags:
        tag_list = [tag.strip() for tag in tags.split(",")]
        filtered_tasks = [t for t in filtered_tasks if any(tag in t["tags"] for tag in tag_list)]
    
    if due_date_from:
        filtered_tasks = [t for t in filtered_tasks if t["due_date"] and t["due_date"] >= due_date_from]
    
    if due_date_to:
        filtered_tasks = [t for t in filtered_tasks if t["due_date"] and t["due_date"] <= due_date_to]
    
    if search:
        search_lower = search.lower()
        filtered_tasks = [
            t for t in filtered_tasks 
            if (search_lower in t["title"].lower() or 
                (t["description"] and search_lower in t["description"].lower()))
        ]
    
    # 排序逻辑
    reverse = sort_order.lower() == "desc"
    try:
        filtered_tasks.sort(key=lambda x: x[sort_by], reverse=reverse)
    except KeyError:
        # 如果排序字段不存在，默认按创建时间排序
        filtered_tasks.sort(key=lambda x: x["created_at"], reverse=reverse)
    
    # 分页逻辑
    total = len(filtered_tasks)
    start = (pagination.page - 1) * pagination.page_size
    end = start + pagination.page_size
    paginated_tasks = filtered_tasks[start:end]
    
    # 生成分页链接
    base_url = "/tasks"
    query_params = {
        "status": status,
        "priority": priority,
        "assignee_id": assignee_id,
        "created_by": created_by,
        "tags": tags,
        "due_date_from": due_date_from,
        "due_date_to": due_date_to,
        "search": search,
        "sort_by": sort_by,
        "sort_order": sort_order
    }
    links = create_pagination_links(base_url, pagination.page, pagination.page_size, total, query_params)
    
    return SuccessResponse(
        data=PaginatedResponse(
            items=[TaskResponse(**task) for task in paginated_tasks],
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            links=links
        ),
        message="任务列表获取成功"
    )

# 示例2: 批量操作和验证
@router.post("/batch", response_model=SuccessResponse[dict])
@openapi_operation(
    summary="批量创建任务",
    description="一次性创建多个任务，支持事务性操作",
    tags=["tasks", "batch"]
)
@validate_input  # 输入验证
async def batch_create_tasks(tasks: List[TaskCreate]):
    """
    批量创建任务 - 事务性操作
    """
    global task_id_counter
    created_tasks = []
    failed_tasks = []
    
    for task_data in tasks:
        try:
            # 创建任务
            task_id = task_id_counter
            new_task = {
                "id": task_id,
                "title": task_data.title,
                "description": task_data.description,
                "priority": task_data.priority,
                "status": TaskStatus.PENDING,
                "due_date": task_data.due_date,
                "assignee_ids": task_data.assignee_ids,
                "tags": task_data.tags,
                "created_by": 1,  # 模拟用户ID
                "created_at": datetime.now(),
                "updated_at": datetime.now(),
                "completed_at": None
            }
            
            tasks_db[task_id] = new_task
            created_tasks.append(new_task)
            task_id_counter += 1
            
        except Exception as e:
            failed_tasks.append({
                "task_data": task_data.dict(),
                "error": str(e)
            })
    
    # 触发webhook事件
    if created_tasks:
        await _trigger_webhook("tasks.created", {
            "count": len(created_tasks),
            "task_ids": [t["id"] for t in created_tasks]
        })
    
    return SuccessResponse(
        data={
            "created_count": len(created_tasks),
            "failed_count": len(failed_tasks),
            "created_tasks": [TaskResponse(**t) for t in created_tasks],
            "failed_tasks": failed_tasks
        },
        message=f"批量创建完成，成功 {len(created_tasks)} 个，失败 {len(failed_tasks)} 个"
    )

# 示例3: 高级更新操作
@router.patch("/{task_id}", response_model=SuccessResponse[TaskResponse])
@openapi_operation(
    summary="更新任务",
    description="部分更新任务信息，支持条件更新",
    tags=["tasks"]
)
async def update_task(
    task_id: int = Path(..., description="任务ID"),
    task_update: TaskUpdate = Body(..., description="任务更新数据"),
    if_match: Optional[str] = Header(None, description="ETag用于乐观锁")
):
    """
    更新任务 - 条件更新和乐观锁
    """
    task = tasks_db.get(task_id)
    if not task:
        return ErrorResponse(
            code="TASK_NOT_FOUND",
            message=f"任务ID {task_id} 不存在",
            status_code=404
        )
    
    # 乐观锁检查（简化实现）
    if if_match and if_match != str(hash(json.dumps(task, default=str))):
        return ErrorResponse(
            code="CONFLICT",
            message="任务已被修改，请刷新后重试",
            status_code=409
        )
    
    # 更新任务信息
    update_data = task_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        if value is not None:
            task[key] = value
    
    # 状态转换逻辑
    if task_update.status == TaskStatus.COMPLETED and task["status"] != TaskStatus.COMPLETED:
        task["completed_at"] = datetime.now()
    elif task_update.status != TaskStatus.COMPLETED and task["status"] == TaskStatus.COMPLETED:
        task["completed_at"] = None
    
    task["updated_at"] = datetime.now()
    
    # 触发webhook事件
    await _trigger_webhook("task.updated", {
        "task_id": task_id,
        "updated_fields": list(update_data.keys())
    })
    
    return SuccessResponse(
        data=TaskResponse(**task),
        message="任务更新成功"
    )

# 示例4: 数据分析端点
@router.post("/analytics", response_model=SuccessResponse[dict])
@openapi_operation(
    summary="任务数据分析",
    description="执行复杂的任务数据分析和统计",
    tags=["tasks", "analytics"]
)
@rate_limit(requests=10, period=60)  # 每分钟最多10次请求
async def analyze_tasks(analytics_query: AnalyticsQuery):
    """
    任务数据分析 - 复杂查询和聚合
    """
    tasks = list(tasks_db.values())
    results = {}
    
    # 时间范围筛选
    if analytics_query.time_range:
        start_time = analytics_query.time_range.get("start")
        end_time = analytics_query.time_range.get("end")
        if start_time:
            tasks = [t for t in tasks if t["created_at"] >= start_time]
        if end_time:
            tasks = [t for t in tasks if t["created_at"] <= end_time]
    
    # 自定义筛选
    if analytics_query.filters:
        for field, value in analytics_query.filters.items():
            if field in ["status", "priority"]:
                tasks = [t for t in tasks if t[field] == value]
            elif field == "assignee_id":
                tasks = [t for t in tasks if value in t["assignee_ids"]]
            elif field == "has_due_date":
                if value:
                    tasks = [t for t in tasks if t["due_date"] is not None]
                else:
                    tasks = [t for t in tasks if t["due_date"] is None]
    
    # 计算指标
    for metric in analytics_query.metrics:
        if metric == "total_tasks":
            results["total_tasks"] = len(tasks)
        elif metric == "completed_tasks":
            results["completed_tasks"] = len([t for t in tasks if t["status"] == TaskStatus.COMPLETED])
        elif metric == "avg_completion_time":
            completed_tasks = [t for t in tasks if t["status"] == TaskStatus.COMPLETED and t["completed_at"]]
            if completed_tasks:
                total_time = sum((t["completed_at"] - t["created_at"]).total_seconds() for t in completed_tasks)
                results["avg_completion_time"] = total_time / len(completed_tasks)
        elif metric == "priority_distribution":
            distribution = {}
            for task in tasks:
                distribution[task["priority"]] = distribution.get(task["priority"], 0) + 1
            results["priority_distribution"] = distribution
    
    # 按维度分组
    if analytics_query.dimensions:
        grouped_results = {}
        for dimension in analytics_query.dimensions:
            if dimension in ["status", "priority"]:
                groups = {}
                for task in tasks:
                    key = task[dimension]
                    groups[key] = groups.get(key, 0) + 1
                grouped_results[dimension] = groups
        results["grouped"] = grouped_results
    
    return SuccessResponse(
        data=results,
        message="数据分析完成"
    )

# 示例5: Webhook订阅和管理
@router.post("/webhooks/subscribe", response_model=SuccessResponse[dict])
@openapi_operation(
    summary="订阅Webhook",
    description="订阅任务相关的事件通知",
    tags=["webhooks"]
)
async def subscribe_webhook(
    url: str = Query(..., description="Webhook接收URL"),
    events: List[str] = Query(..., description="要订阅的事件类型"),
    secret: Optional[str] = Query(None, description="Webhook签名密钥")
):
    """
    Webhook订阅 - 事件通知系统
    """
    subscription = {
        "id": len(webhook_subscribers) + 1,
        "url": url,
        "events": events,
        "secret": secret,
        "created_at": datetime.now(),
        "active": True
    }
    
    webhook_subscribers.append(subscription)
    
    return SuccessResponse(
        data={"subscription_id": subscription["id"]},
        message="Webhook订阅成功",
        status_code=201
    )

@router.get("/webhooks/events", response_model=SuccessResponse[List[str]])
@openapi_operation(
    summary="获取可用事件类型",
    description="获取所有可订阅的任务事件类型",
    tags=["webhooks"]
)
async def get_webhook_events():
    """
    获取可用Webhook事件类型
    """
    events = [
        "task.created",
        "task.updated",
        "task.deleted",
        "task.completed",
        "task.assigned",
        "batch.tasks_created"
    ]
    
    return SuccessResponse(
        data=events,
        message="可用事件类型获取成功"
    )

# 辅助函数：触发Webhook
async def _trigger_webhook(event_type: str, data: Dict[str, Any]):
    """
    触发Webhook通知（异步）
    """
    event = WebhookEvent(event_type=event_type, data=data)
    
    for subscriber in webhook_subscribers:
        if not subscriber["active"]:
            continue
        
        if event_type in subscriber["events"]:
            # 在实际应用中，这里应该使用异步HTTP客户端发送请求
            print(f"触发Webhook到 {subscriber['url']}: {event.dict()}")
            # 示例：异步发送webhook
            # async with httpx.AsyncClient() as client:
            #     await client.post(subscriber['url'], json=event.dict())

# 示例6: 后台任务处理
@router.post("/{task_id}/process", response_model=SuccessResponse[dict])
@openapi_operation(
    summary="处理任务",
    description="启动后台任务处理流程",
    tags=["tasks", "background"]
)
async def process_task(
    task_id: int = Path(..., description="任务ID"),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """
    处理任务 - 后台任务处理示例
    """
    task = tasks_db.get(task_id)
    if not task:
        return ErrorResponse(
            code="TASK_NOT_FOUND",
            message=f"任务ID {task_id} 不存在",
            status_code=404
        )
    
    # 添加后台任务
    background_tasks.add_task(_process_task_background, task_id)
    
    return SuccessResponse(
        data={"task_id": task_id, "status": "processing_started"},
        message="任务处理已开始，将在后台执行"
    )

# 后台任务处理函数
async def _process_task_background(task_id: int):
    """
    后台处理任务（模拟耗时操作）
    """
    await asyncio.sleep(2)  # 模拟处理时间
    
    task = tasks_db.get(task_id)
    if task:
        # 更新任务状态
        task["status"] = TaskStatus.IN_PROGRESS
        task["updated_at"] = datetime.now()
        
        # 模拟更多处理
        await asyncio.sleep(3)
        task["status"] = TaskStatus.COMPLETED
        task["completed_at"] = datetime.now()
        task["updated_at"] = datetime.now()
        
        # 触发完成事件
        await _trigger_webhook("task.completed", {"task_id": task_id})

# 示例7: 自定义验证和业务逻辑
@router.post("/custom-validation", response_model=SuccessResponse[TaskResponse])
@openapi_operation(
    summary="自定义验证任务",
    description="展示自定义验证和复杂业务逻辑",
    tags=["tasks", "validation"]
)
@validate_input
async def create_task_with_custom_validation(
    task_data: TaskCreate,
    authorization: str = Header(..., description="认证令牌")
):
    """
    创建任务 - 自定义验证和业务逻辑
    """
    # 自定义业务验证（示例）
    if task_data.priority == TaskPriority.CRITICAL and not task_data.due_date:
        return ErrorResponse(
            code="VALIDATION_ERROR",
            message="关键任务必须设置截止日期",
            status_code=422
        )
    
    # 检查分配的用户（模拟）
    if task_data.assignee_ids:
        valid_assignees = [1, 2, 3, 4, 5]  # 模拟有效用户ID
        invalid_assignees = [uid for uid in task_data.assignee_ids if uid not in valid_assignees]
        if invalid_assignees:
            return ErrorResponse(
                code="INVALID_ASSIGNEE",
                message=f"无效的用户ID: {invalid_assignees}",
                status_code=422
            )
    
    # 创建任务
    global task_id_counter
    task_id = task_id_counter
    new_task = {
        "id": task_id,
        "title": task_data.title,
        "description": task_data.description,
        "priority": task_data.priority,
        "status": TaskStatus.PENDING,
        "due_date": task_data.due_date,
        "assignee_ids": task_data.assignee_ids,
        "tags": task_data.tags,
        "created_by": 1,  # 模拟从认证令牌解析用户ID
        "created_at": datetime.now(),
        "updated_at": datetime.now(),
        "completed_at": None
    }
    
    tasks_db[task_id] = new_task
    task_id_counter += 1
    
    # 触发创建事件
    await _trigger_webhook("task.created", {"task_id": task_id})
    
    return SuccessResponse(
        data=TaskResponse(**new_task),
        message="任务创建成功",
        status_code=201
    )

# 示例8: 高级错误处理和重试机制
@router.post("/{task_id}/retry", response_model=SuccessResponse[dict])
@openapi_operation(
    summary="重试失败任务",
    description="展示错误处理和自动重试机制",
    tags=["tasks", "retry"]
)
async def retry_failed_task(
    task_id: int = Path(..., description="任务ID"),
    max_retries: int = Query(3, ge=1, le=10, description="最大重试次数"),
    retry_delay: int = Query(5, ge=1, le=60, description="重试延迟（秒）")
):
    """
    重试失败任务 - 错误处理和重试机制
    """
    task = tasks_db.get(task_id)
    if not task:
        return ErrorResponse(
            code="TASK_NOT_FOUND",
            message=f"任务ID {task_id} 不存在",
            status_code=404
        )
    
    if task["status"] != TaskStatus.FAILED:
        return ErrorResponse(
            code="INVALID_STATUS",
            message="只有失败状态的任务可以重试",
            status_code=422
        )
    
    # 模拟重试逻辑
    success = await _retry_task_processing(task_id, max_retries, retry_delay)
    
    if success:
        return SuccessResponse(
            data={"task_id": task_id, "status": "retry_successful"},
            message="任务重试成功"
        )
    else:
        return ErrorResponse(
            code="RETRY_FAILED",
            message=f"任务重试失败，已达到最大重试次数 {max_retries}",
            status_code=500
        )

async def _retry_task_processing(task_id: int, max_retries: int, retry_delay: int) -> bool:
    """
    重试任务处理（模拟）
    """
    for attempt in range(1, max_retries + 1):
        try:
            print(f"重试任务 {task_id}，第 {attempt} 次尝试...")
            await asyncio.sleep(retry_delay)
            
            # 模拟处理（50%成功率）
            import random
            if random.random() > 0.5:
                task = tasks_db[task_id]
                task["status"] = TaskStatus.COMPLETED
                task["completed_at"] = datetime.now()
                task["updated_at"] = datetime.now()
                return True
            else:
                raise Exception("处理失败")
                
        except Exception as e:
            print(f"第 {attempt} 次重试失败: {e}")
            if attempt == max_retries:
                return False
    
    return False

# 示例9: 性能监控和指标收集
@router.get("/metrics", response_model=SuccessResponse[dict])
@openapi_operation(
    summary="获取性能指标",
    description="展示性能监控和指标收集功能",
    tags=["tasks", "metrics"]
)
@cache_response(ttl=30)  # 短期缓存
async def get_task_metrics():
    """
    获取任务性能指标
    """
    tasks = list(tasks_db.values())
    
    metrics = {
        "total_tasks": len(tasks),
        "by_status": {},
        "by_priority": {},
        "completion_rate": 0,
        "avg_creation_rate": 0,
        "oldest_task": None,
        "newest_task": None
    }
    
    # 按状态统计
    for status in TaskStatus:
        count = len([t for t in tasks if t["status"] == status])
        metrics["by_status"][status.value] = count
    
    # 按优先级统计
    for priority in TaskPriority:
        count = len([t for t in tasks if t["priority"] == priority])
        metrics["by_priority"][priority.value] = count
    
    # 完成率
    completed = metrics["by_status"].get(TaskStatus.COMPLETED.value, 0)
    if tasks:
        metrics["completion_rate"] = completed / len(tasks)
    
    # 创建时间分析
    if tasks:
        creation_times = [t["created_at"] for t in tasks]
        metrics["oldest_task"] = min(creation_times).isoformat()
        metrics["newest_task"] = max(creation_times).isoformat()
        
        # 平均创建速率（任务/小时）
        time_range = max(creation_times) - min(creation_times)
        if time_range.total_seconds() > 0:
            metrics["avg_creation_rate"] = len(tasks) / (time_range.total_seconds() / 3600)
    
    return SuccessResponse(
        data=metrics,
        message="性能指标获取成功"
    )

# 示例10: 健康检查和系统状态
@router.get("/health", response_model=SuccessResponse[dict])
@openapi_operation(
    summary="健康检查",
    description="展示健康检查端点实现",
    tags=["system", "health"]
)
async def health_check():
    """
    健康检查端点
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "database": "connected",
            "cache": "available",
            "message_queue": "connected"
        },
        "metrics": {
            "total_tasks": len(tasks_db),
            "active_webhooks": len([s for s in webhook_subscribers if s["active"]]),
            "memory_usage": "75MB"
        }
    }
    
    # 模拟一些检查
    if len(tasks_db) > 1000:
        health_status["status"] = "degraded"
        health_status["issues"] = ["任务数量过多"]
    
    return SuccessResponse(
        data=health_status,
        message="系统健康状态检查完成"
    )

# 初始化函数（模拟）
async def initialize_task_service():
    """
    初始化任务服务（模拟）
    """
    global task_id_counter, tasks_db
    
    # 添加一些示例任务
    sample_tasks = [
        {
            "id": 1,
            "title": "修复登录页面bug",
            "description": "用户报告登录页面在移动设备上显示异常",
            "priority": TaskPriority.HIGH,
            "status": TaskStatus.IN_PROGRESS,
            "due_date": datetime.now() + timedelta(days=2),
            "assignee_ids": [1, 2],
            "tags": ["bug", "frontend", "mobile"],
            "created_by": 1,
            "created_at": datetime.now() - timedelta(days=1),
            "updated_at": datetime.now() - timedelta(hours=3),
            "completed_at": None
        },
        {
            "id": 2,
            "title": "编写API文档",
            "description": "为新的用户管理API编写详细的文档",
            "priority": TaskPriority.MEDIUM,
            "status": TaskStatus.PENDING,
            "due_date": datetime.now() + timedelta(days=5),
            "assignee_ids": [3],
            "tags": ["documentation", "api"],
            "created_by": 2,
            "created_at": datetime.now() - timedelta(hours=12),
            "updated_at": datetime.now() - timedelta(hours=12),
            "completed_at": None
        },
        {
            "id": 3,
            "title": "性能优化",
            "description": "优化数据库查询性能，减少响应时间",
            "priority": TaskPriority.CRITICAL,
            "status": TaskStatus.COMPLETED,
            "due_date": datetime.now() - timedelta(days=1),
            "assignee_ids": [4, 5],
            "tags": ["performance", "database", "optimization"],
            "created_by": 3,
            "created_at": datetime.now() - timedelta(days=3),
            "updated_at": datetime.now() - timedelta(days=1),
            "completed_at": datetime.now() - timedelta(days=1)
        }
    ]
    
    for task in sample_tasks:
        tasks_db[task["id"]] = task
        task_id_counter = max(task_id_counter, task["id"] + 1)

# 注册函数（供其他插件调用）
def register(app, **dependencies):
    """
    注册任务服务路由
    """
    # 获取OpenAPI服务（如果可用）
    openapi_service = dependencies.get('openapi_service')
    
    if openapi_service:
        # 注册自定义组件
        openapi_service.add_component("TaskPriority", TaskPriority)
        openapi_service.add_component("TaskStatus", TaskStatus)
        openapi_service.add_component("TaskCreate", TaskCreate)
        openapi_service.add_component("TaskResponse", TaskResponse)
        openapi_service.add_component("TaskUpdate", TaskUpdate)
        openapi_service.add_component("TaskFilter", TaskFilter)
    
    # 包含路由
    app.include_router(router)
    
    # 初始化示例数据
    import asyncio
    asyncio.create_task(initialize_task_service())
    
    # 获取日志服务记录信息
    log_service = dependencies.get('log_service')
    if log_service:
        logger = log_service.get_logger(__name__)
        logger.info("任务服务高级功能示例已注册")

# 如果直接运行，创建测试应用
if __name__ == "__main__":
    from fastapi import FastAPI
    import uvicorn
    
    app = FastAPI(title="Task Service Example")
    
    # 模拟依赖
    class MockLogService:
        def get_logger(self, name):
            class MockLogger:
                def info(self, msg): print(f"[INFO] {msg}")
                def error(self, msg): print(f"[ERROR] {msg}")
            return MockLogger()
    
    # 注册插件
    register(app, log_service=MockLogService())
    
    print("启动示例服务...")
    uvicorn.run(app, host="0.0.0.0", port=8000)

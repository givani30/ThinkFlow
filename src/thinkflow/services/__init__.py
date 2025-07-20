"""
Service layer for ThinkFlow - Business logic abstraction.

This layer provides a consistent interface for thought management that works
with both local database access (Week 1) and API access (Week 2).
"""

from .models import (
    DashboardData,
    ThoughtData,
    AIInteractionData,
    ThoughtWithInteractions,
    SearchResult,
    SearchRequest,
    ThoughtUpdateRequest,
    ThoughtCreateRequest,
    DashboardStats
)

from .thought_service import ThoughtService, AsyncThoughtService

from .factory import (
    get_thought_service,
    get_async_thought_service,
    get_service_factory,
    get_thought_service_cached,
    force_local_service,
    service_health_check,
    container_is_healthy
)

__all__ = [
    # Models
    'DashboardData',
    'ThoughtData', 
    'AIInteractionData',
    'ThoughtWithInteractions',
    'SearchResult',
    'SearchRequest',
    'ThoughtUpdateRequest',
    'ThoughtCreateRequest',
    'DashboardStats',
    
    # Services
    'ThoughtService',
    'AsyncThoughtService',
    
    # Factory functions
    'get_thought_service',
    'get_async_thought_service',
    'get_service_factory',
    'get_thought_service_cached',
    'force_local_service',
    'service_health_check',
    'container_is_healthy'
]
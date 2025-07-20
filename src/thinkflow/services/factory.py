"""
Service factory for seamless transition between local and API implementations.
"""
from typing import Union
from sqlmodel import Session

from ..database import get_db_session
from ..config import get_config
from .thought_service import ThoughtService, AsyncThoughtService


def container_is_healthy(url: str = "http://localhost:8000") -> bool:
    """Check if the container API is healthy and available."""
    try:
        import httpx
        with httpx.Client(timeout=1.0) as client:
            response = client.get(f"{url}/health")
            return response.status_code == 200
    except:
        return False


def get_thought_service() -> ThoughtService:
    """
    Factory that chooses local vs API service based on container availability.
    
    Returns:
        ThoughtService: Local implementation (Week 1) or API implementation (Week 2)
    """
    config = get_config()
    
    # Week 2: Check for container availability
    # For now, always return local service
    container_url = getattr(config, 'container_url', 'http://localhost:8000')
    use_container = getattr(config, 'use_container', False)
    
    if use_container and container_is_healthy(container_url):
        # Week 2: Return API service when container is available
        # return AsyncThoughtService(container_url)  # Will be async in Week 2
        pass
    
    # Week 1: Always return local service
    return ThoughtService(get_db_session)


def get_async_thought_service() -> AsyncThoughtService:
    """
    Get async thought service for API integration (Week 2).
    """
    config = get_config()
    container_url = getattr(config, 'container_url', 'http://localhost:8000')
    return AsyncThoughtService(container_url)


class ServiceFactory:
    """Service factory with configurable fallback logic."""
    
    def __init__(self, force_local: bool = False):
        """
        Initialize service factory.
        
        Args:
            force_local: Force local service even if container is available
        """
        self.force_local = force_local
        self._thought_service = None
    
    def get_thought_service(self) -> ThoughtService:
        """Get thought service with caching."""
        if self._thought_service is None:
            if self.force_local:
                self._thought_service = ThoughtService(get_db_session)
            else:
                self._thought_service = get_thought_service()
        
        return self._thought_service
    
    def reset_cache(self):
        """Reset cached service instance."""
        self._thought_service = None
    
    def health_check(self) -> dict:
        """Check health of all available services."""
        config = get_config()
        container_url = getattr(config, 'container_url', 'http://localhost:8000')
        
        # Check local service
        local_healthy = True
        try:
            service = ThoughtService(get_db_session)
            # Quick test - try to get dashboard data with limit 1
            service.get_dashboard_data(limit=1)
        except Exception as e:
            local_healthy = False
        
        # Check container service
        container_healthy = container_is_healthy(container_url)
        
        return {
            'local_service': {
                'healthy': local_healthy,
                'type': 'local_database'
            },
            'container_service': {
                'healthy': container_healthy,
                'type': 'api_service',
                'url': container_url
            },
            'active_service': 'container' if container_healthy and not self.force_local else 'local'
        }


# Global factory instance
_service_factory = ServiceFactory()


def get_service_factory() -> ServiceFactory:
    """Get the global service factory instance."""
    return _service_factory


def reset_service_factory():
    """Reset the global service factory (useful for testing)."""
    global _service_factory
    _service_factory = ServiceFactory()


# Convenience functions
def get_thought_service_cached() -> ThoughtService:
    """Get thought service using global factory cache."""
    return _service_factory.get_thought_service()


def force_local_service() -> ThoughtService:
    """Force local service regardless of container availability."""
    return ThoughtService(get_db_session)


def service_health_check() -> dict:
    """Check health of all services."""
    return _service_factory.health_check()
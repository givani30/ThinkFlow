"""
Entry point for running the ThinkFlow daemon
"""

import uvicorn
from .app import app
from ..config import get_config


def main():
    """
    Run the daemon using uvicorn
    """
    config = get_config()
    uvicorn.run(
        app,
        host=config.daemon.host,
        port=config.daemon.port,
        log_level=config.daemon.log_level,
        access_log=True
    )


if __name__ == "__main__":
    main()
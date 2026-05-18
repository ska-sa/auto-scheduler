"""
Logging configuration for KAT-RL Scheduler
"""
import logging
import logging.config
import os

# Logging configuration dictionary
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            'datefmt': '%Y-%m-%d %H:%M:%S'
        },
        'detailed': {
            'format': '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
            'datefmt': '%Y-%m-%d %H:%M:%S'
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'level': 'DEBUG',
            'formatter': 'standard',
            'stream': 'ext://sys.stdout'
        },
        'file': {
            'class': 'logging.FileHandler',
            'level': 'DEBUG',
            'formatter': 'detailed',
            'filename': 'logs/scheduler.log'
        },
    },
    'root': {
        'level': 'INFO',
        'handlers': ['console', 'file']
    },
    'loggers': {
        'environment': {
            'level': 'DEBUG',
            'handlers': ['console', 'file'],
            'propagate': False
        },
        'main': {
            'level': 'INFO',
            'handlers': ['console', 'file'],
            'propagate': False
        },
        'simple_heuristic': {
            'level': 'INFO',
            'handlers': ['console', 'file'],
            'propagate': False
        },
        'data_loaders': {
            'level': 'INFO',
            'handlers': ['console', 'file'],
            'propagate': False
        },
        'train': {
            'level': 'INFO',
            'handlers': ['console', 'file'],
            'propagate': False
        },
    }
}


def setup_logging():
    """
    Setup logging configuration.
    Call this function at the start of your application.
    """
    # Ensure logs directory exists
    os.makedirs('logs', exist_ok=True)
    
    logging.config.dictConfig(LOGGING_CONFIG)
    logger = logging.getLogger(__name__)
    logger.info("Logging configured successfully")

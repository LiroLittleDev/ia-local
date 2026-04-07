import logging

LOG_FORMAT = "[%(levelname)s] %(asctime)s - %(name)s: %(message)s"

logging.basicConfig(format=LOG_FORMAT, level=logging.INFO)


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    return logger

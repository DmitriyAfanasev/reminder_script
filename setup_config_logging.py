import logging


log_format: str = (
    "[%(asctime)s] | "
    "%(name)-20s | "
    "%(levelname)-8s | "
    "%(message)s (%(filename)s:%(lineno)d)"
)
date_format: str = "%Y-%m-%d %H:%M:%S"


def setup_logger():
    logging.basicConfig(
        level=logging.DEBUG,
        format=log_format,
        datefmt=date_format,
    )

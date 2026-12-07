"""Structured (key=value) logging to stderr."""
import logging

from app import config


def setup():
    logging.basicConfig(level=config.LOG_LEVEL, format="ts=%(asctime)s level=%(levelname)s logger=%(name)s msg=%(message)s",
                        datefmt="%Y-%m-%dT%H:%M:%S")

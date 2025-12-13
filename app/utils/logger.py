import logging, os, sys
from logging.handlers import RotatingFileHandler

def configure_logging(level=logging.INFO, log_dir="logs"):
    os.makedirs(log_dir, exist_ok=True)
    LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
    fh = RotatingFileHandler(os.path.join(log_dir, "app.log"), maxBytes=10*1024*1024, backupCount=5, encoding="utf-8")
    fh.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
    eh = RotatingFileHandler(os.path.join(log_dir, "error.log"), maxBytes=10*1024*1024, backupCount=5, encoding="utf-8")
    eh.setLevel(logging.ERROR)
    eh.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
    logging.basicConfig(level=level, handlers=[ch, fh, eh])

def get_logger(name=None, level=logging.INFO):
    configure_logging(level=level)
    return logging.getLogger(name)

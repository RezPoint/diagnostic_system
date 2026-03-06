import logging
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from config import PATHS

def setup_logger():
    if not os.path.exists(PATHS['logs']):
        os.makedirs(PATHS['logs'])
    
    logger = logging.getLogger('diagnostic')
    logger.setLevel(logging.INFO)
    
    # Чтобы не добавлять хендлеры повторно при перезапуске
    if not logger.handlers:
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        
        fh = logging.FileHandler(os.path.join(PATHS['logs'], 'diagnostic.log'), encoding='utf-8')
        fh.setFormatter(formatter)
        logger.addHandler(fh)
        
        ch = logging.StreamHandler(sys.stdout)
        ch.setFormatter(formatter)
        logger.addHandler(ch)
        
    return logger

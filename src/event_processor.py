import logging
from datetime import datetime, timezone
from typing import Dict, Optional
from loki_utils import push_to_loki,log_format
from event_store import EventStorage
import json

logger = logging.getLogger(__name__)

def process_event(event: dict, conf: dict, LOKI_URL:str = 'http://localhost:3100/loki/api/v1/push', HEADERS: Optional[Dict[str, str]] = None) -> None:
    evo = event["object"]
    uid = evo.metadata.uid
    count = evo.count
    lasttime = evo.last_timestamp if evo.last_timestamp else datetime.now(timezone.utc)
    lasttime = lasttime.replace(tzinfo=timezone.utc)
    PUSH_INTERVAL_SECONDS = conf.get("push_interval_seconds", 60)
    store = EventStorage(conf)
    cached = store.get_event(uid)
    with open("../conf/config.json", "r", encoding="utf-8") as f:
        conf = json.load(f)
    if cached:
        cached_lasttime = cached["lasttime"]
        delta = (lasttime - cached_lasttime).total_seconds()
        if delta > PUSH_INTERVAL_SECONDS:
            if cached["count"] != count or cached["lasttime"] != lasttime.strftime("%Y-%m-%dT%H:%M:%SZ"):
                cached["count"] = count
                cached["lasttime"] = lasttime.strftime("%Y-%m-%dT%H:%M:%SZ")
                store.update_event(uid, count, lasttime)
                newdata = log_format(event)
                push_to_loki(newdata, logger, LOKI_URL, HEADERS)
                if conf["ENABLE_DETAILED"] == True:
                    detailed_logger = logging.getLogger("detailed")
                    detailed_logger.info(f"===========================================")
            else:
                logger.debug(f"进行缓存检查，但事件 {uid} 未有变化，跳过推送！")
    else:
        logger.info(f"发现新事件: {uid}, count={count}, lasttime={lasttime}, 开启事件推送...")
        log_line = log_format(event)
        store.update_event(uid, count, lasttime)
        push_to_loki(log_line, logger, LOKI_URL, HEADERS)
        if conf["ENABLE_DETAILED"] == True:
            detailed_logger = logging.getLogger("detailed")
            detailed_logger.info(f"===========================================")

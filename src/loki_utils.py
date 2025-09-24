import requests
import json
import traceback
import time
from typing import Dict, Optional
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

def log_format(event_obj: dict) -> json:
    evo = event_obj.get("object","")
    ev_type = event_obj.get("type","")
    ev_ctime = evo.metadata.creation_timestamp if evo.metadata.creation_timestamp else datetime.utcnow()
    ev_ctime = ev_ctime.replace(tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    evo_involved_ob = evo.involved_object
    type = evo.type
    reason = evo.reason
    message = evo.message
    count = evo.count if evo.count else 1
    namespace = evo_involved_ob.namespace
    name = evo_involved_ob.name
    kind = evo_involved_ob.kind
    source = evo.source.component if evo.source.component else "Unknown"
    host = evo.source.host if evo.source.host else "Unknown"
    # firsttime = int(evo.first_timestamp.timestamp() * 1e9) if evo.first_timestamp else int(time.time() * 1e9)
    firsttime = evo.first_timestamp if evo.first_timestamp else datetime.utcnow()
    firsttime = firsttime.replace(tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # lasttime = int(evo.last_timestamp.timestamp() * 1e9) if evo.last_timestamp else int(time.time() * 1e9)
    lasttime = evo.last_timestamp if evo.last_timestamp else datetime.utcnow()
    lasttime = lasttime.replace(tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    uid = evo.metadata.uid

    try:
        log_line = {
            "ev_type": ev_type,
            "ev_ctime": ev_ctime,
            "name": name,
            "type": type,
            "kind": kind,
            "namespace": namespace,
            "reason": reason,
            "message": message,
            "count": count,
            "firsttime": firsttime,
            "lasttime": lasttime,
            "source": source,
            "host": host,
            "uid": uid
        }
    except (TypeError, ValueError) as e:
        log_line = ""
        logger.error(f"改日志记录 JSON 转换失败: {e}")
        logger.debug(traceback.format_exc())

    with open("../conf/config.json", "r", encoding="utf-8") as f:
        conf = json.load(f)
        if conf["ENABLE_DETAILED"] == True:
            detailed_logger = logging.getLogger("detailed")
            detailed_logger.info(json.dumps(log_line, ensure_ascii=False))

    return log_line

def push_to_loki(log: dict, logger: Optional[logging.Logger], LOKI_URL:str = 'http://localhost:3100/loki/api/v1/push', HEADERS: Optional[Dict[str, str]] = None) -> None:
    payload = {
        "streams": [
            {
                "stream": {
                    "app": "kube-event",
                    "type": log.get("type","Unknown"),
                    "namespace": log.get("namespace","Unknown"),
                    "reason": log.get("reason","Unknown"),
                    "kind": log.get("kind","Unknown")
                },
                "values": [
                    [str(int(time.time() * 1e9)), json.dumps(log, ensure_ascii=False)]
                ],
            }
        ]
    }
    try:
        resp = requests.post(LOKI_URL, json=payload, headers=HEADERS, timeout=5)
        if resp.status_code != 204:
            logger.error(f"Loki push failed: {resp.status_code} {resp.text}")
        else:
            logger.info(f"[{log.get('name')}] Loki push successful")
    except Exception as e:
        logger.error(f"Error pushing to Loki: {e}")

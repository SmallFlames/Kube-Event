import json
import yaml
from kubernetes import client, config as k8s_config, watch
from kubernetes.config.config_exception import ConfigException
import pyfiglet
import logging
import logging.config
import traceback
from typing import Tuple, Dict
import os
import time
from event_processor import process_event
from loki_utils import log_format, push_to_loki

def init_config() -> Tuple[logging.Logger, Dict]:
    LOG_DIR = "../logs"
    if not os.path.exists(LOG_DIR):
        os.makedirs(LOG_DIR)

    try:
        with open("../conf/logging.yaml", "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
            logging.config.dictConfig(config)
        logger = logging.getLogger(__name__)
        banner_logger = logging.getLogger("detailed")
        banner = pyfiglet.figlet_format("Kube-Event")
        banner_logger.info("\n" + banner)
        logger.info("日志系统初始化完成")
    except Exception as e:
        print(f"日志系统初始化失败：{e}")
        traceback.print_exc()
        logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        logger = logging.getLogger(__name__)
        banner_logger = logging.getLogger("banner")
        if not banner_logger.handlers:
            banner_handler = logging.StreamHandler()
            banner_handler.setFormatter(logging.Formatter("%(message)s"))
            banner_logger.addHandler(banner_handler)
        banner_logger.setLevel(logging.INFO)
        banner = pyfiglet.figlet_format("Kube-Event")
        banner_logger.info("\n" + banner)
        logger.warning("日志系统初始化失败，已启用 basicConfig 作为兜底日志配置")

    try:
        with open("../conf/config.json", "r", encoding="utf-8") as f:
            conf = json.load(f)
            logger.info("config.json 配置加载完成")
    except FileNotFoundError:
        logger.error("config.json not found")
        raise
    except json.JSONDecodeError:
        logger.error(f"配置文件格式不合法,请仔细检查配置文件！")
        raise

    try:
        k8s_config.load_incluster_config()
        logger.info("in-cluster kubeconfig 加载完成")
    except ConfigException:
        k8s_config.load_kube_config()
        logger.info("本地 kubeconfig 加载完成")
    except Exception as e:
        logger.error(f"K8s 配置加载失败: {e}")
        traceback.print_exc()

    return logger, conf


if __name__ == "__main__":
    logger, conf = init_config()
    v1 = client.CoreV1Api()
    w = watch.Watch()
    LOKI_URL = conf["LOKI_URL"]
    HEADERS = {"Content-Type": "application/json", "X-Scope-OrgID": "tenantID"}
    DEDUPLICATE = conf.get("DEDUPLICATE", 0)
    first_batch = True
    while True:
        try:
            for event in w.stream(v1.list_event_for_all_namespaces, timeout_seconds=60):
                # print(f"=======================")
                # print(event)
                # exit(0)
                if first_batch and event["type"] == "ADDED":
                    continue
                first_batch = False
                if DEDUPLICATE != 0:
                    log_line = log_format(event)
                    push_to_loki(log_line, logger, LOKI_URL, HEADERS)
                else:
                    process_event(event, conf, LOKI_URL, HEADERS)
        except Exception as e:
            logger.warning(f"watch 出错: {e}, 重新连接...")
            time.sleep(2)

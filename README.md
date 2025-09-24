# 📦 Kube-Event

[![Kubernetes](https://img.shields.io/badge/Kubernetes-Event-blue?logo=kubernetes)](https://kubernetes.io/)
[![Docker](https://img.shields.io/badge/Docker-Supported-green?logo=docker)](https://www.docker.com/)
[![Loki](https://img.shields.io/badge/Loki-Integration-orange?logo=grafana)](https://grafana.com/oss/loki/)
[![Grafana](https://img.shields.io/badge/Grafana-Dashboard-yellow?logo=grafana)](https://grafana.com/)

Kube-Event 是一个轻量级工具，用于采集 **Kubernetes Events** 并推送到 **Loki**，方便在 **Grafana** 中进行统一可视化展示。  
支持 **传统部署** 和 **容器化部署** 两种方式，满足不同场景需求。

---

## 📑 目录

- [特性](#-特性)
- [一、传统部署方式](#-一传统部署方式)
- [二、容器化部署方式](#-二容器化部署方式)
  - [1. 下载镜像](#1-下载镜像)
  - [2. 部署清单](#2-部署清单)
- [三、效果展示](#-三效果展示)
- [四、总结](#-四总结)

---

## ✨ 特性

- 🔎 **事件采集**：监听并收集 Kubernetes Events  
- 🚀 **轻量部署**：支持二进制传统部署 & 容器化方式  
- 📊 **日志推送**：自动推送到 Loki，便于 Grafana 展示  
- ⚡ **高可扩展性**：可自定义 Loki 地址、采集频率、是否去重等参数  

---

## 🖥 一、传统部署方式

> 需在 **K8s Master 节点** 部署。

```bash
# 1. 下载软件
wget http://cdn.zzxe.eu.org/download/kube-event.tar.gz
tar xf kube-event.tar.gz && cd kube-event

# 2. 修改配置文件（主要修改 Loki 地址）
vim config.json

# 3. 启动服务
./start.sh

# 4. 停止服务
./stop.sh
```

---

## 🐳 二、容器化部署方式

### 1. 下载镜像

```bash
docker pull registry.cn-beijing.aliyuncs.com/nanxi/kube-event:1.0.1
```

### 2. 部署清单

将以下内容保存为 `kube-event.yaml` 并执行：

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: kube-event-sa
  namespace: default
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: kube-event-reader
rules:
- apiGroups: [""]
  resources: ["events"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: kube-event-reader-binding
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: kube-event-reader
subjects:
- kind: ServiceAccount
  name: kube-event-sa
  namespace: default
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: kube-event-conf
data:
  config.json: |
    {
      "LOKI_URL": "http://172.21.0.237:32537/loki/api/v1/push",
      "DATA_DIR": "../data/",
      "DEDUPLICATE": 0,
      "PUSH_INTERVAL_SECONDS": 30,
      "ENABLE_DETAILED": false
    }
  logging.yaml: |
    version: 1
    disable_existing_loggers: False
    formatters:
      standard:
        format: "%(asctime)s [%(levelname)s] %(name)s:%(lineno)d - %(message)s"
      message_only:
        format: "%(message)s"
    handlers:
      console:
        class: logging.StreamHandler
        level: INFO
        formatter: standard
        stream: ext://sys.stdout
      file:
        class: logging.handlers.TimedRotatingFileHandler
        level: DEBUG
        formatter: standard
        filename: ../logs/app.log
        when: midnight
        backupCount: 7
        encoding: utf-8
      detailed_console:
        class: logging.StreamHandler
        level: INFO
        formatter: message_only
        stream: ext://sys.stdout
      detailed_file:
        class: logging.handlers.TimedRotatingFileHandler
        level: DEBUG
        formatter: message_only
        filename: ../logs/app.log
        when: midnight
        backupCount: 7
        encoding: utf-8
    loggers:
      detailed:
        level: INFO
        handlers: [detailed_console,detailed_file]
        propagate: false
    root:
      level: DEBUG
      handlers: [console,file]
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: kube-event
  namespace: default
spec:
  replicas: 1
  selector:
    matchLabels:
      app: kube-event
  template:
    metadata:
      labels:
        app: kube-event
    spec:
      serviceAccountName: kube-event-sa 
      containers:
      - name: kube-event
        image: kube-event:1.0.1
        volumeMounts:
        - name: conf-volume
          mountPath: /app/conf
        - name: log-volume
          mountPath: /app/logs
        - name: catche-data
          mountPath: /app/data
      volumes:
      - name: conf-volume
        configMap:
          name: kube-event-conf
      - name: log-volume
        hostPath:
          path: /var/log/kube-event/logs
          type: DirectoryOrCreate 
      - name: catche-data
        hostPath:
          path: /var/log/kube-event/data
          type: DirectoryOrCreate
```

---

## 🎨 三、效果展示

### ✅ 启动成功日志

![启动成功](https://img2024.cnblogs.com/blog/3413000/202509/3413000-20250922225517771-567058884.png)

---

### 📊 Grafana Dashboard

* 推荐使用 **Grafana 模板编号：17882**
* 模板原为 `k8s-event-exporter`，只需在数据源配置时修改 **查询 SQL**

![Grafana 面板](https://img2024.cnblogs.com/blog/3413000/202509/3413000-20250922225544054-2093970836.png)

---

### 📈 Loki 推送数据示例

![示例1](https://img2024.cnblogs.com/blog/3413000/202509/3413000-20250922225623034-1944054914.png)
![示例2](https://img2024.cnblogs.com/blog/3413000/202509/3413000-20250922225634963-2107240163.png)
![示例3](https://img2024.cnblogs.com/blog/3413000/202509/3413000-20250922225646852-658673738.png)

---

## 📖 四、总结

* **传统部署方式**：适合测试和快速验证
* **容器化部署方式**：更推荐，便于与 Kubernetes 深度集成
* 搭配 **Loki + Grafana**，即可快速构建 **K8s Event 监控可视化方案**

---

💡 欢迎提交 PR 或 Issue 来优化此项目！

### 配置文件参数说明

---
> 配置文件 ---  config.json
```angular2html
  - LOKI_URL: 指定推送的loki地址，示例："http://172.21.0.237:32537/loki/api/v1/push"
  - DEDUPLICATE: 是否开起数据重复检查, 0表示默认值开启，1表示禁止
  - PUSH_INTERVAL_SECONDS: 指定发送时间间隔，配合DEDUPLICATE一起使用，单独指定无意义
```
> 配置文件 --- logging.yaml
```angular2html

```
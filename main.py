"""
Auto-generated companion code from DevOS blog post.
Run: python main.py
"""

# 下面直接给可跑通的代码和配置，我拆成两部分：vLLM 部署和 Kong 配置。**这段代码解决推理服务的启动**，用 Docker 一键拉起，暴露 OpenAI 兼容接口。
# 要预先下载好 DeepSeek-R1 模型，放在 /data/model/deepseek-r1
docker run -d --gpus all \
  --name vllm-deepseek \
  -p 8000:8000 \
  -v /data/model:/models \
  vllm/vllm-openai:latest \
  --model /models/deepseek-r1 \
  --tensor-parallel-size 2 \    # 双卡，用张量并行
  --max-model-len 8192 \
  --enable-prefix-caching \     # 开启前缀缓存，相同 system prompt 能秒出
  --gpu-memory-utilization 0.92


# ---
# **接下来的 Kong 配置解决多租户鉴权、限流和 token 消耗透传的问题。** 我用 Kong 的 decK 格式（声明式）给出，你复制粘贴扔进 Kong 就能生效。
# kong-config.yaml
_format_version: "3.0"
services:
  - name: deepseek-r1
    url: http://vllm-deepseek:8000/v1   # 指向 vLLM 容器
    routes:
      - name: deepseek-chat
        paths:
          - /chat
        strip_path: false               # 保留 /chat 后缀，透传给 vLLM
    plugins:
      - name: key-auth                  # 启用 API Key 认证
        config:
          key_names: ["apikey"]         # 从 header 或 query 取 key
      - name: rate-limiting
        config:
          minute: 100                   # 每个租户每分钟最多100请求
          policy: local                 # 单节点限流，多节点用 redis
      - name: http-log                 # 日志推送到计费系统
        config:
          http_endpoint: http://billing-collector:3000/log
          method: POST
          timeout: 2000
          keepalive: 60000
# 消费者的 API Key 定义
consumers:
  - username: tenant_a
    keyauth_credentials:
      - key: sk-tenantA-xxxxx
  - username: tenant_b
    keyauth_credentials:
      - key: sk-tenantB-yyyyy


# ---
# 如果你也用 vLLM + Kong，一条命令就能跑起来我的 collector 原型（Node.js），直接接收 http-log 并打印 token 消耗：
npx -y @baofugege/vllm-kong-billing-collector --port 3000

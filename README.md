# 把DeepSeek-R1部署从Transformers切换到vLLM，吞吐量暴增14倍

> 本文配套源码。完整文章见 [DevOS Blog](https://github.com/baofugege)

凌晨2点被运营电话吵醒——“计费系统为什么扣了用户两次钱？”爬起来一看，我们的模型API服务在并发超过5时就开始排队超时，我临时加的“重试去重逻辑”被高负载击穿，直接导致重复扣费。这就是半年前我用HuggingFace Transformers + FastAPI 自建推理服务的真实写照。那时候的架构，就像一个用胶带缠起来的水管，随时可能崩。直到我们全面迁移到vLLM + Kong，才把并发、计费、多租户这三座大山一并搬开。这篇文章就是我从血泪里趟出来的实战记录，全程干货，可以直接抄作业。

## 问题拆解：为什么原方案撑不到双十一

我们的场景很直白：对外提供DeepSeek-R1的文本生成API，按token计费，多个客户（租户）各自有独立的API Key和额度限制。起初团队人少，我直接用Transformers加载模型，外层套FastAPI，再手撸了一套Key校验和计数逻辑写入MySQL。

## 快速开始

```bash
git clone https://github.com/baofugege/把deepseek-r1部署从transformers切换到vllm吞吐量暴增.git
pip install -r requirements.txt  # 如果有依赖
python main.py
```

## 代码结构

- **下面直接给可跑通的代码和配置，我拆成两部分：vLLM 部署和 Kong 配置。**这段代码解决推理服务的启动**，用 Docker 一键拉起，暴露 OpenAI**
- ****接下来的 Kong 配置解决多租户鉴权、限流和 token 消耗透传的问题。** 我用 Kong 的 decK 格式（声明式）给出，你复制粘贴扔进 Kong**
- **如果你也用 vLLM + Kong，一条命令就能跑起来我的 collector 原型（Node.js），直接接收 http-log 并打印 token 消耗：**

## License

MIT

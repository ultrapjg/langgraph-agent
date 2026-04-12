# LangChain 미들웨어 보고서

## 개요

LangChain 1.0에서는 에이전트, LLM, 툴 호출 앞뒤를 가로채서 공통 로직을 주입할 수 있는 **미들웨어(middleware) 패턴**을 도입했다. 미들웨어는 모델 호출 전후 또는 툴 호출 전후에 개입해, 요청·응답을 수정하거나 호출을 제어하는 기능을 플러그인처럼 추가하는 데 사용된다. 공식 레퍼런스에 따르면, LangChain은 여러 가지 사전 구현된(prebuilt) 미들웨어를 제공하며, 각 미들웨어는 특정 훅(hook)을 기준으로 동작한다. 대표적인 예시는 다음과 같다.

- `SummarizationMiddleware`: 대화 히스토리가 길어져 토큰 한도에 접근할 때 자동으로 대화 내용을 요약해 컨텍스트 길이를 관리한다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)
- `HumanInTheLoopMiddleware`: 도구(tool)를 호출하기 전에 인간의 승인을 요구하는 휴먼 인 더 루프(HITL) 제어를 제공한다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)
- `ModelCallLimitMiddleware` / `ToolCallLimitMiddleware`: 모델 및 툴 호출 횟수를 추적하고 제한해 비용 과다 발생을 방지한다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)
- `ModelFallbackMiddleware`: 기본 모델 호출에 실패했을 때 자동으로 대체 모델로 폴백한다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)
- `ToolRetryMiddleware`: 실패한 툴 호출을 지수 백오프(exponential backoff) 전략으로 자동 재시도한다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)
- `LLMToolSelectorMiddleware`: 메인 모델을 호출하기 전에 LLM을 사용해 실제로 사용할 툴 서브셋을 선택해, 불필요한 툴 노출을 줄인다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)
- `LLMToolEmulator`: 실제 툴 실행 대신 LLM을 이용해 툴 동작을 에뮬레이션하여 테스트할 수 있게 한다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)

DeepWiki에서 정리된 비공식 자료에 따르면, 각 미들웨어는 어떤 훅을 사용하는지가 명시돼 있으며, 예를 들어 `ModelFallbackMiddleware`, `ModelRetryMiddleware`는 `wrap_model_call` 훅을, `ToolRetryMiddleware`는 `wrap_tool_call` 훅을 사용해 호출 과정을 감싼다. `ModelCallLimitMiddleware`는 `before_model`, `ToolCallLimitMiddleware`는 `after_model` 훅을 사용해 호출 횟수를 기록·제어하며, `ContextEditingMiddleware`는 토큰 한도 초과 시 메시지를 정리하는 용도로 `wrap_model_call` 훅을 활용한다. [출처: DeepWiki Middleware Implementations](https://deepwiki.com/langchain-ai/langchain/4.2-middleware-implementations)

또한 GitHub 이슈에서는 LangChain 1.0의 미들웨어 패턴을 활용한 구체적인 사용 예가 제시된다. 예를 들어 Anthropic 통합에는 프롬프트 캐싱을 위한 `AnthropicPromptCachingMiddleware`가 이미 존재하며, 사용자는 다음과 같이 미들웨어 리스트에 추가해 사용할 수 있다. [출처: langchain-aws GitHub 이슈](https://github.com/langchain-ai/langchain-aws/issues/723)

```python
from langchain_anthropic.middleware import AnthropicPromptCachingMiddleware

middleware = [AnthropicPromptCachingMiddleware(ttl="5m")]
```

동일한 패턴을 AWS Bedrock 통합에 적용하기 위해, `BedrockPromptCachingMiddleware`를 추가해 달라는 요청도 존재한다. [출처: langchain-aws GitHub 이슈](https://github.com/langchain-ai/langchain-aws/issues/723)

종합하면, LangChain 미들웨어는 (1) 요청/응답 변형(요약, 컨텍스트 편집, PII 처리 등), (2) 호출 제어(콜 횟수 제한, 재시도, 폴백, 휴먼 승인 등), (3) 편의 기능(툴 자동 선택, ToDo 계획, 프롬프트 캐싱 등)을 공통 레이어로 주입하는 수단으로 설계됐다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware), [출처: DeepWiki Middleware Implementations](https://deepwiki.com/langchain-ai/langchain/4.2-middleware-implementations)

## 기본 사용법

공식 레퍼런스는 미들웨어를 에이전트나 런타임 구성 시 리스트 형태로 주입하는 패턴을 제시한다. 구체적인 코드 예시는 문서마다 다르지만, 공통적으로 "미들웨어를 배열에 담아 에이전트 또는 런타임 초기화 시 넘긴다"는 구조를 따른다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)

GitHub 이슈에서 Anthropic 프롬프트 캐싱 미들웨어를 사용하는 예시는 다음과 같다. [출처: langchain-aws GitHub 이슈](https://github.com/langchain-ai/langchain-aws/issues/723)

```python
from langchain_anthropic.middleware import AnthropicPromptCachingMiddleware

middleware = [AnthropicPromptCachingMiddleware(ttl="5m")]

# 이후 에이전트/체인/런타임 생성 시 middleware 목록을 인자로 전달하는 패턴을 따른다
# (이슈에서는 구체적인 에이전트 생성 코드까지는 제시하지 않지만,
#  "LangChain 1.0 introduces the middleware pattern for agent customization"라고 명시하고
#  해당 미들웨어를 middleware 리스트에 넣어 사용하는 예를 제공한다.)
```

DeepWiki 자료에 따르면, 각 미들웨어는 내부적으로 특정 훅을 구현해 LangChain 런타임의 호출 흐름에 개입한다. 예를 들면 다음과 같다. [출처: DeepWiki Middleware Implementations](https://deepwiki.com/langchain-ai/langchain/4.2-middleware-implementations)

- `ModelFallbackMiddleware`, `ModelRetryMiddleware`: `wrap_model_call` 훅을 통해 모델 호출을 감싸 에러 발생 시 폴백 또는 재시도를 수행한다.
- `ToolRetryMiddleware`: `wrap_tool_call` 훅으로 툴 호출을 감싸 실패 시 재시도 로직을 적용한다.
- `ModelCallLimitMiddleware` (`before_model` 훅), `ToolCallLimitMiddleware` (`after_model` 훅): 모델/툴 호출 전후에 카운터를 증가시키고 한도를 초과할 경우 호출을 차단한다.
- `ContextEditingMiddleware`: `wrap_model_call` 훅에서 토큰 한도 초과가 예상될 때 메시지 일부를 제거하거나 요약해 컨텍스트를 조정한다.

이처럼 미들웨어는 런타임 내부 훅에 연결되어 동작하지만, 사용자 입장에서는 미들웨어 클래스를 import한 뒤 인스턴스를 생성해 `middleware=[...]` 리스트에 포함시키는 방식으로 사용하는 것이 일반적인 패턴이다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware), [출처: DeepWiki Middleware Implementations](https://deepwiki.com/langchain-ai/langchain/4.2-middleware-implementations), [출처: langchain-aws GitHub 이슈](https://github.com/langchain-ai/langchain-aws/issues/723)

## 주의사항

1. **문서/라이브러리 버전 차이**  
   DeepWiki 페이지는 LangChain 공식 문서가 아니라 제3자 정리 자료이며, 표에 제시된 훅 이름과 목록은 해당 시점의 코드 베이스를 기준으로 한다. LangChain 버전 업에 따라 미들웨어 클래스 이름, 훅 구조, 동작 세부사항이 변경될 수 있으므로, 실제 구현 시에는 반드시 최신 공식 레퍼런스를 우선 확인하는 것이 필요하다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware), [출처: DeepWiki Middleware Implementations](https://deepwiki.com/langchain-ai/langchain/4.2-middleware-implementations)

2. **공식 지원 여부 확인 필요**  
   GitHub 이슈에서 AWS Bedrock용 `BedrockPromptCachingMiddleware`는 아직 존재하지 않는 것으로 명시되어 있으며(이슈 시점 기준), 이를 추가해 달라는 요청이 열려 있다. [출처: langchain-aws GitHub 이슈](https://github.com/langchain-ai/langchain-aws/issues/723)  
   따라서 문서나 이슈에서 언급된 미들웨어가 실제로 패키지에 포함되어 있는지, 어떤 버전에서 지원되는지는 설치한 라이브러리 버전과 릴리스 노트를 확인해야 한다.

3. **호출 흐름 및 비용 영향**  
   `ModelRetryMiddleware`, `ToolRetryMiddleware`, `ModelFallbackMiddleware` 등은 실패 시 재시도 또는 대체 모델 호출을 수행하므로, 예상보다 많은 LLM/툴 호출이 발생할 수 있다. 이는 비용 증가 및 지연 시간 증가로 이어질 수 있다. 이러한 미들웨어를 활성화할 때는 호출 한도(`ModelCallLimitMiddleware`, `ToolCallLimitMiddleware`)와 함께 설계하여, 재시도·폴백 로직이 무제한으로 호출을 누적하지 않도록 구성하는 것이 바람직하다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware), [출처: DeepWiki Middleware Implementations](https://deepwiki.com/langchain-ai/langchain/4.2-middleware-implementations)

4. **휴먼 인 더 루프(HITL) 사용 시 운영 고려사항**  
   `HumanInTheLoopMiddleware`는 모델이 제안한 툴 호출에 대해 사람의 승인을 요구하므로, 응답 지연이 증가하고 운영 프로세스(승인 UI, 담당자 워크플로우 등)가 필요하다. GitHub 이슈에서는 해당 미들웨어의 `allowed_decisions`에 "respond"를 추가해, 사용자가 텍스트 응답을 직접 에이전트에 전달할 수 있도록 해 달라는 요청이 제기되어 있다. [출처: HITL Middleware GitHub 이슈](https://github.com/langchain-ai/langchain/issues/34261)  
   이는 HITL 미들웨어를 사용할 때, 승인/거절 외에도 사용자의 직접 응답 입력 등 다양한 운영 시나리오를 고려해야 함을 시사한다.

5. **프롬프트 캐싱 및 외부 서비스 의존성**  
   `AnthropicPromptCachingMiddleware`와 같이 특정 LLM 제공자의 기능(예: Anthropic의 prompt caching)을 활용하는 미들웨어는, 해당 서비스의 API 스펙과 요금 정책에 직접적인 영향을 받는다. 예를 들어 Anthropic 미들웨어는 내부적으로 `modify_model_request`를 사용해 메시지에 `cache_control` 태그를 자동으로 추가한다고 GitHub 이슈에서 설명한다. [출처: langchain-aws GitHub 이슈](https://github.com/langchain-ai/langchain-aws/issues/723)  
   따라서 이런 미들웨어를 사용할 때는 대상 LLM 서비스의 문서(AWS Bedrock, Anthropic 등)와 LangChain 통합 패키지(`langchain_anthropic`, `langchain_aws` 등)의 릴리스 노트를 함께 검토해야 한다.
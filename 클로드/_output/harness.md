# 에이전트 하네스 엔지니어링 보고서

## 1. 에이전트 하네스 개념

여러 자료에 따르면, **에이전트 하네스(agent harness)**는 LLM/AI 에이전트 주변을 감싸는 **오케스트레이션·검증·관측·피드백 레이어 전체**를 의미하는 용어로 사용되고 있다.

- Datadog는 하네스를 이렇게 설명한다.
  - "The agent generates code, **the harness verifies it**, production telemetry validates it, and if something is wrong, **the feedback updates the harness** and the agent tries again."  
    → 에이전트는 산출물을 생성하고, 하네스는 이를 검증·관측하고, 결과에 따라 스스로를 업데이트하는 구조를 가진다. [출처: Datadog 블로그](https://www.datadoghq.com/blog/ai/harness-first-agents/)
- Arize는 신뢰할 수 있는 에이전트 시스템의 기반이 **모델 자체가 아니라 에이전트 하네스**라고 강조한다.  
  - "the foundation of a reliable agent system is not the model itself. It is the agent harness: the orchestration logic, runtime, and telemetry that wraps around the model and governs how it operates." [출처: Arize 블로그](https://arize.com/blog/best-ai-observability-tools-for-autonomous-agents-in-2026/)
  - 즉, 하네스는 모델을 둘러싼 오케스트레이션 로직, 런타임, 텔레메트리(관측)를 포함하는 레이어로 정의된다.

이 정의들을 종합하면, **에이전트 하네스**는 다음과 같이 요약할 수 있다.

- LLM/에이전트가 실제 환경에서 동작할 때, 그 주변에서
  - 실행 흐름을 조정(오케스트레이션)
  - 출력과 행동을 검증(테스트/시뮬레이션/규칙 확인)
  - 내부 상태와 성능을 관측(트레이스/로그/메트릭)
  - 그 결과를 바탕으로 정책·프롬프트·파이프라인을 개선(피드백 루프)
- 하는 **전체 인프라 및 코드/정책 층을 통칭**하는 개념이다.  
  [출처: Datadog 블로그](https://www.datadoghq.com/blog/ai/harness-first-agents/), [출처: Arize 블로그](https://arize.com/blog/best-ai-observability-tools-for-autonomous-agents-in-2026/)


## 2. Datadog의 Harness-First Engineering

Datadog는 "harness-first engineering"이라는 용어로 에이전트 하네스 중심의 개발 철학을 제시한다. [출처: Datadog 블로그](https://www.datadoghq.com/blog/ai/harness-first-agents/)

### 2.1 목표

- "vibe-coding"과 "yolo-deploy"를 피하기 위해, **코드/아티팩트 검증을 자동화하는 하네스를 먼저 설계**하는 접근을 강조한다.
- 사람의 수동 리뷰를 줄이고, 자동화된 체크(테스트, 정형 규칙, 시뮬레이션 등)가 에이전트 산출물의 품질을 판단하도록 설계한다.

### 2.2 기본 흐름

Datadog 글에서 제시하는 하네스 중심 흐름은 다음과 같다. [출처: Datadog 블로그](https://www.datadoghq.com/blog/ai/harness-first-agents/)

1. 에이전트가 코드나 설정 등 산출물을 생성한다.
2. 하네스가 자동 테스트, 정형 제약(formal constraints), 시뮬레이션 등을 사용해 **산출물의 유효성을 검증**한다.
3. 프로덕션 환경의 텔레메트리(관측 데이터)가 실제 동작 결과를 추가로 검증한다.
4. 문제가 발견되면 그 피드백을 바탕으로 **하네스의 규칙·체크·시나리오를 업데이트**한다.
5. 개선된 하네스 하에서 에이전트가 다시 작업을 시도하고, 이 루프를 반복한다.

### 2.3 사용되는 기법

Datadog는 하네스 구현 기법으로 예시적으로 다음을 언급한다. [출처: Datadog 블로그](https://www.datadoghq.com/blog/ai/harness-first-agents/)

- 결정적 시뮬레이션 테스트(deterministic simulation testing)
- 정형 명세(formal specifications)에 기반한 속성 검사
- shadow evaluation: 실제 트래픽과 나란히 배치해 새로운 버전/에이전트를 평가
- observability-driven feedback loops: 관측 데이터(트레이스, 메트릭 등)에 기반한 자동 피드백 루프

이 기법들은 공통적으로 **검증을 빠르고 자동화된 방식으로 수행해, 사람이 수작업으로 할 수 없는 규모의 검증을 하네스가 담당하도록 하는 것**을 목표로 한다. [출처: Datadog 블로그](https://www.datadoghq.com/blog/ai/harness-first-agents/)


## 3. 관측(Observability)와 에이전트 하네스

Arize와 LangChain의 문서는 **에이전트 관측(Observability)**을 하네스의 핵심 구성 요소로 본다.

### 3.1 Arize의 관점

Arize는 에이전트 시스템의 신뢰성 기반이 모델이 아니라 **에이전트 하네스**라고 밝히며, 이 하네스는 다음 요소를 포함한다고 설명한다. [출처: Arize 블로그](https://arize.com/blog/best-ai-observability-tools-for-autonomous-agents-in-2026/)

- 오케스트레이션 로직(에이전트의 루프, 조건 분기, 툴 호출 순서 등)
- 런타임(실행 환경, 리소스 제약)
- 텔레메트리(관측 데이터: 트레이스, 로그, 메트릭 등)

또한, 관측은 단순 로그/메트릭 수준을 넘어, **에이전트가 어떤 경로를 밟아 어떤 결정을 내렸는지**를 파악할 수 있을 정도의 세밀한 트레이싱을 요구한다. Arize는 에이전트 관측 도구를 선택할 때, 단순한 챗봇 모니터링이 아니라 **멀티스텝, 브랜칭 구조를 추적할 수 있는 trace-level evaluation**을 제공하는지를 중시해야 한다고 강조한다. [출처: Arize 블로그](https://arize.com/blog/best-ai-observability-tools-for-autonomous-agents-in-2026/)

### 3.2 LangChain의 Agent Observability

LangChain는 "AI Agent Observability" 문서에서 에이전트 관측을 다음과 같이 정의한다. [출처: LangChain Agent Observability 문서](https://www.langchain.com/articles/agent-observability)

- 에이전트 관측은 **실행의 단계별(step-by-step) 가시성**을 제공한다.
- 어떤 툴이 호출되었는지, 어떤 데이터를 가져왔는지, 어디에서 의도된 경로에서 벗어났는지를 보여준다.
- 에이전트는 비결정적이기 때문에, 같은 입력도 다른 툴 시퀀스·문서 조회·응답을 만들 수 있고, 이 때문에 최종 출력만으로는 문제 원인을 알 수 없다.

LangChain는 효과적인 에이전트 관측을 위해 다음과 같은 요소를 계측해야 한다고 제안한다. [출처: LangChain Agent Observability 문서](https://www.langchain.com/articles/agent-observability)

- 툴 호출 내역 및 입력/출력
- 프롬프트 버전과 컨텍스트(검색 결과 등)
- 모델 출력과 중간 의사결정

이러한 관측 정보는 단순 디버깅을 넘어, **에이전트 평가·테스트 프레임워크**와 연결되어 하네스의 피드백 루프를 구성하는 기반이 된다. [출처: LangChain Agent Observability 문서](https://www.langchain.com/articles/agent-observability), [출처: Arize 블로그](https://arize.com/blog/best-ai-observability-tools-for-autonomous-agents-in-2026/)


## 4. QA/테스트 관점의 Harness Engineering

Test Collab는 QA 관점에서 **Harness Engineering**을 다음과 같이 설명한다. [출처: Test Collab 블로그](https://testcollab.com/blog/harness-engineering)

- OpenAI의 사례(약 백만 줄의 코드를 에이전트가 작성하고, 사람은 시스템을 설계한 사례)를 소개하며, 이를 가능하게 한 것은 **에이전트가 신뢰할 수 있게 일하도록 돕는 환경·스캐폴딩·피드백 루프**, 즉 하네스 엔지니어링이라고 설명한다.
- QA의 역할은 테스트 인프라를 에이전트에게도 이해 가능한 형태로 설계하고, 에이전트가 작성한 테스트/코드를 검증·보완하는 쪽으로 확장된다고 본다.

### 4.1 하네스 엔지니어링의 레벨 (QA 관점)

Test Collab는 하네스 엔지니어링의 수준을 단계적으로 제시한다. 여기서 핵심적인 두 단계는 다음과 같다. [출처: Test Collab 블로그](https://testcollab.com/blog/harness-engineering)

1. **Level 2: Reproducible**
   - 새로운 기여자(사람 또는 에이전트)가 **하나의 명령으로 전체 테스트 스위트를 실행**할 수 있어야 한다.
   - 리뷰어가 반복적으로 지적하는 상위 품질 규칙을 자동 체크로 옮겨, 리뷰 부담을 줄인다.
   - 테스트 환경을 브랜치 단위로 재현 가능하게 설계한다(하나의 명령으로 환경 생성 및 제거).

2. **Level 3: Observable (Agent-Legible)**
   - 테스트/실행 환경이 **에이전트가 이해할 수 있을 정도로 self-describing**해야 한다.
     - 에이전트가 앱을 독립적으로 실행·종료할 수 있는 명령
     - 로그, 메트릭, DOM에 접근하는 방법을 에이전트가 사용할 수 있는 형태로 제공
   - 에이전트가 **테스트의 초안을 작성**하고, QA는 커버리지 갭, 엣지 케이스 등을 검토·보완한다.
   - QA는 플레이크율, 커버리지 추세, 회귀 패턴 등 품질 신호를 관측하고, 이를 에이전트 및 하네스에 피드백하여 시스템 전체 품질을 지속적으로 개선한다.

이 관점에서, 하네스 엔지니어링은 **에이전트가 "테스트 가능한 세계" 속에서 자율적으로 작업할 수 있도록 환경·도구·피드백 루프를 설계하는 일**을 의미한다. [출처: Test Collab 블로그](https://testcollab.com/blog/harness-engineering)


## 5. LangChain 미들웨어와 에이전트 하네스의 연결

LangChain 1.0에서 도입된 **미들웨어 패턴**은, 하네스 엔지니어링 관점에서 보면 **하네스의 제어/보호/편의 레이어를 모듈화하는 구현 수단**으로 해석할 수 있다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware), [출처: Arize 블로그](https://arize.com/blog/best-ai-observability-tools-for-autonomous-agents-in-2026/)

- **제어/보호 레이어**
  - `ModelCallLimitMiddleware`, `ToolCallLimitMiddleware`: 모델/툴 호출 횟수를 제한해 비용 폭주를 방지한다. → 하네스의 rate limit / budget guard 역할. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)
  - `HumanInTheLoopMiddleware`: 특정 툴 호출 전에 인간 승인을 요구해 위험을 통제한다. → 하네스의 approval gate 역할. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)

- **신뢰도 향상 레이어**
  - `ModelRetryMiddleware`, `ToolRetryMiddleware`: 일시적인 오류 발생 시 자동 재시도로 회복력을 높인다. [출처: DeepWiki Middleware Implementations](https://deepwiki.com/langchain-ai/langchain/4.2-middleware-implementations)
  - `ModelFallbackMiddleware`: 기본 모델 실패 시 대체 모델로 폴백한다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)
  - `ContextEditingMiddleware`, `SummarizationMiddleware`: 토큰 한도 초과를 방지하기 위해 컨텍스트를 줄이거나 요약한다. [출처: DeepWiki Middleware Implementations](https://deepwiki.com/langchain-ai/langchain/4.2-middleware-implementations)

- **관측·평가·테스트 지원 레이어**
  - `LLMToolEmulator`: 실제 툴 대신 LLM으로 툴 실행을 에뮬레이션해, 테스트/실험 환경에서 부담을 줄이면서 에이전트 동작을 검증할 수 있게 한다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)
  - `LLMToolSelectorMiddleware`: LLM을 사용해 관련 툴만 선택함으로써, 테스트·실행 시 불필요한 툴 호출을 줄이고 경로를 단순화한다. [출처: LangChain Middleware 레퍼런스](https://reference.langchain.com/python/langchain/middleware)

- **도메인/플랫폼 특화 하네스 컴포넌트**
  - `AnthropicPromptCachingMiddleware`: Anthropic 통합에서 프롬프트 캐싱을 자동화하는 미들웨어로, 하네스 관점에서는 외부 LLM 제공자의 캐싱 기능을 일관된 패턴으로 래핑한 컴포넌트이다. [출처: langchain-aws GitHub 이슈](https://github.com/langchain-ai/langchain-aws/issues/723)
  - AWS Bedrock용 `BedrockPromptCachingMiddleware` 추가 요청 이슈는, 같은 패턴을 다른 플랫폼으로 확장하려는 시도라는 점에서, 하네스 엔지니어링의 재사용성과 플랫폼 추상화 측면을 보여준다. [출처: langchain-aws GitHub 이슈](https://github.com/langchain-ai/langchain-aws/issues/723)

이처럼 LangChain 미들웨어는 **에이전트 하네스의 정책·제어·회복력·테스트 지원 로직을 모듈 단위로 캡슐화한 구현체**로 볼 수 있으며, 하네스 엔지니어링은 이러한 미들웨어들을 적절히 조합·설계하여 전체 에이전트 시스템의 신뢰성과 관측 가능성을 확보하는 작업이라고 정리할 수 있다.


## 6. 에이전트 하네스 엔지니어링 요약 정의

조사한 자료를 기반으로, **에이전트 하네스 엔지니어링**을 다음과 같이 요약할 수 있다.

- **정의(요약)**  
  - LLM/에이전트가 실제 환경에서 자율적으로 동작할 때, 그 동작을 **안전하고 신뢰 가능하게 만들기 위해 필요한 환경·제어·관측·피드백 루프를 설계·구현하는 엔지니어링 실천**.  
  - 초점은 "모델의 지능"이 아니라, "에이전트가 프로덕션에서 **얼마나 잘 통제되고 검증 가능하게 작동하는가**"에 맞춰진다.  
    [출처: Datadog 블로그](https://www.datadoghq.com/blog/ai/harness-first-agents/), [출처: Arize 블로그](https://arize.com/blog/best-ai-observability-tools-for-autonomous-agents-in-2026/), [출처: Test Collab 블로그](https://testcollab.com/blog/harness-engineering)

- **핵심 구성 요소**  
  - 오케스트레이션/런타임: 에이전트 루프, 툴 호출, 브랜칭 로직 등.  
  - 정책/미들웨어: 호출 제한, 재시도, 폴백, 권한, 휴먼 승인, 캐싱 등.  
  - 관측/평가: 트레이싱, 로깅, 메트릭, LLM 기반 평가, 시뮬레이션/테스트.  
  - 피드백 루프: 프로덕션 텔레메트리를 바탕으로 규칙·프롬프트·하네스를 업데이트하고, 에이전트 동작을 지속적으로 개선.

- **실무 원칙(요약)**  
  - 검증·관측을 사후에 추가하는 것이 아니라, **시스템 설계의 출발점(harness-first)**으로 둘 것.  
  - 실패 비용이 클수록, 더 엄격한 하네스(정형 규칙, 시뮬레이션, shadow evaluation 등)에 투자할 것.  
  - 에이전트가 이해할 수 있는 self-describing 환경을 제공해, 자동 테스트·자율 개선이 가능하도록 할 것.  
  - LangChain 미들웨어와 같은 메커니즘을 활용해 하네스 정책을 모듈화하고, 재사용 가능한 컴포넌트로 관리할 것.  
    [출처: Datadog 블로그](https://www.datadoghq.com/blog/ai/harness-first-agents/), [출처: Test Collab 블로그](https://testcollab.com/blog/harness-engineering), [출처: LangChain Agent Observability 문서](https://www.langchain.com/articles/agent-observability)
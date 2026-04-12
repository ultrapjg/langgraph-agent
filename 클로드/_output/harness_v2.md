## (a) `_output/harness.md` 한 단락 요약

이 문서는 LLM/AI 에이전트가 실제 환경에서 안정적으로 동작하도록 둘러싸는 ‘에이전트 하네스(Agent Harness)’ 개념과 엔지니어링 원칙을 정리한 보고서다. Datadog, Arize, LangChain, Test Collab 등의 자료를 바탕으로, 하네스를 오케스트레이션 로직·런타임·관측(Observability)·자동 테스트·피드백 루프를 아우르는 인프라 층으로 정의하고, “harness-first engineering”처럼 검증·관측을 시스템 설계의 출발점에 두어야 한다고 강조한다. 또한 LangChain 미들웨어, trace-level 관측, shadow evaluation, self-describing 테스트 환경 등 구체적인 기술 패턴을 예로 들며, 모델 성능보다 에이전트가 프로덕션에서 얼마나 잘 통제·검증 가능하게 동작하는지가 핵심이라고 결론짓는다.

---

## (b) 관련 영역에서 Anthropic와 OpenAI가 하고 있는 일

### Anthropic: 에이전트 하네스·오케스트레이션·관측·에이전트 평가

- **에이전트 하네스와 에이전트 평가를 통합한 설계**  
  Anthropic는 “Demystifying evals for AI agents”에서, 에이전트 하네스(모델과 도구 호출을 감싸는 오케스트레이션 레이어)를 평가의 기본 단위로 보고, “에이전트를 평가한다”는 것은 곧 **모델 + 하네스를 함께 평가**하는 것이라고 정의한다. 에이전트에게 작업(task)을 주고, 전체 실행 transcript와 환경의 실제 최종 상태를 수집해, 자동/반자동 그레이더로 채점하는 **에이전트용 eval harness** 구조를 제시한다.

- **멀티 에이전트 하네스와 장시간(롱러닝) 작업 지원**  
  “Harness design for long-running application development” 및 관련 소개에서, 플래너–제너레이터–평가자로 역할을 나눈 **3-에이전트 하네스**를 설계해, 수 시간에 걸친 프론트엔드/애플리케이션 개발을 안정적으로 이어 가는 구조를 설명한다. Claude Agent SDK를 기반으로, 한 에이전트가 UI를 생성하고, 다른 에이전트가 Playwright MCP 등을 통해 실제 페이지를 탐색·스크린샷·평가한 뒤, 그 피드백을 다시 생성 에이전트로 돌려보내는 루프를 구현한다.

- **멀티 에이전트 연구 시스템과 관측(Observability)**  
  “How we built our multi-agent research system”에서는 멀티 에이전트가 비결정적으로 여러 경로를 탐색하는 상황에서, **전체 에이전트 플로우에 대한 프로덕션 트레이싱과 고수준 관측**을 도입해 실패 원인을 진단하고 개선하는 과정을 다룬다. 개별 대화 내용이 아니라, 어떤 도구를 몇 번 호출했고 어떤 패턴의 상호작용을 했는지 등 **의사결정 패턴과 상호작용 구조에 대한 추상적 trace**를 수집하는 방식으로, 프라이버시를 지키면서도 디버깅·평가에 필요한 신호를 얻는 접근을 취한다.

- **Claude Agent SDK: 제어·관측·훅(hooks)을 포함한 하네스 SDK**  
  공식 Agent SDK 문서에서는, MCP와 도구 연결, 서브에이전트 구성뿐 아니라, **권한 설정, 체크포인팅, 비용·사용량 추적, OpenTelemetry 기반 observability, 훅(hook)을 통한 행동 인터셉트** 등을 SDK 레벨에서 제공한다. 이는 `_output/harness.md`에서 언급된 오케스트레이션·가드레일·관측·피드백 루프를 실제 SDK 차원에서 캡슐화한 “공식 하네스 레이어”에 가깝다.

### OpenAI: Harness Engineering, Eval Harness, Evals 인프라

- **Harness Engineering: 에이전트 우선(Agent-first) 코드베이스와 하네스 인프라**  
  “Harness engineering: leveraging Codex in an agent-first world”에서 OpenAI는 약 100만 줄 규모의 코드베이스를 **Codex 에이전트가 전부 생성**한 실험을 소개하며, 성패의 핵심이 모델이 아니라 하네스(스캐폴딩·피드백 루프·아키텍처 제약·문서화)에 있었다고 밝힌다. 리포지토리는 `AGENTS.md`와 구조화된 문서·CI 규칙·전용 린터·관측 대시보드 등으로 에이전트가 “읽고 따를 수 있는 규칙 세계”로 설계되어 있으며, 이는 `_output/harness.md`에서 말하는 self-describing 환경·하네스 엔지니어링의 대표 사례다.

- **OpenAI Evals & Eval Harness: 에이전트 스킬 평가 인프라**  
  개발자 블로그 “Testing Agent Skills Systematically with Evals”에서, OpenAI는 eval을 `prompt → captured run(trace + artifacts) → checks → score`로 정의하고, **에이전트 실행 전 과정을 추적·채점하는 eval harness** 개념을 소개한다. `codex exec --json`으로 명령 실행 log를 구조화해, “특정 커맨드를 실행했는가?”, “특정 파일을 만들었는가?”처럼 **결정적 체크를 자동화**하고, 필요시 LLM 기반 루브릭 그레이더를 더해 정성적 품질도 평가한다.

- **EVMbench: 도메인 특화 에이전트 평가 하네스**  
  EVMbench 논문 및 관련 블로그에서는 스마트 컨트랙트 보안 에이전트를 위해 **Rust 기반 평가 하네스**를 설계해, 로컬 블록체인(Anvil)에서 컨트랙트를 배포·트랜잭션을 리플레이·위험한 RPC를 제한하는 인프라를 제공한다. 에이전트는 취약점을 악용해 토큰을 탈취하는 등의 행동을 시도하고, 하네스는 **실제 토큰 잔고·취약점 해결 여부 등 환경의 최종 상태를 기준으로 점수를 산정**해 reproducible한 에이전트 성능 측정을 가능하게 한다.

- **OpenAI Evals 포털: 에이전트 벤치마크와 평가 프레임워크**  
  evals.openai.com에서는 MLE-bench, PaperBench 등 **에이전트형 작업(ML 엔지니어링, 연구 재현 등)을 위한 벤치마크와 평가 코드**를 공개하며, 에이전트 스캐폴드와 LLM-judge 기반 자동 그레이딩을 결합한 평가 인프라를 제공한다. 이는 `_output/harness.md`에서 말하는 “에이전트 평가·테스트 프레임워크” 층을, 공개 벤치마크와 도구 형태로 구현한 예로 볼 수 있다.

---

## (c) 인용 출처 URL 목록

### Anthropic 관련

1. **Demystifying evals for AI agents**  
   내용: 에이전트 하네스(에이전트 스캐폴드)의 정의, “모델 + 하네스”를 함께 평가하는 에이전트 eval 개념, 에이전트용 eval harness 설계 단계 등을 설명.  
   URL: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents  

2. **Harness design for long-running application development**  
   내용: Claude Agent SDK 위에서 플래너–제너레이터–평가자로 나뉜 3-에이전트 하네스를 구성해, 수 시간짜리 프론트엔드/애플리케이션 개발 작업을 반복적인 생성–평가 루프로 수행하는 사례를 다룸.  
   URL: https://www.anthropic.com/engineering/harness-design-for-long-running-application-development  

3. **How we built our multi-agent research system**  
   내용: 멀티 에이전트 연구 시스템에서 프로덕션 트레이싱과 고수준 observability를 도입해, 비결정적 에이전트 플로우의 실패 원인을 추적·개선하는 방법을 기술.  
   URL: https://www.anthropic.com/engineering/multi-agent-research-system  

4. **Agent SDK overview (Claude API Docs)**  
   내용: Claude Agent SDK가 제공하는 도구 연결(MCP), 서브에이전트, 권한 관리, OpenTelemetry 기반 관측, 훅 기반 행동 제어, 체크포인팅 등 하네스 레벨 기능을 문서화.  
   URL: https://docs.anthropic.com/en/docs/claude-code/sdk  

### OpenAI 및 인접 자료

5. **Harness engineering: leveraging Codex in an agent-first world**  
   내용: Codex 에이전트가 100만 줄 규모 코드베이스를 생성한 실험에서, AGENTS.md·CI·린터·문서 등으로 구성된 하네스 인프라가 생산성과 신뢰성을 좌우했다는 경험을 공유.  
   URL: https://openai.com/index/harness-engineering/  

6. **Testing Agent Skills Systematically with Evals**  
   내용: 에이전트 스킬을 `prompt → trace + artifacts → checks → score`로 평가하는 OpenAI Evals 기반 eval harness 개념, `codex exec --json`을 통한 결정적 체크 및 LLM-judge 활용 방법을 설명.  
   URL: https://developers.openai.com/blog/eval-skills  

7. **OpenAI Evals 포털 (MLE-bench, PaperBench 등)**  
   내용: ML 엔지니어링·연구 재현 등 에이전트형 작업을 대상으로 하는 공개 벤치마크와 평가 코드, LLM-judge 기반 자동 채점 인프라 제공.  
   URL: https://evals.openai.com/  

8. **EVMbench: Evaluating AI Agents on Smart Contract Security (논문 PDF)**  
   내용: 스마트 컨트랙트 보안 에이전트를 위해 로컬 블록체인에서 컨트랙트 배포·트랜잭션 리플레이·위험한 RPC 제한을 수행하는 Rust 기반 평가 하네스를 설계하고, end-to-end exploit/탐지/패치 능력을 측정.  
   URL: https://cdn.openai.com/evmbench/evmbench.pdf  

9. **Introducing EVMbench (블로그)**  
   내용: EVMbench의 목표와 평가 모드, 로컬 Anvil 환경과 Rust 기반 하네스 설계, frontier 에이전트 성능 결과 등을 요약.  
   URL: https://openai.com/index/introducing-evmbench/  

10. **The Agent Harness: The Infrastructure Layer That Makes AI Agents Actually Work**  
    내용: OpenAI Evals 프레임워크와 에이전트 eval harness 개념을 정리하고, OpenAI의 harness engineering 실험을 예로 들어 “모델보다 하네스 인프라가 생산성을 좌우한다”는 점을 해설한 2차 정리 글.  
    URL: https://snowan.gitbook.io/study-notes/ai-blogs/agent-harness-deep-dive

# LangGraph → LlamaIndex Workflows 마이그레이션 가이드

이 문서는 LangGraph 기반 LLM 워크플로우 / 에이전트 시스템을 **LlamaIndex Workflows 1.0**로 옮기는 실무 중심 가이드입니다. 
(반대 방향으로의 마이그레이션에도 개념적으로 그대로 응용할 수 있습니다.)

---

## 1. 개념 맵핑 (Concept Mapping)

### 1.1 공통 철학

- **LangGraph**
  - 그래프(노드/엣지) 기반의 **명시적 제어 흐름**
  - 상태(state)를 중심으로 한 **stateful, long‑running agents**
  - 사이클(loops), 분기(conditional edges), 하위 그래프(subgraph)를 통한 복잡한 오케스트레이션
- **LlamaIndex Workflows**
  - **이벤트(event) 기반, async-first** 워크플로우
  - `Event` ↔ `@step` 함수의 매핑으로 **동적 브랜칭 / 루프 / 병렬 실행** 지원
  - `Context`를 사용한 **런 단위 상태 관리** + 선택적 persistent memory

> 핵심 차이: 
> - LangGraph는 "그래프와 상태 머신"에 더 가깝고,
> - Workflows는 "이벤트 구동 워크플로우 엔진"에 가깝습니다.

### 1.2 주요 개념 대응표

| LangGraph                        | LlamaIndex Workflows                              | 설명 |
|----------------------------------|----------------------------------------------------|------|
| `StateGraph` / `CompiledGraph`  | `Workflow` 클래스                                   | 전체 파이프라인 정의 단위 |
| 노드 함수 (`add_node`)          | `@step` 메서드                                     | 실제 비즈니스 로직이 들어가는 단계 |
| 엣지 (`add_edge`, `set_conditional_edges`) | **반환하는 Event 타입**에 따라 다음 step이 결정 | 이벤트 타입이 사실상의 엣지 역할 |
| `State` (TypedDict, Pydantic 등) | `Context` + Event payload                          | 공유 상태 + 이벤트별 데이터 |
| `checkpointer` / persistence    | (기본) run‑scoped state, (확장) 외부 메모리 연동    | 두 프레임워크 모두 장기 상태 저장 가능 |
| 멀티 에이전트 노드             | 여러 `@step` + 필요 시 별도 Agent/Chat 엔진 호출    | 멀티 에이전트 orchestration 가능 |
| human‑in‑the‑loop               | Human 이벤트/step 정의                             | human approval용 Event/Step 구성 |

---

## 2. 마이그레이션 전략 개요

1. **경계 먼저 정의**
   - 무엇을 그대로 유지할지: LLM/벡터DB/툴/외부 API 클라이언트는 그대로 재사용
   - 무엇을 바꿀지: 오케스트레이션 레이어 (LangGraph → Workflows)

2. **그래프 → 이벤트 흐름으로 재설계**
   - LangGraph 노드/엣지/상태를 Workflows의 `Event`/`@step`/`Context`로 치환

3. **점진적 마이그레이션**
   - 서브그래프/서브워크플로우 단위로 하나씩 Workflows로 옮기고, 
   - 초기에는 LangGraph에서 새 Workflows를 단순 함수처럼 호출하는 하이브리드 구조도 가능

4. **동작 동일성 검증**
   - LangGraph existing run 로그와 Workflows 로그를 비교
   - 동일 입력에 대해 주요 intermediate output이 동일/허용 오차 내인지 체크

---

## 3. 단계별 마이그레이션 상세

### 3.1 현재 LangGraph 파이프라인 인벤토리화

1. **그래프 구조 덤프**
   - `graph.get_graph()` / 시각화 등을 활용해 노드/엣지/조건을 모두 나열
2. **상태 스키마 파악**
   - `State`가 어떤 필드를 가지고 어디서 읽고/쓰이는지 도식화
3. **외부 의존성 정리**
   - LLM 클라이언트, retriever, vector store, 툴(API), DB 커넥션 등 목록화
4. **비기능 요구사항 정리**
   - Long‑running 여부, human‑in‑the‑loop 포인트, 에러/재시도 정책, 관측/로깅 요구사항

> 결과물: "현재 LangGraph 그래프 다이어그램 + 상태 다이어그램"이 1~2장으로 요약되어 있어야 Workflows 설계가 편해집니다.

### 3.2 LangGraph State → Workflows Context/Event 설계

LangGraph의 typical state 예:

```python
class AppState(TypedDict):
    user_input: str
    query: str
    retrieved_docs: list[Document]
    draft_answer: str
    final_answer: str | None
    retries: int
```

#### Workflows 쪽 설계 패턴

1. **공유 상태는 `Context`에**
   - run 전체에서 유지되어야 하는 값: `ctx.state["..."]` 형태로 관리
2. **단발 이벤트 데이터는 `Event` payload로**
   - 특정 step 진입/퇴장 시에만 필요한 값은 `Event`의 필드로 정의

예시:

```python
from llama_index.core.workflow import Workflow, step, Context, Event, StartEvent, StopEvent
from pydantic import BaseModel

# 이벤트 정의
class RetrieveEvent(Event):
    query: str

class DraftEvent(Event):
    docs: list[str]

class ReviewEvent(Event):
    draft: str

class AnswerReadyEvent(Event):
    answer: str
```

LangGraph의 `State` 필드는 다음처럼 매핑할 수 있습니다.

| LangGraph State 필드 | Workflows 매핑                               |
|----------------------|----------------------------------------------|
| `user_input`         | `StartEvent.payload` 또는 `ctx.state["user_input"]` |
| `query`              | `RetrieveEvent.query` + 필요 시 `ctx.state` 저장 |
| `retrieved_docs`     | `DraftEvent.docs` + `ctx.state["retrieved_docs"]` |
| `draft_answer`       | `ReviewEvent.draft` + `ctx.state["draft"]`        |
| `final_answer`       | `AnswerReadyEvent.answer` + `ctx.state["final"]`  |
| `retries`            | `ctx.state["retries"]`                         |

### 3.3 노드(함수) → Step 변환

LangGraph typical 노드:

```python
from langgraph.graph import StateGraph

workflow = StateGraph(AppState)

def retrieve_node(state: AppState) -> AppState:
    docs = retriever.retrieve(state["query"])
    state["retrieved_docs"] = docs
    return state

workflow.add_node("retrieve", retrieve_node)
```

동일 로직을 Workflows로 옮기면:

```python
class RagWorkflow(Workflow):

    @step
    async def retrieve(self, ctx: Context, ev: RetrieveEvent) -> DraftEvent:
        # 필요 시 Context에 저장
        ctx.state["query"] = ev.query

        docs = retriever.retrieve(ev.query)
        doc_texts = [d.text for d in docs]
        ctx.state["retrieved_docs"] = doc_texts

        return DraftEvent(docs=doc_texts)
```

#### 일반 변환 패턴

- **함수 시그니처**
  - LangGraph: `def node(state: State) -> State`
  - Workflows: `async def step(self, ctx: Context, ev: SomeEvent) -> NextEvent | StopEvent`
- **리턴 값**
  - LangGraph: 업데이트된 `state` 전체 반환
  - Workflows: *다음에 실행될 step*을 결정하는 **Event 인스턴스** 반환

### 3.4 엣지/조건부 흐름 → Event 기반 브랜칭

LangGraph 예시:

```python
from langgraph.graph import END

workflow.add_edge("retrieve", "draft")

def route_after_review(state: AppState) -> str:
    if state["retries"] > 2:
        return "finalize"
    return "retrieve"  # 재시도

workflow.set_conditional_edges("review", route_after_review, {"retrieve": "retrieve", "finalize": "finalize"})
workflow.add_edge("finalize", END)
```

Workflows에서는 조건부 엣지 대신 **이벤트 타입을 분리**하여 표현합니다.

```python
class RetryEvent(Event):
    reason: str

class FinalizeEvent(Event):
    answer: str

class RagWorkflow(Workflow):

    @step
    async def review(self, ctx: Context, ev: ReviewEvent) -> RetryEvent | FinalizeEvent:
        retries = ctx.state.get("retries", 0)
        if needs_retry(ev.draft) and retries <= 2:
            ctx.state["retries"] = retries + 1
            return RetryEvent(reason="low_confidence")
        return FinalizeEvent(answer=ev.draft)

    @step
    async def handle_retry(self, ctx: Context, ev: RetryEvent) -> RetrieveEvent:
        query = ctx.state["query"]
        return RetrieveEvent(query=query)

    @step
    async def finalize(self, ctx: Context, ev: FinalizeEvent) -> StopEvent:
        return StopEvent(result=ev.answer)
```

여기서:
- LangGraph의 `set_conditional_edges` 로직은 `review` step 내 분기 로직으로 옮겨짐
- 브랜치마다 **서로 다른 Event**(`RetryEvent`, `FinalizeEvent`)를 반환해 자연스럽게 다음 step이 달라짐

### 3.5 루프와 사이클

- LangGraph: 엣지가 이전 노드를 가리키면 그대로 cycle이 형성
- Workflows: 단순히 이전 step으로 가는 **Event를 반환**하면 루프 형성

```python
class LoopEvent(Event):
    count: int

class LoopWorkflow(Workflow):

    @step
    async def begin(self, ctx: Context, ev: StartEvent | LoopEvent) -> LoopEvent | StopEvent:
        if isinstance(ev, StartEvent):
            count = 0
        else:
            count = ev.count

        if count >= 3:
            return StopEvent(result="done")

        # 루프 계속
        return LoopEvent(count=count + 1)
```

기존 LangGraph에서 `while` 느낌의 cycle을 사용했다면, Workflows에서는 이런 **LoopEvent 패턴**으로 치환합니다.

### 3.6 병렬 실행

LangGraph는 병렬 브랜치를 여러 노드로 분기 후 결과를 merge하는 식으로 표현합니다.

Workflows는 **여러 step이 동일 Event 타입을 소비**하도록 정의하고, 해당 Event를 여러 개 생성하는 방식으로 병렬을 표현할 수 있습니다. 복잡한 병렬 플로우는 실제 프로젝트에서 주로 **상위 orchestrator에서 asyncio.gather + 여러 workflow run**으로 처리하는 것이 관리가 쉽습니다.

전략:
1. LangGraph에서 병렬 분기 부분을 별도 서브그래프로 뽑아낸 뒤,
2. Workflows에서는
   - (간단한 경우) 여러 step + 이벤트 fan‑out / fan‑in
   - (복잡한 경우) 여러 워크플로우 인스턴스를 동시에 실행 후 결과를 집계하는 상위 orchestrator 함수

---

## 4. 멀티 에이전트 / RAG 패턴 변환

### 4.1 LangGraph 멀티 에이전트 패턴

전형적인 LangGraph 멀티에이전트 그래프:
- `manager_agent` 노드
- `worker_agent_A`, `worker_agent_B` 노드
- 상태에 `current_task`, `intermediate_results` 등을 저장하며 에이전트 간 hand‑off

### 4.2 Workflows에서의 표현

Workflows에는 `AgentWorkflow`와 같은 **에이전트 지향 API**가 있으며, 기본 `Workflow` 위에 멀티 에이전트 패턴을 쉽게 구축할 수 있습니다.

일반적인 매핑:

| 역할              | Workflows 구현 패턴 |
|-------------------|----------------------|
| Manager agent     | 하나의 `@step` 또는 별도 에이전트 객체 + 이를 호출하는 step |
| Worker agents     | 각 worker 별로 별도 step 또는 별도 Workflow / Agent 객체 |
| Hand‑off          | Event payload에 task/partial result를 담아 다음 step/agent로 전달 |

예:

```python
class TaskEvent(Event):
    task: str

class WorkerResultEvent(Event):
    worker: str
    result: str

class ManagerDecisionEvent(Event):
    next_worker: str | None

class MultiAgentWorkflow(Workflow):

    @step
    async def manager(self, ctx: Context, ev: StartEvent | WorkerResultEvent) -> TaskEvent | StopEvent:
        if isinstance(ev, StartEvent):
            task = ev.payload  # 최초 사용자 요청
        else:
            # worker 결과를 보고 다음 워커를 정하거나 종료
            task = plan_next_task(ev)
            if task is None:
                return StopEvent(result=ev.result)

        ctx.state["current_task"] = task
        # 단일 worker 예시
        return TaskEvent(task=task)

    @step
    async def worker_a(self, ctx: Context, ev: TaskEvent) -> WorkerResultEvent:
        result = await call_worker_a(ev.task)
        return WorkerResultEvent(worker="A", result=result)
```

- LangGraph에서 복잡한 그래프 토폴로지를 설계했다면,
- Workflows에서는 **Event 타입과 step 간 매핑**으로 토폴로지를 표현한다고 보면 됩니다.

### 4.3 RAG 파이프라인 변환

LangGraph에서 RAG 파이프라인이 다음 구조라면:
1. `ingest` (오프라인)
2. `retrieve` → `grade` → `refine` → `answer`

Workflows에서는:
- ingest 로직은 기존 LlamaIndex 인덱싱으로 그대로 유지
- 온라인 쿼리 흐름만 Workflow로 구성

```python
class RagQueryEvent(Event):
    query: str

class RetrievedEvent(Event):
    docs: list[str]

class GradedEvent(Event):
    docs: list[str]

class AnswerEvent(Event):
    answer: str


class RagWorkflow(Workflow):

    @step
    async def retrieve(self, ctx: Context, ev: RagQueryEvent) -> RetrievedEvent:
        engine = build_query_engine()  # LlamaIndex existing RAG 컴포넌트 재사용
        docs = engine.retrieve(ev.query)
        return RetrievedEvent(docs=[d.text for d in docs])

    @step
    async def grade(self, ctx: Context, ev: RetrievedEvent) -> GradedEvent:
        filtered = await grade_docs(ev.docs)
        return GradedEvent(docs=filtered)

    @step
    async def answer(self, ctx: Context, ev: GradedEvent) -> StopEvent:
        answer = await generate_answer(ev.docs)
        return StopEvent(result=answer)
```

---

## 5. 체크포인팅 / 상태 영속성

LangGraph는 기본적으로 **checkpointer**와 결합하여 장기 state 저장 + pause/resume 을 지원합니다.

LlamaIndex Workflows도:
- run 단위 state는 `Context`를 통해 유지되고,
- 외부 스토리지(예: DB, 벡터DB, MemU, custom store)와 결합해 **persistent workflow memory**를 구성할 수 있습니다.

### 5.1 마이그레이션 관점의 권장 패턴

1. LangGraph에서 사용하던 저장소를 그대로 활용
   - 예: Postgres/Redis에 상태를 직렬화해 넣고 있었다면, Workflows의 `ctx.state`를 주기적으로 그곳에 저장
2. 이벤트 단위 snapshot
   - 중요 step마다 `ctx.state`를 snapshot하여 장애 복구 시 해당 시점에서 새 run을 시작하는 전략
3. MemU(혹은 자체 프레임워크) 도입 고려
   - 여러 실행(run)을 across‑run memory로 축적해야 한다면, LlamaIndex/Workflows와 친화적인 메모리 프레임워크 사용

---

## 6. 에러 처리 / 관측(Observability)

### 6.1 에러 처리

- LangGraph: 노드 함수 내부에서 예외 처리 + 재시도, 혹은 별도 에러 노드로 라우팅
- Workflows:
  - step 함수 안에서 try/except + 재시도 로직 구현
  - 에러 발생 시 별도 `ErrorEvent`로 라우팅하는 step 추가 가능

```python
class ErrorEvent(Event):
    message: str

class SafeWorkflow(Workflow):

    @step
    async def risky_step(self, ctx: Context, ev: StartEvent) -> StartEvent | ErrorEvent:
        try:
            result = await do_something_risky(ev.payload)
            ctx.state["result"] = result
            return StartEvent(payload="next")
        except Exception as e:
            return ErrorEvent(message=str(e))

    @step
    async def handle_error(self, ctx: Context, ev: ErrorEvent) -> StopEvent:
        # 로깅/알림 등
        return StopEvent(result={"error": ev.message})
```

### 6.2 관측/로깅

- Workflows의 각 step은 **자연스럽게 트레이싱 단위**가 되므로,
  - step 진입/퇴장 시 로깅,
  - `ctx.write_event_to_stream` 등을 사용해 중간 진행 상황 스트리밍,
  - 외부 observability 도구(예: Arize Phoenix) 연동이 용이합니다.

마이그레이션 시:
- LangGraph에서 사용하던 로깅/트레이싱 코드 위치를 Workflows의 step 시작/종료 시점으로 옮기면 됩니다.

---

## 7. 점진적 이전 전략 (Hybrid 운영)

완전 cut‑over가 부담스럽다면 다음과 같은 phased 접근을 추천합니다.

1. **읽기 전용 기능부터 이전**
   - 외부 상태 변경이 없는 read‑only RAG/질의 플로우를 먼저 Workflows로 구현
2. **LangGraph 그래프 안에서 Workflows 호출**
   - transitional 단계에서 LangGraph 노드 내부에서 Workflows run을 호출해 결과만 받아오는 구조 사용 가능
3. **트래픽 미러링 / A/B 테스트**
   - 동일 입력을 LangGraph와 Workflows 둘 다에 보내고 결과/성능/비용 비교
4. **쓰기/업데이트 기능 이전**
   - DB 업데이트, 외부 시스템 호출 등을 포함한 critical path를 마지막에 이전

---

## 8. 체크리스트

### 8.1 설계 단계
- [ ] LangGraph 그래프 다이어그램과 상태 정의를 문서화했다.
- [ ] 기존 외부 의존성(LLM, retriever, DB, 툴)을 모두 식별했다.
- [ ] Workflows에서 사용할 Event/Context 스키마를 설계했다.

### 8.2 구현 단계
- [ ] 각 LangGraph 노드를 하나 이상의 Workflows step으로 매핑했다.
- [ ] conditional edge는 step 내부의 분기 로직 + Event 타입 분리로 치환했다.
- [ ] 루프/재시도 로직을 LoopEvent/RetryEvent 패턴으로 옮겼다.
- [ ] long‑running 또는 human‑in‑the‑loop 구간을 Event/step 조합으로 구현했다.

### 8.3 운영 단계
- [ ] 체크포인팅/상태 영속 전략을 정의하고 구현했다.
- [ ] LangGraph와 Workflows 간 출력/비용/성능을 비교 검증했다.
- [ ] 모니터링/로깅/알림을 Workflows step 단위로 연결했다.

---

## 9. 결론 및 선택 기준 요약

- **LangGraph**에 더 가깝게 느껴지는 부분
  - 복잡한 그래프 토폴로지와 상태머신을 세밀하게 제어해야 하는 경우
  - LangChain 생태계와의 밀접한 통합이 중요한 경우

- **LlamaIndex Workflows**로 옮길 명분이 있는 경우
  - 이미 LlamaIndex 기반 RAG/에이전트 스택을 사용 중이며, 동일 생태계에서 오케스트레이션까지 처리하고 싶은 경우
  - 이벤트 기반, async‑first 아키텍처가 기존 인프라(예: FastAPI, 이벤트 버스)와 더 잘 맞는 경우
  - 타입 안정성과 Pydantic 기반 Event 모델링을 선호하는 경우

이 가이드를 따라 LangGraph 그래프를 **Event/Step/Context** 관점으로 재구성하면, 
대부분의 LangGraph 워크플로우는 무리 없이 LlamaIndex Workflows 1.0으로 이전할 수 있습니다.
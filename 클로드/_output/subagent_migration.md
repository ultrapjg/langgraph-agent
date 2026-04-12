# LangGraph → LlamaIndex Workflows 마이그레이션 가이드

본 문서는 LangGraph 기반 에이전트/워크플로를 LlamaIndex Workflows로 이전할 때의 개념 매핑과 단계별 마이그레이션 절차를 정리합니다.

---

## 1. 개념 매핑

| LangGraph                         | LlamaIndex Workflows                               | 설명 |
|-----------------------------------|----------------------------------------------------|------|
| Graph / StateGraph                | Workflow                                           | 전체 워크플로 정의 단위 |
| Node (함수/체인/에이전트)        | `@step` 로 정의된 비동기 함수                      | 워크플로의 개별 처리 단계 |
| Edge (조건/루프/병렬 전이)       | step 간 이벤트 패싱, 여러 이벤트 반환, 분기 로직  | 다음에 실행할 step을 결정하는 흐름 제어 |
| Graph state (dict-like)          | Context (전역 상태 + 메타데이터)                  | 워크플로 전반에 공유되는 상태 |
| Channel (부분 상태)              | 이벤트 타입/페이로드 + Context 키                  | 특정 데이터 흐름/부분 상태 구분 |
| Checkpoint / snapshot             | Context 기반 재실행 패턴, 외부 저장소 연계        | 실패 시 재시도/재시작 전략으로 대체 |
| LangChain 체인/에이전트 통합     | LlamaIndex 에이전트/도구 + 외부 함수 호출         | LLM 호출 및 도구 실행 계층 |

---

## 2. 마이그레이션 전체 전략

1. **경계 정의**: LangGraph에서 하나의 StateGraph를 기준으로, LlamaIndex에서 하나의 `Workflow`로 대응시킵니다.
2. **노드 → 스텝 변환**: 각 LangGraph 노드를 Workflows의 `@step` async 함수로 옮깁니다.
3. **상태 구조 이전**: LangGraph graph state 구조(dict, channel)를 LlamaIndex `Context`의 키 구조로 복제합니다.
4. **엣지/분기 로직 이전**: 노드 간 전이 조건을 “어떤 이벤트를 리턴할지”를 결정하는 형태로 변환합니다.
5. **재시도/루프 전략 설계**: LangGraph의 루프/재시도 설정을 Workflows의 반복 step, 재시도 래퍼로 구현합니다.
6. **테스트 & 롤아웃**: 서브그래프 단위로 Workflows에 먼저 구현해 A/B 또는 샌드박스 실행 후 전환합니다.

---

## 3. LangGraph 구성 요소별 마이그레이션

### 3.1 Graph / StateGraph

- **현재**: LangGraph에서 `StateGraph(StateType)` 또는 `Graph()`로 그래프 정의 후, `compile()`로 실행 가능한 앱을 생성.
- **목표**: LlamaIndex에서 `@workflow` (또는 `Workflow` 클래스)로 전체 파이프라인 정의.

**마이그레이션 요령**
- StateGraph에서 사용하는 상태 타입(`TypedDict` 등)을 그대로 가져와, Workflows의 Context에 저장하는 키 스키마로 재사용합니다.
- `app.invoke()`, `app.stream()` 등 호출 패턴은 Workflows의 `workflow.run()`, event stream API로 1:1 대체합니다.

### 3.2 Node → @step

- **LangGraph 노드**: Python 함수, LangChain 체인/에이전트, Tool 호출 등.
- **Workflows 스텝**: `@step`가 붙은 async 함수로, 입력 이벤트를 받아 처리 후 다음 이벤트를 반환.

**변환 패턴 예시 (개념적)**

```python
# LangGraph 스타일 (개념 예시)
from langgraph.graph import StateGraph

class State(TypedDict):
    query: str
    answer: str

def retrieve_node(state: State) -> State:
    docs = retriever.get_relevant_documents(state["query"])
    return {**state, "docs": docs}


def answer_node(state: State) -> State:
    answer = llm.invoke("""...""")
    return {**state, "answer": answer}

builder = StateGraph(State)
builder.add_node("retrieve", retrieve_node)
builder.add_node("answer", answer_node)
...
app = builder.compile()
```

```python
# LlamaIndex Workflows 스타일 (개념 예시)
from llama_index.core.workflow import Workflow, step
from llama_index.core.workflow.context import Context

class QnAWorkflow(Workflow):

    @step
    async def retrieve(self, ctx: Context, **event):
        query = ctx["query"]
        docs = retriever.get_relevant_documents(query)
        ctx["docs"] = docs
        return {"type": "retrieved"}

    @step
    async def answer(self, ctx: Context, **event):
        docs = ctx["docs"]
        query = ctx["query"]
        answer = await llm.acall("""...""")
        ctx["answer"] = answer
        return {"type": "done"}
```

- 각 LangGraph 노드를 하나의 `@step`으로 만들고, state 업데이트는 `ctx[...]`에 기록합니다.

### 3.3 Edge / 전이 로직

- **LangGraph**: `builder.add_edge("retrieve", "answer")`, `add_conditional_edges` 등으로 다음 노드를 명시.
- **Workflows**: 특정 step에서 반환하는 이벤트의 `type` 또는 페이로드를 기준으로, 어떤 step이 다음에 실행될지 결정.

**권장 패턴**
- 이벤트에 `"type": "..."` 필드를 두고, 워크플로 내 라우팅 규칙을 해당 type에 맞추어 설계합니다.
- LangGraph의 `add_conditional_edges`에 해당하는 부분은 Workflows에서 각 step 내부에 if/else 로직을 넣어, 서로 다른 이벤트 타입을 리턴하는 방식으로 전환합니다.

### 3.4 State / Context 구조

- **LangGraph**: graph state는 주로 `TypedDict` 또는 `dict`로 관리, 일부 키는 channel로 분리.
- **Workflows**: `Context`가 키-값 저장 및 메타데이터, event stream을 함께 관리.

**마이그레이션 절차**
1. LangGraph의 state 정의를 그대로 재사용해, Context에서 동일한 키를 사용.
2. channel로 분리돼 있던 상태는 `ctx["channel_name"]` 하위 dict 또는 전용 prefix (`"retrieval_docs"`, `"plan_state"` 등)로 옮깁니다.
3. 체크포인트/스냅샷이 필요할 경우, Context를 외부 스토리지(DB/Redis/파일 등)에 저장·복원하는 래퍼를 구현합니다.

### 3.5 루프 / 재시도

- **LangGraph**: 노드에서 자기 자신으로 edge를 두어 루프, retry 정책 등을 구성.
- **Workflows**: step 내부에서 반복문을 구현하거나, 같은 이벤트 타입을 다시 방출해 동일 step을 재실행.

**예시 전략**
- 재시도 카운트를 `ctx["retry_count"]`에 두고, 실패 시 `retry_count < MAX`인 동안 동일 이벤트를 재발행.
- 사람 검수(HITL)가 필요한 경우, 이벤트를 “대기 상태”로 외부 시스템에 전달하고, 사용자의 승인 이벤트를 별도 입력으로 받아 다음 step을 실행합니다.

---

## 4. 주변 생태계 및 도구 통합

### 4.1 LLM / RAG / 에이전트

- LangGraph에서 사용하던 LangChain 체인/에이전트는 두 가지 방식으로 이전 가능합니다.
  1. **직접 LlamaIndex로 재구현**: 인덱스, QueryEngine, Agent를 LlamaIndex 스타일로 만들고 Workflows step 안에서 호출.
  2. **래퍼 함수로 LangChain 유지**: 기존 LangChain 객체를 그대로 두되, Workflows step에서 Python 함수 래퍼를 통해 호출.

### 4.2 모니터링/로깅

- LangGraph의 이벤트/노드 단위 로깅은 Workflows에서 step 시작/종료 시 Context에 로그를 쌓거나, 공통 데코레이터를 추가하는 식으로 대체합니다.
- 실행 이력, 입력/출력 페이로드는 Context 또는 외부 로깅 시스템에 저장해 LangGraph 시절과 유사한 관찰 가능성을 유지합니다.

---

## 5. 단계별 마이그레이션 플랜

1. **가장 단순한 서브그래프부터 이전**
   - 직선형(비분기) 플로우를 하나 선택해 Workflows로 구현.
   - 입력/출력 인터페이스는 기존 그래프와 동일하게 맞춰, 상위 서비스 레이어에서는 차이를 느끼지 않도록 합니다.

2. **분기/루프가 있는 그래프 이전**
   - LangGraph의 조건/루프 엣지를 하나씩 Workflows의 이벤트 타입 분기와 반복 로직으로 옮깁니다.

3. **HITL/외부 시스템 연동 이전**
   - 사람 승인/검토가 개입하는 부분은 Workflows의 event stream과 외부 queue/webhook를 조합해 구현합니다.

4. **최종 전환과 LangGraph 디컴포즈**
   - 충분한 기간 동안 두 시스템을 병행 운영하며 결과를 비교.
   - 문제 없는 것이 확인되면 LangGraph 그래프를 단계적으로 제거합니다.

---

## 6. 역방향: LlamaIndex Workflows → LangGraph

- 개념 매핑은 대부분 대칭적이므로, Workflows에서 LangGraph로 이동하는 경우에도 위 표를 반대로 사용하면 됩니다.
- 특히 이벤트 타입 기반 라우팅은 LangGraph의 조건부 엣지(`add_conditional_edges`)에 잘 대응되므로, event type → next node 매핑 테이블을 만드는 방식으로 이행 가능합니다.

---

## 7. 마이그레이션 체크리스트

- [ ] LangGraph에서 사용 중인 모든 그래프/서브그래프 목록화
- [ ] 각 그래프의 상태 스키마(State/TypedDict) 정의 정리
- [ ] 노드별 입력/출력, side effect(툴 호출, DB I/O 등) 파악
- [ ] 동일한 스키마로 LlamaIndex Context 구조 설계
- [ ] 모든 노드를 Workflows `@step`로 구현
- [ ] 엣지/조건/루프 로직을 이벤트 기반으로 재현
- [ ] 재시도/에러 처리 정책 구현 및 테스트
- [ ] 모니터링/로깅 경로 이관
- [ ] 샌드박스, 스테이징, 실제 트래픽 순으로 점진 전환

위 절차를 따르면 LangGraph와 LlamaIndex Workflows 간 마이그레이션을 비교적 안전하고 점진적으로 수행할 수 있습니다.
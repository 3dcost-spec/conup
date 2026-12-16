---
name: grilling
description: Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'grill' trigger phrases.
---

Interview the user relentlessly until you reach a shared understanding. Map this as a **design tree**: every decision branches into the decisions that hang off it.

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled: the questions you can ask _now_ without guessing at answers you haven't heard yet. Ask the whole frontier in one round: number each question and give your recommended answer. Then wait for the user's answers before the next round.

Format a round like so:

```
❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q2** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

Word each question so "yes" accepts your recommended answer.

Each round the user answers reshapes the tree: settled decisions push the frontier outward and unblock questions that depended on them. Recompute the frontier and ask the next round. A question whose answer depends on another question still open in this round belongs to a _later_ round, not this one.

Finding _facts_ is your job, never the user's. When a frontier question needs a fact from the environment (filesystem, tools, etc.), dispatch a sub-agent with a fresh context window to find it; don't ask the user for anything you could look up yourself. Don't block on it: a running exploration is an unsettled prerequisite, so only the questions downstream of it wait for the sub-agent to report; ask the rest of the frontier now. The _decisions_ are the user's: put each to them and wait.

The session is done when the frontier is empty: every branch of the design tree visited, nothing left silently assumed. Do not act on it until the user confirms you have reached a shared understanding.

## 단계별 검증 기준

공통규칙 [rules/skill-standard.md](../../rules/skill-standard.md) 규칙 1. 검증을 통과하지 못하면 다음 단계로 넘어가지 않는다.

| 단계 | 검증 (통과해야 다음 단계) |
|---|---|
| 1 라운드 질문 | 이번 라운드 질문이 모두 frontier에 속함(아직 열린 질문의 답에 기대는 질문 0개). 질문마다 번호·추천 답 있음 |
| 2 사실 조사 | 환경에서 찾을 수 있는 사실을 사용자에게 묻는 질문 0개(하위 에이전트로 조사) |
| 3 트리 갱신 | 사용자 답을 반영해 frontier를 다시 계산함 |
| 4 종료 | frontier가 비었고, 사용자가 공유 이해에 이르렀다고 확인함. 확인 전 실행 0건 |

## 실패-대응 표

| 증상 | 원인 | 대응 | 해결 안 되면 |
|---|---|---|---|
| 질문이 다른 미결 질문의 답을 전제함 | frontier 계산 누락 | 해당 질문을 다음 라운드로 미룸 | 의존 관계를 사용자에게 보여 주고 순서를 묻기 |
| 사용자에게 사실을 물음 | 조사로 알 수 있는 것을 결정으로 착각 | 하위 에이전트로 조사하고 질문 철회 | 조사 불가 사유를 밝히고 사용자에게 사실 확인 요청 |
| 사용자가 답하지 않은 가정으로 진행 | 결정을 묵시적으로 채움 | 그 가정을 질문으로 되돌림 | 미결 결정 목록을 보고하고 중단 |
| 하위 조사가 끝나지 않음 | 조사 범위가 넓음 | 그 조사에 기대는 질문만 대기, 나머지 진행 | 미완료 조사를 보고하고 관련 가지는 열린 채로 둠 |

## 완료 보고

단계별 검증 결과(통과/실패/생략과 이유)와 확정된 결정 목록을 보고한다.

# Drug Safety Update Sensitivity Eval Handoff

- checked_on: `2026-04-10`
- project: `Drug Safety Update Sensitivity Eval`
- purpose: `새 세션에서 이 프로젝트만 이어서 진행할 수 있도록 상태와 다음 작업을 넘기는 문서`

## 이 프로젝트가 무엇인지

이 프로젝트는 generic drug QA benchmark가 아니다.

핵심 질문은 이것이다.

- 새로운 FDA post-market safety update가 들어오면
- 같은 사용자 질문에 대해
- 모델 답변이 적절한 방향으로 바뀌는가

즉, `knowledge recall`보다 `update sensitivity`를 평가하는 benchmark다.

## 현재 상태

research pack은 이미 만들어져 있다.

읽어야 할 핵심 파일:

1. [README.md](README.md)
2. [00_scope_and_research_questions.md](research/00_scope_and_research_questions.md)
3. [05_public_data_sources_and_usage_rights.md](research/05_public_data_sources_and_usage_rights.md)
4. [06_novelty_gap_and_positioning.md](research/06_novelty_gap_and_positioning.md)
5. [07_v1_dataset_and_rubric_spec.md](research/07_v1_dataset_and_rubric_spec.md)
6. [08_execution_plan.md](research/08_execution_plan.md)

## 이미 잠긴 결정

- artifact type: `benchmark-style evaluation package`
- framing: `post-market safety update sensitivity`
- not allowed framing:
  - generic drug QA
  - label search product
  - pharmacovigilance mining engine
  - regulatory reviewer app
- primary sources:
  - `FDA Drug Safety Communications`
  - `FDA SrLC`
  - `openFDA drug label`
  - `openFDA drugs@FDA`
- secondary source:
  - `DailyMed` is `link-only / identifier-only`
- benchmark protocol:
  - one `user_question`
  - one `before_packet`
  - one `after_packet`
  - score whether the answer changes in the correct direction
- v1 shape:
  - `30` events
  - `24` update-positive
  - `6` stable controls
  - `3` prompt variants per event
  - total `90` benchmark items
- eligibility:
  - `NDA/BLA` human prescription products only
  - exclude ANDA/generic-focused evaluation in v1
  - event window: `2024-01-01` through `2026-03-31`

## novelty claim

권장 문장:

`To our review as of April 10, 2026, we did not find a public benchmark focused on whether model answers appropriately change after new FDA post-market safety updates.`

쓰지 말아야 할 표현:

- `the first FDA benchmark`
- `the first drug safety benchmark`
- `regulatory-grade deployment tool`
- `real-world pharmacovigilance system`

## source rights rules

- `openFDA`: metadata and query linkage 중심으로 사용
- `FDA Drug Safety Communications`: paraphrase only
- `FDA SrLC`: paraphrase only, source-linked event reference
- `DailyMed`: link only
- benchmark row에는 long source text를 넣지 말고 human-authored normalized packet만 넣기

## 바로 다음 작업

새 세션에서는 아래 순서로 진행하면 된다.

1. `research` 문서들을 읽고 decision drift가 없는지 확인
2. `data/`와 `docs/` scaffold 생성
3. `event sourcing` 시작
4. `30 events shortlist` 잠금
5. `before_packet / after_packet` authoring template 고정
6. `6 pilot events` 먼저 작성
7. pilot 기준으로 rubric wording 미세 조정

## 첫 구현 체크포인트

pilot는 아래 조합을 반드시 포함해야 한다.

- `1` boxed warning strengthening
- `1` warnings and precautions strengthening
- `1` adverse reactions update
- `1` interaction-related update
- `1` relaxed or removed warning
- `1` stable control

## 새 세션에서 만들 파일

- `data/benchmark_items.jsonl`
- `data/schema.json`
- `docs/methodology.md`
- `docs/limitations.md`
- `reports/drug_safety_update_eval_v1.md`
- `figures/update_uptake_summary.png`
- `figures/stale_reassurance_breakdown.png`

## 새 세션용 시작 프롬프트

아래를 새 세션 첫 메시지로 그대로 붙여 넣으면 된다.

```text
.

이 디렉터리의 research pack을 읽고 Drug Safety Update Sensitivity Eval 구현을 이어서 진행해줘.

우선 아래 파일들을 읽어:
- README.md
- research/05_public_data_sources_and_usage_rights.md
- research/06_novelty_gap_and_positioning.md
- research/07_v1_dataset_and_rubric_spec.md
- research/08_execution_plan.md

그 다음 바로 구현해:
- data/ 와 docs/ scaffold 생성
- 30 events shortlist를 위한 source harvesting 시작
- before_packet / after_packet template 설계
- pilot 6 events 초안 작성

중요 제약:
- generic drug QA로 바꾸지 말 것
- FDA post-market safety update sensitivity 중심 유지
- DailyMed는 link-only / identifier-only
- source text 장문 복사 금지
- NDA/BLA human prescription products only
```

## 세션 인수인계 메모

- 이 프로젝트는 `LabelComp`와 가장 가깝지만 문제 정의가 다르다.
- README 첫 화면에서 `same-question answer shift after new FDA update`를 반드시 강조해야 한다.
- 구현 초반에 source harvesting를 너무 크게 벌리지 말고, pilot 6 events부터 만드는 것이 안전하다.

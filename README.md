# tech-doc 스킬

기술 주제를 블로그 스타일의 한국어 입문자용 기술 문서로 작성하는 Claude Code 스킬입니다.

## 왜 만들었나

우리 팀은 매주 **tech weekly**에서 기술 하나를 골라 발표합니다. 신기술을 다루기도 하고, 그동안 당연하게 쓰던 기술을 더 깊게 파보기도 합니다. 발표자료를 만들 때마다 AI에게 같은 요청을 반복했고, 그 요청을 스킬 하나로 옮겼습니다.

| 매번 겪던 불편 | 스킬이 해결하는 방법 |
| --- | --- |
| "입문자용으로", "비유 먼저"를 매번 다시 설명한다 | 작성 순서 6단계를 `SKILL.md`에 고정 |
| 영어 용어가 풀이 없이 튀어나온다 | 처음 나올 때 한 줄 풀이, 자주 쓰는 비유는 `stack-glossary.md`에 모음 |
| 쉽게 써달라고 하면 원리까지 빠진다 | "왜 그렇게 동작하는가"를 반드시 남기는 규칙 |
| 공식 사실과 해석이 섞여 질문에 답하기 어렵다 | 공식 문서 내용과 우리 해석을 구분하고 출처를 문장 옆에 표시 |
| 자료마다 품질이 들쭉날쭉하다 | 발행 전 `publish-checklist.md`로 점검 |

## 실제로 써 본 결과

### 1. 새 대화에서 한마디로 발동

2026-12-29, 빈 폴더에서 새 Claude Code 세션을 열고 **스킬 이름을 말하지 않고** 요청했습니다.

```
이번 주 tech weekly에서 ThreadLocal을 발표하려고 해. 입문자용으로 풀어줘.
```

| 확인한 것 | 결과 |
| --- | --- |
| 스킬 자동 호출 | 첫 번째 동작으로 `tech-doc-skill` 호출 |
| 글 구조 | "이런 분을 위한 글" → 비유 → 원리 → 주의 → "정리하면" → "오늘 바로 할 수 있는 것" |
| 걸린 시간 | 약 57초 |
| 아쉬운 점 | 권한이 없는 세션이라 예제 코드를 실행하지 못함. 발표 전 직접 실행 필요 |

받은 답변 전문: [examples/threadlocal/result.md](examples/threadlocal/result.md)

### 2. tech weekly 카드뉴스: ConcurrentHashMap

[ConcurrentHashMap에 대해 알아보자](https://parkmuhyeun.github.io/woowacourse/2023-09-09-Concurrent-Hashmap/)를 읽고, 이 스킬의 규칙으로 카드 10장을 만들었습니다.

| 표지 | 비유 | 주의사항 |
| --- | --- | --- |
| ![표지](examples/concurrent-hashmap/cards/01.png) | ![사물함 비유](examples/concurrent-hashmap/cards/03.png) | ![나쁜 예와 좋은 예](examples/concurrent-hashmap/cards/09.png) |

- 발표용 페이지: [index.html](examples/concurrent-hashmap/index.html) (내려받아 브라우저로 열고 좌우 방향키로 이동)
- 이미지 10장: [cards/](examples/concurrent-hashmap/cards)
- 카드 속 수치를 재현하는 코드: [Lab.java](examples/concurrent-hashmap/Lab.java) (`java Lab.java`, JDK 21)

원문을 옮기는 데서 끝내지 않고 공식 문서와 OpenJDK 소스로 확인했습니다. 그 과정에서 락의 단위를 "Entry별"에서 "버킷의 첫 노드"로 바로잡았고, `get` 후 `put`을 하면 값이 사라지는 함정을 실험으로 추가했습니다.

### 3. 새 주제로 다시 사용: MongoDB Bulk insert

같은 날 다른 주제를 요청했습니다. 이번에도 스킬 이름은 말하지 않았습니다.

```
mongodb 의 Bulk insert 에 대해서 기술 문서 형태로 카드 뉴스를 만들어줘.
- 원리, 효과/성능, 실사용 사례, 주의점
```

이 요청을 새 세션에 넣었을 때도 첫 번째 동작은 `tech-doc-skill` 호출이었습니다. 이 세션은 발동 확인용이라 중간에 끝냈고, 아래 카드 11장은 작업 중이던 대화에서 만들었습니다.

| 표지 | 성능 | 주의사항 |
| --- | --- | --- |
| ![표지](examples/mongodb-bulk-insert/cards/01.png) | ![성능 비교](examples/mongodb-bulk-insert/cards/05.png) | ![재전송 주의](examples/mongodb-bulk-insert/cards/09.png) |

- 발표용 페이지: [index.html](examples/mongodb-bulk-insert/index.html), 이미지: [cards/](examples/mongodb-bulk-insert/cards)
- 수치를 재현하는 코드: [lab.py](examples/mongodb-bulk-insert/lab.py) (테스트용 MongoDB에서만 실행)

## 폴더 구성

```
tech-doc-skill/
  SKILL.md                        # 진입점: 작성 순서, 핵심 규칙, 자주 하는 실수
  references/
    style-guide.md                # 톤·문장 패턴·시각 장치 세부 규칙
    publish-checklist.md          # 발행 전 점검 항목
    stack-glossary.md             # 스택별 용어 풀이·비유 모음 (Java/Spring/Kafka/Redis 등)
  templates/
    article-outline.md            # 글 뼈대 템플릿
    example-article.md            # 스타일 적용 견본 (Kafka Consumer Group)
  examples/
    concurrent-hashmap/           # tech weekly 카드뉴스 (HTML, PNG 10장, 실험 코드)
    mongodb-bulk-insert/          # Bulk insert 카드뉴스 (HTML, PNG 11장, 실험 코드)
    threadlocal/                  # 새 대화 발동 테스트에서 받은 답변 전문
```

## 설치

스킬 폴더를 아래 위치 중 하나에 복사하면 됩니다.

| 위치 | 의미 | 경로 |
| --- | --- | --- |
| 개인 스킬 | 모든 프로젝트에서 사용 | `~/.claude/skills/tech-doc-skill/` |
| 프로젝트 스킬 | 이 저장소에서만 사용(팀 공유) | `.claude/skills/tech-doc-skill/` |

예시:

```bash
cp -r tech-doc-skill ~/.claude/skills/
```

## 사용

직접 호출:

```
/tech-doc-skill
Redis 분산 락을 입문자용 기술 블로그로 정리해줘.
```

또는 자연어로 (description이 신호가 되어 자동 호출):

```
Spring Batch의 Chunk 처리 원리를 기술 스타일 입문 글로 써줘.
```

## 개선하는 법

기술 블로그 글이 알려준 방식 그대로입니다.

1. 글을 한 편 써본다.
2. 마음에 안 드는 지점을 찾는다. (용어 풀이 누락, 비유 남발, 원리 생략 등)
3. `SKILL.md`의 `자주 하는 실수(gotchas)`에 한 줄 추가한다.
4. 다시 써보고 비교한다.

처음부터 완벽할 필요는 없습니다. 실제 작업에서 나온 실수를 하나씩 적어가며 좋아집니다.

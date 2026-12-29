파일 쓰기와 코드 실행 권한이 없어서 저장은 못 했고, 발표 원고를 여기에 바로 드립니다. **예제 코드는 실행해 보지 못했고, 적어둔 출력은 예상 결과**이니 발표 전에 한 번 돌려보세요.

---

# ThreadLocal 입문: 로그인한 적 없는 손님이 왜 '철수'로 보일까?

**이런 분을 위한 글입니다**
- `ThreadLocal`을 들어는 봤지만 직접 써본 적은 없는 분
- Spring이 로그인 사용자를 어떻게 기억하는지 궁금했던 분

**읽고 나면** ThreadLocal이 왜 필요한지, 왜 `remove()`를 꼭 불러야 하는지 설명할 수 있습니다.

## 1. 문제: 변수 하나를 여럿이 같이 쓰면

스레드는 프로그램 안에서 일을 처리하는 일꾼입니다. 전통적인 Java 웹 서버는 보통 요청 하나를 일꾼 한 명에게 맡깁니다.

이때 현재 사용자를 `static` 변수에 담으면 어떻게 될까요?

```java
public class SharedDemo {
    static String currentUser; // 모든 스레드가 함께 쓴다

    static void handle(String user) {
        currentUser = user;
        sleep(100); // 그 사이 다른 요청이 끼어든다
        System.out.println(user + "의 요청 → 조회된 사용자: " + currentUser);
    }

    public static void main(String[] args) {
        new Thread(() -> handle("철수")).start();
        sleep(30);
        new Thread(() -> handle("영희")).start();
    }

    static void sleep(long ms) {
        try { Thread.sleep(ms); }
        catch (InterruptedException e) { Thread.currentThread().interrupt(); }
    }
}
```

```text
철수의 요청 → 조회된 사용자: 영희
영희의 요청 → 조회된 사용자: 영희
```

철수가 저장한 값을 영희가 덮어썼습니다. 실제 서비스라면 철수에게 영희의 정보가 보이는 사고입니다.

## 2. 해결: 일꾼마다 개인 사물함을 주자

공용 변수가 **사무실 화이트보드**라면, ThreadLocal은 **개인 사물함**에 가깝습니다. 모두 똑같이 "사물함을 연다"고 말하지만, 각자 자기 것이 열립니다.

[공식 문서](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/lang/ThreadLocal.html)는 이를 스레드 지역 변수(thread-local variables)를 제공하는 클래스라고 소개합니다. 사용자 ID나 트랜잭션 ID처럼 스레드에 연결할 상태를 대표적인 용도로 듭니다.

| 메서드 | 하는 일 | 비유 |
|---|---|---|
| `set(값)` | 현재 스레드의 값을 저장 | 내 사물함에 넣기 |
| `get()` | 현재 스레드의 값을 조회 | 내 사물함 열어보기 |
| `remove()` | 현재 스레드의 값을 삭제 | 내 사물함 비우기 |

앞의 코드에서 변수와 `handle()`만 바꿉니다.

```java
static final ThreadLocal<String> currentUser = new ThreadLocal<>();

static void handle(String user) {
    currentUser.set(user);
    try {
        sleep(100);
        System.out.println(user + "의 요청 → 조회된 사용자: " + currentUser.get());
    } finally {
        currentUser.remove();
    }
}
```

```text
철수의 요청 → 조회된 사용자: 철수
영희의 요청 → 조회된 사용자: 영희
```

변수는 하나인데 스레드마다 다른 값이 나옵니다.

## 3. 원리: 값은 스레드가 들고 있다

이름만 보면 ThreadLocal 안에 값이 들어 있을 것 같지만, OpenJDK 구현은 반대입니다. **각 스레드가 자기만의 보관함(Map)을 갖고, ThreadLocal은 값을 찾는 열쇠 역할**을 합니다.

| 스레드 | 열쇠 | 값 |
|---|---|---|
| Thread-1의 보관함 | `currentUser` | 철수 |
| Thread-2의 보관함 | `currentUser` | 영희 |

`get()`은 "지금 실행 중인 스레드의 보관함에서, 나를 열쇠로 값을 찾아줘"라는 뜻입니다. 서로의 보관함을 건드리지 않으니 잠금(lock)도 필요 없습니다.

단, 여러 스레드가 **같은 객체**를 각자 `set()`하면 그 객체는 여전히 공유됩니다. ThreadLocal이 객체를 복사해 주지는 않습니다.

## 4. 어디에 쓰일까?

메서드마다 `user`를 넘기지 않아도, 같은 스레드 안이라면 어디서든 꺼낼 수 있다는 점이 유용합니다.

| 사용처 | 보관하는 것 |
|---|---|
| Spring Security `SecurityContextHolder` (기본 설정) | 로그인 사용자 정보 |
| Spring `@Transactional` (일반적인 JDBC/JPA 방식) | 현재 트랜잭션의 DB 커넥션 등 |
| 로깅 도구의 MDC (로그에 공통으로 붙일 정보) | 요청 추적 ID |

## 5. 주의: 사물함을 안 비우면 생기는 일

서버는 스레드를 매번 새로 만들지 않고, 미리 만들어 둔 스레드를 돌려씁니다. 이를 **스레드 풀**이라고 합니다. 요청은 끝나도 스레드와 사물함은 남습니다.

```java
import java.util.concurrent.*;

public class LeakDemo {
    static final ThreadLocal<String> currentUser = new ThreadLocal<>();

    public static void main(String[] args) throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(1); // 1개를 재사용

        // 요청 1: 철수. 값을 넣고 지우지 않는다
        pool.submit(() -> currentUser.set("철수")).get();

        // 요청 2: 로그인하지 않은 손님
        pool.submit(() ->
            System.out.println("손님 요청의 사용자: " + currentUser.get())).get();

        pool.shutdown();
    }
}
```

```text
손님 요청의 사용자: 철수
```

손님은 값을 넣은 적이 없는데 철수로 보입니다. 앞사람의 짐이 사물함에 남아 있었기 때문입니다.

| 나쁜 예 | 좋은 예 |
|---|---|
| `set()` 후 그대로 종료 | `finally`에서 `remove()` |
| 정상 종료될 때만 `remove()` | 예외가 나도 반드시 `remove()` |

값이 오래 남으면 메모리 누수로도 이어질 수 있습니다. 스레드가 살아 있는 동안 값도 계속 붙잡혀 있을 수 있기 때문입니다.

**하나 더: 다른 스레드로는 값이 따라가지 않습니다.** `@Async`나 `CompletableFuture`로 작업을 다른 스레드에 넘기면 `get()`이 `null`일 수 있습니다. 필요한 값은 인자로 직접 넘기는 것이 가장 단순합니다.

## 정리하면

- ThreadLocal은 **스레드마다 따로 갖는 개인 사물함**입니다.
- 값은 스레드가 들고 있고, ThreadLocal은 열쇠입니다.
- 스레드는 재사용되므로 **`set()`했다면 `finally`에서 `remove()`** 합니다.
- 다른 스레드로는 값이 자동으로 넘어가지 않습니다.

## 오늘 바로 할 수 있는 것

1. `LeakDemo`를 실행한 뒤, 요청 1에 `try/finally`와 `remove()`를 넣어 결과가 `null`로 바뀌는지 확인해 보세요.
2. 팀 코드에서 `ThreadLocal`을 검색해 `remove()`가 짝지어 있는지 살펴보세요.

---

## 발표 팁

- **순서:** `LeakDemo` 결과를 먼저 보여주고 "손님이 왜 철수일까요?"로 시작한 뒤, 5장에서 답을 공개하면 집중도가 높습니다.
- **예상 질문 1, "그냥 파라미터로 넘기면 안 되나요?"** 가능하면 그편이 명확합니다. ThreadLocal은 인증, 트랜잭션, 로깅처럼 거의 모든 계층에 필요한 정보에 어울립니다.
- **예상 질문 2, "가상 스레드에서도 되나요?"** 됩니다. 다만 스레드 수가 매우 많아질 수 있어, 무거운 객체를 스레드마다 캐싱하는 용도는 피하는 편이 좋습니다. 대안으로는 JDK 25에서 정식 기능이 된 `ScopedValue`가 있습니다.

직접 확인한 출처는 위에 링크한 `ThreadLocal` 공식 문서뿐입니다. Spring, 내부 구현, 가상 스레드, `ScopedValue` 설명은 제가 아는 내용으로 썼으니, 슬라이드에 넣기 전에 공식 문서와 대조해 보세요.

발표 시간을 알려주시면 그에 맞춰 분량을 줄이고 슬라이드 구성으로 나눠 드리겠습니다.

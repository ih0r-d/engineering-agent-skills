# Virtual threads

Load for Java 21+ server workloads using many blocking I/O tasks, or when diagnosing pinning,
resource exhaustion, and thread-local assumptions.

- Virtual threads improve scalability for high concurrency dominated by blocking waits; they do not
  make CPU-bound code execute faster. Bound the scarce resource (database connections, remote
  service capacity, memory), not virtual thread count alone.
- Use one virtual thread per task when the task model fits and the runtime supports it. Do not pool
  virtual threads merely to limit concurrency; use a semaphore or resource-specific pool for that
  limit.
- Keep request state and cleanup scoped to task lifetime. Thread locals work but can multiply memory
  at high concurrency; prefer explicit parameters or scoped context where supported.
- On JDK 21, a virtual thread can pin its carrier when it blocks while holding a monitor in
  `synchronized` code or when a native frame keeps it mounted. JDK 24 removes monitor-related
  pinning from ordinary synchronized paths. Native code that calls back into blocking Java and some
  JVM paths such as class loading or initialization can still keep a carrier occupied.
- Identify the deployed JDK and vendor build before choosing diagnostics. On JDK 21, check JFR
  `jdk.VirtualThreadPinned` and available `jdk.tracePinnedThreads` modes. In HotSpot with JEP 491,
  the trace property has no effect and JFR remains useful for the pinning cases it records. Check
  event settings and thresholds and correlate stacks with carrier utilization and latency. Change
  synchronization only when runtime evidence supports it.
- Preserve interruption and cancellation semantics. A cheap thread is still work that consumes CPU,
  sockets, memory, and downstream capacity.
- Verify library support, thread-affinity assumptions, and observability integrations before
  enabling virtual threads in a framework. Compare throughput, tail latency, and resource saturation
  under representative concurrency.

In JDK 21, `ScopedValue` is a preview API and needs the project's preview opt-in. It is a standard
API in JDK 25. Compare the target release's API before assuming preview signatures carry forward.

Sources. [JEP 444](https://openjdk.org/jeps/444) · [JEP 491](https://openjdk.org/jeps/491) ·
[JEP 506](https://openjdk.org/jeps/506) ·
[Oracle JDK 21 virtual threads](https://docs.oracle.com/en/java/javase/21/core/virtual-threads.html)
·
[Oracle JDK 24 virtual threads](https://docs.oracle.com/en/java/javase/24/core/virtual-threads.html)
·
[ScopedValue Java 21 API](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/ScopedValue.html)
·
[ScopedValue Java 25 API](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/lang/ScopedValue.html)

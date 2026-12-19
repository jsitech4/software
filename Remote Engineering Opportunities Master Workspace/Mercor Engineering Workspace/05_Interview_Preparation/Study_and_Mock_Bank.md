# Independent practice plan — not actual Mercor questions

## Technical study priorities
1. Embedded C/C++: volatile vs atomic, interrupt safety, memory ownership, stack/heap, pointer bounds, undefined behavior, fixed-width integer arithmetic.
2. MCU architecture: STM32/ESP32 clocks, timers, interrupt priorities, DMA, ADC sampling, UART/SPI/I2C/CAN, reset/watchdog, brownout, low power.
3. RTOS: task scheduling, priority inversion, mutexes, semaphores, queues, deadlines, race conditions, ISR-safe APIs.
4. Hardware: power budget, regulator selection, decoupling, ground return, signal integrity, PCB stack-up, ERC/DRC, BOM/DFM and bring-up.
5. Verification: requirement traceability, unit/integration/HIL tests, boundary cases, tolerance, reproducible logs, root-cause investigation and acceptance criteria.
6. System design: constraints, architecture, interface contracts, fault handling, tradeoffs, lifecycle and security.
7. Evaluation: use explicit criteria, distinguish factual correctness from style, identify uncertainty, make evidence-based judgments in authorized projects.

## Fictional practice interview prompts
- Explain your professional experience in 90 seconds without overstating specific skills.
- Compare polling, interrupts and DMA for a hypothetical sensor logger. Discuss throughput, latency and CPU overhead.
- Explain why volatile is not a synchronization primitive. How would you protect shared state between an ISR and main loop?
- Describe a generic PCB bring-up procedure and how you isolate a failed power rail.
- Design a fictional environmental logger with data retention and fault recovery. State constraints and tradeoffs.
- Explain how priority inversion occurs and a mitigation.
- Explain how to verify UART frame errors, timing and noisy measurements.
- Describe an actual non-confidential engineering challenge using situation, task, action and result. Do not fabricate measurements.
- Compare two hypothetical firmware solutions against stated requirements and identify missing tests.
- Describe how you mentor a junior engineer and communicate unresolved risks.

Practice rubric: score technical correctness, clarity, evidence, tradeoffs and honesty 0–2 each. Give feedback after each practice answer. These prompts are independent preparation, not purported Mercor interview questions. Model answers may be generated for practice only before an official evaluation. Do not reuse as live scripts.

"""Acceptance tests for the adaptive backpressure manager."""

from __future__ import annotations

import pytest

from camunda_orchestration_sdk.runtime.clock import ManualClock
from camunda_orchestration_sdk.runtime.contract_kernel import PermitToken
from camunda_orchestration_sdk.runtime.backpressure import (
    AsyncBackpressureManager,
    BackpressureManager,
    BackpressureQueueFull,
    EXEMPT_METHODS,
    is_backpressure_error,
    is_backpressure_response,
)

# Re-declare constants used by tests (mirrors runtime defaults).
_DECAY_QUIET_S: float = 2.0
_INITIAL_MAX: int = 16
_MAX_WAITERS: int = 1000
_RECOVERY_INTERVAL_S: float = 1.0
_SEVERE_THRESHOLD: int = 3
_SOFT_FACTOR: float = 0.70
_UNLIMITED_AFTER_HEALTHY_S: float = 30.0


# ---------------------------------------------------------------------------
# is_backpressure_response
# ---------------------------------------------------------------------------


class TestIsBackpressureResponse:
    def test_429_is_backpressure(self):
        assert is_backpressure_response(429) is True

    def test_503_with_resource_exhausted(self):
        assert is_backpressure_response(503, "RESOURCE_EXHAUSTED") is True

    def test_503_bare(self):
        assert is_backpressure_response(503) is True

    def test_500_with_resource_exhausted(self):
        assert is_backpressure_response(500, "RESOURCE_EXHAUSTED") is True

    def test_500_without_resource_exhausted(self):
        assert is_backpressure_response(500, "Internal error") is False

    def test_200_not_backpressure(self):
        assert is_backpressure_response(200) is False


# ---------------------------------------------------------------------------
# is_backpressure_error
# ---------------------------------------------------------------------------


class TestIsBackpressureError:
    def test_with_status_code_and_content(self):
        class FakeError(Exception):
            status_code = 429
            content = b"Too Many Requests"

        assert is_backpressure_error(FakeError()) is True

    def test_with_non_backpressure_error(self):
        class FakeError(Exception):
            status_code = 404
            content = b"Not Found"

        assert is_backpressure_error(FakeError()) is False

    def test_with_plain_exception(self):
        assert is_backpressure_error(Exception("boom")) is False


# ---------------------------------------------------------------------------
# EXEMPT_METHODS
# ---------------------------------------------------------------------------


def test_exempt_methods_is_frozen():
    assert isinstance(EXEMPT_METHODS, frozenset)
    assert "complete_job" in EXEMPT_METHODS
    assert "fail_job" in EXEMPT_METHODS
    assert "throw_job_error" in EXEMPT_METHODS
    assert "complete_user_task" in EXEMPT_METHODS


# ---------------------------------------------------------------------------
# BackpressureManager (sync, BALANCED)
# ---------------------------------------------------------------------------


class TestBackpressureManagerBalanced:
    def _make(
        self, clock: ManualClock | None = None
    ) -> tuple[BackpressureManager, ManualClock]:
        clk = clock or ManualClock(start=1000.0)
        return BackpressureManager(profile="BALANCED", clock=clk), clk

    def test_starts_healthy_unlimited(self):
        bp, _ = self._make()
        state = bp.get_state()
        assert state["severity"] == "healthy"
        assert state["permits_max"] is None  # unlimited until first BP

    def test_acquire_when_unlimited(self):
        bp, _ = self._make()
        bp.acquire()  # should not raise (unlimited)
        bp.release()

    def test_first_signal_boots_to_soft(self):
        bp, _ = self._make()
        bp.record_backpressure()
        state = bp.get_state()
        assert state["severity"] == "soft"
        assert state["permits_max"] is not None
        # Boots to _INITIAL_MAX then scales by soft factor
        import math

        expected = max(1, math.ceil(_INITIAL_MAX * _SOFT_FACTOR))
        assert state["permits_max"] == expected

    def test_first_signal_sets_initial_max(self):
        bp, _ = self._make()
        bp.record_backpressure()
        state = bp.get_state()
        import math

        expected = max(1, math.ceil(_INITIAL_MAX * _SOFT_FACTOR))
        assert state["permits_max"] == expected

    def test_severe_after_threshold(self):
        bp, _ = self._make()
        for _ in range(_SEVERE_THRESHOLD):
            bp.record_backpressure()
        assert bp.severity == "severe"

    def test_permits_decrease_on_severe(self):
        bp, _ = self._make()
        # First signal: boots & scales to soft
        bp.record_backpressure()
        soft_max = bp.get_state()["permits_max"]
        # Continue to severe
        for _ in range(_SEVERE_THRESHOLD - 1):
            bp.record_backpressure()
        severe_max = bp.get_state()["permits_max"]
        assert severe_max is not None
        assert soft_max is not None
        assert severe_max < soft_max

    def test_recovery_additive_then_multiplicative(self):
        bp, clk = self._make()
        bp.record_backpressure()
        max_after_signal = bp.get_state()["permits_max"]
        assert max_after_signal is not None

        # Advance past decay quiet + recovery interval to trigger recovery
        clk.advance_sync(_DECAY_QUIET_S + _RECOVERY_INTERVAL_S + 0.1)
        bp.record_healthy_hint()
        state = bp.get_state()
        # Should have recovered (severity decayed to healthy, permits increased)
        assert state["severity"] == "healthy"
        assert state["permits_max"] is not None
        assert state["permits_max"] > max_after_signal

    def test_sustained_healthy_returns_unlimited(self):
        bp, clk = self._make()
        bp.record_backpressure()

        # Recover severity to healthy first
        clk.advance_sync(_DECAY_QUIET_S + _RECOVERY_INTERVAL_S + 0.1)
        bp.record_healthy_hint()
        assert bp.severity == "healthy"

        # Advance past the sustained-healthy threshold
        clk.advance_sync(_UNLIMITED_AFTER_HEALTHY_S + _RECOVERY_INTERVAL_S + 0.1)
        bp.record_healthy_hint()

        state = bp.get_state()
        assert state["permits_max"] is None  # returned to unlimited

    def test_acquire_blocks_when_at_capacity(self):
        import threading

        bp, _ = self._make()
        bp.record_backpressure()
        state = bp.get_state()
        cap = state["permits_max"]
        assert cap is not None

        # Fill up permits
        for _ in range(int(cap)):
            bp.acquire()

        # Next acquire should block — run in a thread with timeout
        acquired = threading.Event()

        def try_acquire():
            bp.acquire()
            acquired.set()

        t = threading.Thread(target=try_acquire, daemon=True)
        t.start()
        assert not acquired.wait(timeout=0.1)

        # Release one permit → should unblock
        bp.release()
        assert acquired.wait(timeout=1.0)


# ---------------------------------------------------------------------------
# BackpressureManager (sync, LEGACY)
# ---------------------------------------------------------------------------


class TestBackpressureManagerLegacy:
    def test_legacy_never_gates(self):
        bp = BackpressureManager(profile="LEGACY")
        bp.record_backpressure()
        bp.record_backpressure()
        bp.record_backpressure()
        state = bp.get_state()
        # Severity tracks signals but permits stay unlimited
        assert state["severity"] == "severe"
        assert state["permits_max"] is None

    def test_legacy_acquire_release_noop(self):
        bp = BackpressureManager(profile="LEGACY")
        bp.record_backpressure()
        bp.acquire()  # should not block
        bp.release()  # should not raise


# ---------------------------------------------------------------------------
# BackpressureManager — queue full
# ---------------------------------------------------------------------------


class TestBackpressureQueueFull:
    def test_raise_when_waiters_at_capacity(self):
        """Verify acquire() raises BackpressureQueueFull when waiter queue is saturated.

        We directly set _waiters to the max to avoid spawning 1000+ threads in tests.
        """
        clk = ManualClock(start=1000.0)
        bp = BackpressureManager(profile="BALANCED", clock=clk)
        bp.record_backpressure()
        cap = bp.get_state()["permits_max"]
        assert cap is not None

        # Fill permits so the next acquire must wait
        for _ in range(int(cap)):
            bp.acquire()

        # Simulate saturated waiter queue
        bp._waiters = _MAX_WAITERS  # pyright: ignore[reportPrivateUsage]

        with pytest.raises(BackpressureQueueFull):
            bp.acquire()

        # Cleanup
        bp._waiters = 0  # pyright: ignore[reportPrivateUsage]
        for _ in range(int(cap)):
            bp.release()


# ---------------------------------------------------------------------------
# AsyncBackpressureManager
# ---------------------------------------------------------------------------


class TestAsyncBackpressureManager:
    @pytest.mark.asyncio
    async def test_starts_healthy_unlimited(self):
        bp = AsyncBackpressureManager(profile="BALANCED")
        state = bp.get_state()
        assert state["severity"] == "healthy"
        assert state["permits_max"] is None  # unlimited until first BP

    @pytest.mark.asyncio
    async def test_signal_boots_permits(self):
        clk = ManualClock(start=1000.0)
        bp = AsyncBackpressureManager(profile="BALANCED", clock=clk)
        await bp.record_backpressure()
        state = bp.get_state()
        assert state["severity"] == "soft"
        assert state["permits_max"] is not None

    @pytest.mark.asyncio
    async def test_legacy_observe_only(self):
        clk = ManualClock(start=1000.0)
        bp = AsyncBackpressureManager(profile="LEGACY", clock=clk)
        await bp.record_backpressure()
        await bp.record_backpressure()
        await bp.record_backpressure()
        state = bp.get_state()
        assert state["severity"] == "severe"
        assert state["permits_max"] is None

    @pytest.mark.asyncio
    async def test_acquire_release_cycle(self):
        clk = ManualClock(start=1000.0)
        bp = AsyncBackpressureManager(profile="BALANCED", clock=clk)
        await bp.record_backpressure()
        cap = bp.get_state()["permits_max"]
        assert cap is not None

        # Fill permits
        for _ in range(int(cap)):
            await bp.acquire()

        # Release one and re-acquire
        await bp.release()
        await bp.acquire()  # should not hang


# ---------------------------------------------------------------------------
# Configuration integration
# ---------------------------------------------------------------------------


class TestBackpressureConfiguration:
    def test_default_profile_is_balanced(self):
        from camunda_orchestration_sdk.runtime.configuration_resolver import (
            CamundaSdkConfiguration,
        )

        config = CamundaSdkConfiguration()
        assert config.CAMUNDA_SDK_BACKPRESSURE_PROFILE == "BALANCED"

    def test_legacy_profile_accepted(self):
        from camunda_orchestration_sdk.runtime.configuration_resolver import (
            CamundaSdkConfiguration,
        )

        config = CamundaSdkConfiguration(CAMUNDA_SDK_BACKPRESSURE_PROFILE="LEGACY")
        assert config.CAMUNDA_SDK_BACKPRESSURE_PROFILE == "LEGACY"

    def test_invalid_profile_rejected(self):
        from pydantic import ValidationError
        from camunda_orchestration_sdk.runtime.configuration_resolver import (
            CamundaSdkConfiguration,
        )

        with pytest.raises(ValidationError):
            CamundaSdkConfiguration(CAMUNDA_SDK_BACKPRESSURE_PROFILE="INVALID")  # ty: ignore[invalid-argument-type]

    def test_env_var_sets_profile(self, monkeypatch: pytest.MonkeyPatch):
        monkeypatch.setenv("CAMUNDA_SDK_BACKPRESSURE_PROFILE", "LEGACY")
        from camunda_orchestration_sdk.runtime.configuration_resolver import (
            ConfigurationResolver,
            read_environment,
        )

        resolved = ConfigurationResolver(
            environment=read_environment(),
        ).resolve()
        assert resolved.effective.CAMUNDA_SDK_BACKPRESSURE_PROFILE == "LEGACY"


# ---------------------------------------------------------------------------
# Kernel-backed permit tokens (issue #517)
# ---------------------------------------------------------------------------


def test_a_permit_from_a_previous_epoch_never_drains_the_new_one() -> None:
    """The manager hands out the kernel's generation-tagged token. Releasing a token taken
    before the gate went unlimited (and capped again) must not free a permit of the new
    epoch; a port that keeps its own counter, or releases without the token, fails this."""
    clk = ManualClock(start=1000.0)
    bp = BackpressureManager(profile="BALANCED", clock=clk)
    bp.record_backpressure()
    old = bp.acquire()
    # Quiet long enough to decay to healthy, then sustained healthy returns to unlimited.
    for _ in range(40):
        clk.advance_sync(1.0)
        bp.record_healthy_hint()
    assert bp.get_state()["permits_max"] is None
    bp.record_backpressure()  # capped again: a new generation
    fresh = bp.acquire()
    assert fresh.generation != old.generation
    assert bp.get_state()["permits_current"] == 2, "carried permit still counts"
    bp.release(old)
    assert bp.get_state()["permits_current"] == 1, "old-epoch token drained the new epoch"
    bp.release(fresh)
    assert bp.get_state()["permits_current"] == 0


def test_repeated_release_never_frees_another_holders_permit_sync() -> None:
    bp = BackpressureManager(profile="BALANCED", clock=ManualClock(start=1000.0))
    bp.record_backpressure()  # capped
    a = bp.acquire()
    bp.acquire()
    assert bp.get_state()["permits_current"] == 2
    bp.release(a)
    bp.release(a)
    assert bp.get_state()["permits_current"] == 1, "double release freed B's permit"


def test_repeated_release_never_frees_another_holders_permit_async() -> None:
    import asyncio

    async def run() -> None:
        bp = AsyncBackpressureManager(profile="BALANCED", clock=ManualClock(start=1000.0))
        await bp.record_backpressure()
        a = await bp.acquire()
        await bp.acquire()
        await bp.release(a)
        await bp.release(a)
        assert bp.get_state()["permits_current"] == 1

    asyncio.run(run())


def test_legacy_profile_never_gates_beyond_the_kernel_outstanding_limit() -> None:
    import asyncio

    from camunda_orchestration_sdk.runtime import contract_kernel as kernel

    bp = BackpressureManager(profile="LEGACY", clock=ManualClock(start=1000.0))
    for _ in range(kernel.SLOT_COUNT_LAST + 5):
        bp.acquire()  # would queue forever if LEGACY were counted

    async def run() -> None:
        abp = AsyncBackpressureManager(profile="LEGACY", clock=ManualClock(start=1000.0))
        for _ in range(kernel.SLOT_COUNT_LAST + 5):
            await asyncio.wait_for(abp.acquire(), timeout=5)

    asyncio.run(run())


@pytest.mark.parametrize("order", ["owner_last", "owner_first"])
def test_tokenless_release_mixed_with_token_release_frees_all(order: str) -> None:
    """Mixing a tokenless release() with token releases never leaves a permit counted."""
    clk = ManualClock(start=1000.0)
    bp = BackpressureManager(profile="BALANCED", clock=clk)
    bp.record_backpressure()
    a = bp.acquire()
    b = bp.acquire()
    assert b is not None
    if order == "owner_last":
        bp.release()  # B's tokenless release (may pick A's token)
        bp.release(a)
    else:
        bp.release(a)
        bp.release()
    bp.release(a)  # repeated release stays a no-op
    assert bp.get_state()["permits_current"] == 0



def test_sync_record_reads_clock_under_lock() -> None:
    """The timestamp must be sampled while the manager lock is held."""
    clk = ManualClock(start=1000.0)
    bp = BackpressureManager(profile="BALANCED", clock=clk)
    held: list[bool] = []
    real_now = clk.now

    def spy_now() -> float:
        held.append(bp._lock.locked())  # pyright: ignore[reportPrivateUsage]
        return real_now()

    clk.now = spy_now  # ty: ignore[invalid-assignment]
    bp.record_backpressure()
    bp.record_healthy_hint()
    assert held and all(held)


@pytest.mark.asyncio
async def test_async_record_reads_clock_under_lock() -> None:
    clk = ManualClock(start=1000.0)
    bp = AsyncBackpressureManager(profile="BALANCED", clock=clk)
    held: list[bool] = []
    real_now = clk.now

    def spy_now() -> float:
        held.append(bp._lock.locked())  # pyright: ignore[reportPrivateUsage]
        return real_now()

    clk.now = spy_now  # ty: ignore[invalid-assignment]
    await bp.record_backpressure()
    await bp.record_healthy_hint()
    assert held and all(held)


def _release_orders() -> list[tuple[str, ...]]:
    import itertools

    # One holder (any of a/b/c) releases tokenlessly ("-"); the others release by token.
    out: list[tuple[str, ...]] = []
    for anon in "abc":
        names = [n for n in "abc" if n != anon] + ["-"]
        out.extend(itertools.permutations(names))
    return out


@pytest.mark.parametrize("order", _release_orders())
def test_tokenless_release_never_leaks_with_three_holders(order: tuple[str, ...]) -> None:
    """A displaced token's owner must not strand a permit, however releases interleave."""
    bp = BackpressureManager(profile="BALANCED", clock=ManualClock(start=1000.0))
    bp.record_backpressure()
    toks = {n: bp.acquire() for n in "abc"}
    for who in order:
        bp.release(None if who == "-" else toks[who])
    assert bp.get_state()["permits_current"] == 0
    for t in toks.values():
        bp.release(t)  # repeats stay no-ops
    assert bp.get_state()["permits_current"] == 0


@pytest.mark.parametrize("order", _release_orders())
def test_tokenless_release_never_leaks_with_three_holders_async(order: tuple[str, ...]) -> None:
    import asyncio

    async def run() -> None:
        bp = AsyncBackpressureManager(profile="BALANCED", clock=ManualClock(start=1000.0))
        await bp.record_backpressure()
        toks = {n: await bp.acquire() for n in "abc"}
        for who in order:
            await bp.release(None if who == "-" else toks[who])
        assert bp.get_state()["permits_current"] == 0
        for t in toks.values():
            await bp.release(t)
        assert bp.get_state()["permits_current"] == 0

    asyncio.run(run())


def test_tokenless_release_does_not_retain_discarded_tokens() -> None:
    """Substitution bookkeeping must not keep tokens alive once their owners drop them."""
    import asyncio
    import gc

    def sync_count() -> int:
        bp = BackpressureManager(profile="BALANCED", clock=ManualClock(start=1000.0))
        bp.record_backpressure()
        for _ in range(50):
            bp.acquire()  # compatibility caller discards the token
            bp.release()
        gc.collect()
        return len(bp._adapter._substituted)  # pyright: ignore[reportPrivateUsage]

    async def async_count() -> int:
        bp = AsyncBackpressureManager(profile="BALANCED", clock=ManualClock(start=1000.0))
        await bp.record_backpressure()
        for _ in range(50):
            await bp.acquire()
            await bp.release()
        gc.collect()
        return len(bp._adapter._substituted)  # pyright: ignore[reportPrivateUsage]

    assert sync_count() == 0
    assert asyncio.run(async_count()) == 0


@pytest.mark.parametrize("order", _release_orders())
def test_stale_substitution_never_frees_later_acquisition(order: tuple[str, ...]) -> None:
    """Once every original holder has released, no repeated release of an old token may
    free a permit acquired afterwards (it would let the gate exceed its cap)."""
    import asyncio

    bp = BackpressureManager(profile="BALANCED", clock=ManualClock(start=1000.0))
    bp.record_backpressure()
    toks = {n: bp.acquire() for n in "abc"}
    for who in order:
        bp.release(None if who == "-" else toks[who])
    later = bp.acquire()
    for t in toks.values():
        bp.release(t)
    assert bp.get_state()["permits_current"] == 1
    bp.release(later)
    assert bp.get_state()["permits_current"] == 0

    async def run() -> None:
        abp = AsyncBackpressureManager(profile="BALANCED", clock=ManualClock(start=1000.0))
        await abp.record_backpressure()
        atoks = {n: await abp.acquire() for n in "abc"}
        for who in order:
            await abp.release(None if who == "-" else atoks[who])
        alater = await abp.acquire()
        for t in atoks.values():
            await abp.release(t)
        assert abp.get_state()["permits_current"] == 1
        await abp.release(alater)
        assert abp.get_state()["permits_current"] == 0

    asyncio.run(run())


def test_stale_tokenless_substitution_two_holders() -> None:
    """Acquire A/B, tokenless release, release(A), acquire C: release(B) must not free C."""
    bp = BackpressureManager(profile="BALANCED", clock=ManualClock(start=1000.0))
    bp.record_backpressure()
    a = bp.acquire()
    b = bp.acquire()
    bp.release()
    bp.release(a)
    c = bp.acquire()
    bp.release(b)
    assert bp.get_state()["permits_current"] == 1
    bp.release(c)
    assert bp.get_state()["permits_current"] == 0


def _all_schedules(n: int) -> list[tuple[tuple[str, int, str], ...]]:
    """Every interleaving of n holders, each acquiring then releasing once (with its
    token or tokenless), acquisitions in index order."""

    def rec(
        acq: int,
        held: tuple[int, ...],
        done: int,
        seq: tuple[tuple[str, int, str], ...],
    ):
        if done == n:
            yield seq
            return
        if acq < n:
            yield from rec(acq + 1, (*held, acq), done, (*seq, ("acq", acq, "")))
        for h in held:
            rest = tuple(x for x in held if x != h)
            for mode in ("tok", "none"):
                yield from rec(acq, rest, done + 1, (*seq, ("rel", h, mode)))

    return list(rec(0, (), 0, ()))


@pytest.mark.parametrize("discard", [False, True])
@pytest.mark.parametrize("n", [3, 4, 5])
def test_tokenless_chains_never_strand_a_permit_in_any_schedule(n: int, discard: bool) -> None:
    # Class guard for transitive substitution chains (e.g. A, B; B tokenless; C; C
    # tokenless; A with token): whatever the order and mix, all permits come back --
    # also when tokenless releasers discard their tokens, so the chain must not depend
    # on public-token lifetime.
    for seq in _all_schedules(n):
        for mgr in (BackpressureManager(), AsyncBackpressureManager()):
            tokens: dict[int, PermitToken | None] = {}
            for kind, h, mode in seq:
                if kind == "acq":
                    tokens[h] = mgr._adapter.try_acquire()
                else:
                    mgr._adapter.release(tokens[h] if mode == "tok" else None)
                    if discard and mode == "none":
                        tokens[h] = None  # drop the last reference: the token is collected
            assert mgr._adapter.state()["permits_current"] == 0, seq

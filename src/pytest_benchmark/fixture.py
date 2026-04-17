"""
..
  PYTEST_DONT_REWRITE
"""

import cProfile
import gc
import pstats
import sys
import time
import traceback
import typing
from math import ceil
from pathlib import Path

from .timers import compute_timer_precision
from .utils import NameWrapper
from .utils import format_time
from .utils import slugify

statistics: typing.Any
statistics_error: str | None = None
try:
    import statistics
except (ImportError, SyntaxError):
    statistics_error = traceback.format_exc()
    statistics = None
else:
    statistics_error = None
    from .stats import Metadata


class FixtureAlreadyUsed(Exception):
    pass


class PauseInstrumentation:
    def __init__(self, tracer=True, profiler=True):
        self.disable_profiler = profiler
        self.disable_tracer = tracer
        self.prev_tracer = None
        self.prev_profiler = None

    def __enter__(self):
        if self.disable_tracer:
            self.prev_tracer = sys.gettrace()
            if self.prev_tracer:
                sys.settrace(None)
        if self.disable_profiler:
            self.prev_profiler = sys.getprofile()
            if self.prev_profiler:
                sys.setprofile(None)

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.prev_tracer:
            sys.settrace(self.prev_tracer)
        if self.prev_profiler:
            sys.setprofile(self.prev_profiler)


class BenchmarkFixture:
    _precisions: typing.ClassVar[dict[str, float]] = {}

    def __init__(
        self,
        node,
        disable_gc,
        timer,
        min_rounds,
        min_time,
        max_time,
        warmup,
        warmup_iterations,
        calibration_precision,
        add_stats,
        logger,
        warner,
        disabled,
        cprofile,
        cprofile_loops,
        cprofile_dump,
        group=None,
    ):
        self.name = node.name
        self.fullname = node._nodeid
        self.disabled = disabled
        if hasattr(node, 'callspec'):
            self.param = node.callspec.id
            self.params = node.callspec.params
        else:
            self.param = None
            self.params = None
        self.group = group
        self.has_error = False
        self.extra_info = {}
        self.skipped = False

        self._disable_gc = disable_gc
        self._timer = timer.target
        self._min_rounds = min_rounds
        self._max_time = float(max_time)
        self._min_time = float(min_time)
        self._add_stats = add_stats
        self._calibration_precision = calibration_precision
        self._warmup = warmup and warmup_iterations
        self._logger = logger
        self._warner = warner
        self._cleanup_callbacks = []
        self._mode = None
        self.cprofile = cprofile
        self.cprofile_loops = cprofile_loops
        self.cprofile_dump = cprofile_dump
        self.cprofile_stats = None
        self.stats = None

    @property
    def enabled(self):
        pass

    def _get_precision(self, timer):
        pass

    def _make_runner(self, function_to_benchmark, args, kwargs):
        pass

    def _make_stats(self, iterations):
        pass

    def _save_cprofile(self, profile: cProfile.Profile):
        pass

    def __call__(self, function_to_benchmark, *args, **kwargs):
        if self._mode:
            self.has_error = True
            raise FixtureAlreadyUsed(f'Fixture can only be used once. Previously it was used in {self._mode} mode.')
        try:
            self._mode = 'benchmark(...)'
            return self._raw(function_to_benchmark, *args, **kwargs)
        except Exception:
            self.has_error = True
            raise

    def pedantic(self, target, args=(), kwargs=None, setup=None, teardown=None, rounds=1, warmup_rounds=0, iterations=1):
        pass

    def _raw(self, function_to_benchmark, *args, **kwargs):
        pass

    def _raw_pedantic(self, target, args=(), kwargs=None, setup=None, teardown=None, rounds=1, warmup_rounds=0, iterations=1):
        pass

    def weave(self, target, **kwargs):
        pass

    patch = weave

    def _cleanup(self):
        while self._cleanup_callbacks:
            callback = self._cleanup_callbacks.pop()
            callback()
        if not self._mode and not self.skipped:
            self._logger.warning('Benchmark fixture was not used at all in this test!', warner=self._warner, suspend=True)

    def _calibrate_timer(self, runner):
        pass

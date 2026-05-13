from collections import Counter
from threading import Lock


class MetricsService:
    _counters: Counter[str] = Counter()
    _histogram_buckets: Counter[tuple[str, str]] = Counter()
    _histogram_sums: Counter[tuple[str, str]] = Counter()
    _histogram_counts: Counter[tuple[str, str]] = Counter()
    _lock = Lock()
    _default_buckets = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)

    @classmethod
    def increment(cls, name: str, labels: dict[str, str] | None = None) -> None:
        suffix = cls._label_suffix(labels)
        with cls._lock:
            cls._counters[f"{name}{suffix}"] += 1

    @classmethod
    def observe(cls, name: str, value: float, labels: dict[str, str] | None = None) -> None:
        labels = labels or {}
        with cls._lock:
            for bucket in cls._default_buckets:
                if value <= bucket:
                    cls._histogram_buckets[(name, cls._label_suffix({**labels, "le": cls._bucket_text(bucket)}))] += 1
            cls._histogram_buckets[(name, cls._label_suffix({**labels, "le": "+Inf"}))] += 1
            cls._histogram_sums[(name, cls._label_suffix(labels))] += value
            cls._histogram_counts[(name, cls._label_suffix(labels))] += 1

    @classmethod
    def as_prometheus(cls) -> str:
        with cls._lock:
            items = sorted(cls._counters.items())
            bucket_items = sorted(cls._histogram_buckets.items())
            sum_items = sorted(cls._histogram_sums.items())
            count_items = sorted(cls._histogram_counts.items())
        lines = ["# HELP apix_internal_counter APIX in-process counters", "# TYPE apix_internal_counter counter"]
        lines.extend(f"apix_{name} {value}" for name, value in items)
        lines.extend(
            [
                "# HELP apix_request_duration_seconds APIX request duration in seconds",
                "# TYPE apix_request_duration_seconds histogram",
            ]
        )
        lines.extend(f"apix_{name}_bucket{suffix} {value}" for (name, suffix), value in bucket_items)
        lines.extend(f"apix_{name}_sum{suffix} {value}" for (name, suffix), value in sum_items)
        lines.extend(f"apix_{name}_count{suffix} {value}" for (name, suffix), value in count_items)
        return "\n".join(lines) + "\n"

    @classmethod
    def _label_suffix(cls, labels: dict[str, str] | None) -> str:
        if not labels:
            return ""
        label_text = ",".join(f'{key}="{cls._escape_label(value)}"' for key, value in sorted(labels.items()))
        return "{" + label_text + "}"

    @staticmethod
    def _escape_label(value: str) -> str:
        return str(value).replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')

    @staticmethod
    def _bucket_text(bucket: float) -> str:
        return str(int(bucket)) if bucket.is_integer() else str(bucket)

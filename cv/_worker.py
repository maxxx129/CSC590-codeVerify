"""Runs inside a separate, resource limited Python process.

Reads a pickled job from the path in argv[1], executes the program once per
test input while tracing which lines run, and writes JSON results to argv[2].
Never imported by the main process.
"""
import copy
import io
import json
import math
import pickle
import signal
import sys
import warnings

FILENAME = "<solution>"
MAX_TIMEOUTS = 3

warnings.filterwarnings("ignore")


class Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise Timeout()


def is_equal(a, b, atol):
    if isinstance(a, float) or isinstance(b, float):
        try:
            if math.isnan(a) and math.isnan(b):
                return True
            return math.isclose(a, b, rel_tol=1e-6, abs_tol=max(atol, 1e-6))
        except TypeError:
            return False
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return type(a) == type(b) and len(a) == len(b) and all(
            is_equal(x, y, atol) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(is_equal(a[k], b[k], atol) for k in a)
    return type(a) == type(b) and a == b


def canon(v):
    """Comparable string form of an output, used for cross model voting.
    Floats are rounded so tiny numeric differences do not split the vote."""
    def norm(x):
        if isinstance(x, float):
            return round(x, 6) if math.isfinite(x) else repr(x)
        if isinstance(x, (list, tuple)):
            return type(x)(norm(y) for y in x)
        if isinstance(x, dict):
            return {k: norm(w) for k, w in x.items()}
        return x
    try:
        return repr(norm(v))[:300]
    except BaseException:  # noqa: BLE001
        return "<unrepresentable>"


def main():
    job = pickle.load(open(sys.argv[1], "rb"))
    out_path = sys.argv[2]
    code, entry = job["code"], job["entry_point"]
    timeout = job.get("per_test_timeout", 2)
    atol = job.get("atol", 0) or 0
    mode = job.get("mode", "test")  # "test" or "expected"

    real_stdout = sys.stdout
    sys.stdout = io.StringIO()  # generated code may print; keep it away from us
    signal.signal(signal.SIGALRM, _alarm)

    ns = {"__name__": "__solution__"}
    try:
        exec(compile(code, FILENAME, "exec"), ns)
        fn = ns[entry]
        load_error = None
    except BaseException as e:  # noqa: BLE001
        fn, load_error = None, f"{type(e).__name__}: {e}"

    if mode == "values":
        # line by line variable values for one input: after each line runs,
        # record the local variables whose value changed
        events, last = [], {}
        state = {"line": None}
        limit = job.get("max_events", 40)

        def snap(frame):
            out = {}
            for k, v in frame.f_locals.items():
                if k.startswith("__"):
                    continue
                try:
                    r = repr(v)
                except BaseException:  # noqa: BLE001
                    r = "<unrepresentable>"
                out[k] = r if len(r) <= 60 else r[:57] + "..."
            return out

        def vtracer(frame, event, arg):
            if frame.f_code.co_filename != FILENAME:
                return None
            if event in ("line", "return") and state["line"] is not None and len(events) < limit:
                cur = snap(frame)
                changed = {k: v for k, v in cur.items() if last.get(k) != v}
                if event == "return":
                    try:
                        changed["<returns>"] = repr(arg)[:60]
                    except BaseException:  # noqa: BLE001
                        pass
                if changed:
                    events.append({"line": state["line"], "changed": changed})
                last.clear()
                last.update(cur)
            if event == "line":
                state["line"] = frame.f_lineno
            return vtracer

        err = None
        if fn is None:
            err = "load: " + str(load_error)
        else:
            signal.setitimer(signal.ITIMER_REAL, timeout)
            sys.settrace(vtracer)
            try:
                fn(*copy.deepcopy(job["inputs"][0]))
            except Timeout:
                err = "timeout"
            except BaseException as e:  # noqa: BLE001
                err = f"{type(e).__name__}: {str(e)[:120]}"
            finally:
                sys.settrace(None)
                signal.setitimer(signal.ITIMER_REAL, 0)
        sys.stdout = real_stdout
        json.dump({"events": events, "error": err}, open(out_path, "w"))
        return

    results = []
    n_timeouts = 0
    for i, args in enumerate(job["inputs"]):
        if mode == "test" and n_timeouts >= MAX_TIMEOUTS:
            # program is probably stuck in a loop; skip the rest instead of
            # spending per_test_timeout on every remaining input
            results.append({"passed": False, "error": "skipped", "skipped": True, "out": "ERR:timeout", "lines": []})
            continue
        if fn is None:
            results.append({"passed": False, "error": "load: " + load_error, "out": "ERR:load", "lines": []})
            continue
        lines = set()

        def tracer(frame, event, arg):
            if frame.f_code.co_filename == FILENAME:
                if event == "line":
                    lines.add(frame.f_lineno)
                return tracer
            return None

        err, value = None, None
        signal.setitimer(signal.ITIMER_REAL, timeout)
        sys.settrace(tracer)
        try:
            value = fn(*copy.deepcopy(args))
        except Timeout:
            err = "timeout"
            n_timeouts += 1
        except BaseException as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {str(e)[:200]}"
        finally:
            sys.settrace(None)
            signal.setitimer(signal.ITIMER_REAL, 0)

        if mode == "expected":
            results.append({"value": value, "error": err})
            continue
        if err is None:
            passed = is_equal(value, job["expected"][i], atol)
        else:
            passed = False
        if not passed and job.get("stop_on_fail"):
            results.append({"passed": False, "error": err, "lines": []})
            break
        results.append({
            "passed": passed,
            "error": err if err else (None if passed else "wrong output"),
            "got": None if passed else repr(value)[:200],
            "out": canon(value) if err is None else "ERR:" + err.split(":")[0],
            "lines": sorted(lines),
        })

    sys.stdout = real_stdout
    if mode == "expected":
        pickle.dump(results, open(out_path, "wb"))
    else:
        json.dump(results, open(out_path, "w"))


if __name__ == "__main__":
    main()

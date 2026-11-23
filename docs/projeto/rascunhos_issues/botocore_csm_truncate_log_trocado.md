### Describe the bug

`CSMSerializer._truncate` in `botocore/monitoring.py` passes the arguments of its debug message in the wrong order. The message reads "Truncating following value to maximum length of %s: %s", but the call supplies `text` first and `max_length` second, so the value that was truncated is printed where the maximum length should be, and the maximum length is printed as if it were the value.

### Expected Behavior

The debug message shows the maximum length, then the truncated value:

`Truncating following value to maximum length of 4: xxxxxxxxxx`

### Current Behavior

`Truncating following value to maximum length of xxxxxxxxxx: 4`

The returned value is correct (`'xxxx'`). Only the log message is wrong.

### Reproduction Steps

```python
import io
import logging

from botocore.monitoring import CSMSerializer

stream = io.StringIO()
logger = logging.getLogger("botocore.monitoring")
logger.setLevel(logging.DEBUG)
logger.addHandler(logging.StreamHandler(stream))

serializer = CSMSerializer.__new__(CSMSerializer)
print(repr(serializer._truncate("x" * 10, 4)))   # 'xxxx'
print(stream.getvalue().strip())
# Truncating following value to maximum length of xxxxxxxxxx: 4
```

### Possible Solution

Swap the two arguments of the `logger.debug` call in `_truncate`:

```python
logger.debug(
    'Truncating following value to maximum length of %s: %s',
    max_length,
    text,
)
```

### Additional Information/Context

Found with an LLM-assisted code review of `botocore/monitoring.py` and then reproduced by hand. It only affects debug logging when client-side monitoring is enabled.

### SDK version used

botocore 1.44.9 (develop, commit 4c688659d4a2)

### Environment details (OS name and version, etc.)

Ubuntu on WSL2 (Linux 6.18), Python 3.13.13

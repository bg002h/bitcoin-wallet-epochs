from dataclasses import replace
import json
from epoch import Epoch

A = Epoch.decode(bytes.fromhex(json.load(open("vectors.json"))["valid"][0]["wire"]))
OK = dict(exclusive=True, scheme_permits=True, device_lost=False)

# l1-safety-1: a successor epoch keeps the key and starts later
print(A.reserve(904_320, 0, 34))              # (0, 34): indices 0..33 used under epoch 7
S = replace(A, epoch=8, start=904_400)        # successor record, same key
floor = S.recover(904_400, **OK)              # U = 904400 covers every admitted height
print(floor, S.reserve(904_544, floor))       # 4 (4, 5): index 4 is handed out again

# l1-safety-3: "truncated to the height range"
X = replace(A, period=2**32 - 1)
end = X.start + X.period - 1                  # 4295867294, upper end of the first credit interval
print(X.recover(min(end, 2**32 - 1), **OK))   # 4: clamped
print(X.recover(end & 0xFFFFFFFF, **OK))      # 0: low 32 bits (899998 is below start)

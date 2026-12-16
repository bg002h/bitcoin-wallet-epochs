signer under test: repo/bip-XXXX; 220000 histories of 70 steps per environment
| environment | premises of signer.py | histories with a violation | verdict | reserved indices | refusals | cuts | retirements | setups refused | first violation (seed: text) |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| (no adverse condition) | all met | 0 | holds | 3026529 | 4295001 | 27642 | 1208123 | 0 | none |
| old alive | all met | 0 | holds | 3351243 | 3806345 | 36352 | 995663 | 0 | none |
| hostile | all met | 0 | holds | 2251539 | 5547668 | 32638 | 1070539 | 0 | none |
| heights | all met | 0 | holds | 2925254 | 4362033 | 27161 | 1198982 | 0 | none |
| partial | all met | 0 | holds | 3163678 | 4138141 | 29857 | 976270 | 0 | none |
| old alive, hostile, heights, partial | all met | 0 | holds | 2340694 | 5308466 | 38304 | 790716 | 0 | none |
| repeat | all met | 0 | holds | 3083966 | 4511417 | 37968 | 917933 | 513541 | none |
| old alive, hostile, heights, repeat | all met | 0 | holds | 2357933 | 5762172 | 44956 | 761229 | 513561 | none |
| repeat, partial | one broken | 49524 | reuse, as the stated limit says | 2953653 | 3680152 | 33483 | 702013 | 237392 | 1215000010: P1 index 0 of key b'e\x1e4m<k\xde\xc1\xa3]\x00\xc8{\xfbS\x90S0\xf0&\x01-Mcl\x95\xad\xaa\xb2\x11\xfd1/1' reserved by instance 0 a |
| old alive, repeat, partial | one broken | 66290 | reuse, as the stated limit says | 3035522 | 3313665 | 38785 | 582605 | 234018 | 1215000000: P1 index 0 of key b'\x81Se2\xb5\xc9\xfb\xdd\x9dTb1\x0e~\xbcG\x94T\xc4]Q\x08#\xedp\xfct\xaf\xf2l\x06</2' reserved by instance 0 a |
| rollback | one broken | 54598 | reuse, as the stated limit says | 2696813 | 3938849 | 23814 | 1393908 | 0 | 1215000002: P1 index 1 of key b"\x8d\xfbW\x0b\x1f\x84\xa7wr\xf9\xaa5!'\xc4\xce\xe3\xb6\xc4\xd9\x9ew\xebkf\xd8zp\xdd\xdb0\xf8/0" reserved by  |
| clone | one broken | 94733 | reuse, as the stated limit says | 2762339 | 2927804 | 32366 | 725718 | 0 | 1215000000: P1 index 0 of key b'\x81Se2\xb5\xc9\xfb\xdd\x9dTb1\x0e~\xbcG\x94T\xc4]Q\x08#\xedp\xfct\xaf\xf2l\x06</3' reserved by instance 3 a |
| alias | one broken | 68313 | reuse, as the stated limit says | 2458508 | 4050323 | 24734 | 943751 | 0 | 1215000000: P1 index 0 of key b'shared key \x02' reserved by instance 0 at step 5 and by instance 1 at step 12 |
| alias, partial | one broken | 75699 | reuse, as the stated limit says | 2569961 | 3747537 | 26829 | 768089 | 0 | 1215000000: P1 index 0 of key b'shared key \x02' reserved by instance 0 at step 5 and by instance 1 at step 12 |
environments with every premise met that show a violation: 0

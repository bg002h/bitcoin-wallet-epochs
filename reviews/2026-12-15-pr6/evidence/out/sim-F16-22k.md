signer under test: planted fault F16 (signer.py with planted-faults/F16-known-collision-accepted.diff applied); 22000 histories of 70 steps per environment
| environment | premises of signer.py | histories with a violation | verdict | reserved indices | refusals | cuts | retirements | setups refused | first violation (seed: text) |
|---|---|---:|---|---:|---:|---:|---:|---:|---|
| (no adverse condition) | all met | 0 | holds | 303162 | 428372 | 2759 | 120751 | 0 | none |
| old alive | all met | 0 | holds | 335046 | 380062 | 3640 | 99885 | 0 | none |
| hostile | all met | 0 | holds | 224581 | 555538 | 3277 | 107003 | 0 | none |
| heights | all met | 0 | holds | 292971 | 436269 | 2721 | 119952 | 0 | none |
| partial | all met | 0 | holds | 314915 | 413555 | 3004 | 97920 | 0 | none |
| old alive, hostile, heights, partial | all met | 0 | holds | 233793 | 531102 | 3910 | 78993 | 0 | none |
| repeat | all met | 7921 | DEFECT | 266752 | 342458 | 2791 | 77453 | 0 | 1215000000: P1 index 0 of key b'\x81Se2\xb5\xc9\xfb\xdd\x9dTb1\x0e~\xbcG\x94T\xc4]Q\x08#\xedp\xfct\xaf\xf2l\x06</2' reserved by instance 0 a |
| old alive, hostile, heights, repeat | all met | 7671 | DEFECT | 201081 | 456510 | 3533 | 72643 | 0 | 1215000001: P1 index 0 of key b'\xf1Q\x95\xf4\xa1\xce\xe9K\xfdLQa\x9e\x9d\xfd\xc5\xdf\xa4\x82\x9b\xae\xecQ\xb8\x1f\x9f\xadB\xe7\xca\xda\x96/ |
| repeat, partial | one broken | 8010 | reuse, as the stated limit says | 273240 | 330204 | 2917 | 64841 | 0 | 1215000000: P1 index 0 of key b'\x81Se2\xb5\xc9\xfb\xdd\x9dTb1\x0e~\xbcG\x94T\xc4]Q\x08#\xedp\xfct\xaf\xf2l\x06</2' reserved by instance 0 a |
| old alive, repeat, partial | one broken | 10606 | reuse, as the stated limit says | 280398 | 275204 | 3323 | 52555 | 0 | 1215000000: P1 index 0 of key b'\x81Se2\xb5\xc9\xfb\xdd\x9dTb1\x0e~\xbcG\x94T\xc4]Q\x08#\xedp\xfct\xaf\xf2l\x06</2' reserved by instance 0 a |
| rollback | one broken | 5367 | reuse, as the stated limit says | 270905 | 393295 | 2402 | 139480 | 0 | 1215000002: P1 index 1 of key b"\x8d\xfbW\x0b\x1f\x84\xa7wr\xf9\xaa5!'\xc4\xce\xe3\xb6\xc4\xd9\x9ew\xebkf\xd8zp\xdd\xdb0\xf8/0" reserved by  |
| clone | one broken | 9453 | reuse, as the stated limit says | 275812 | 292768 | 3262 | 72839 | 0 | 1215000000: P1 index 0 of key b'\x81Se2\xb5\xc9\xfb\xdd\x9dTb1\x0e~\xbcG\x94T\xc4]Q\x08#\xedp\xfct\xaf\xf2l\x06</3' reserved by instance 3 a |
| alias | one broken | 6821 | reuse, as the stated limit says | 246249 | 404374 | 2461 | 94609 | 0 | 1215000000: P1 index 0 of key b'shared key \x02' reserved by instance 0 at step 5 and by instance 1 at step 12 |
| alias, partial | one broken | 7514 | reuse, as the stated limit says | 255678 | 374697 | 2686 | 77122 | 0 | 1215000000: P1 index 0 of key b'shared key \x02' reserved by instance 0 at step 5 and by instance 1 at step 12 |
environments with every premise met that show a violation: 2
exit 1

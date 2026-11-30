# E2 final execution (LABS-1.068)

The single execution of the **final** E2 corpus (final freeze commit `f183dde`, corpus
`c441ea4dcb6b8cfb14a1e83ed552637f68138cb4201918ffc2b34ea421edf310`) against the unchanged production implementation
(`d06316c`): **156/192** scored correct within budget. A repaired measurement of the same implementation, not an
improvement of the model: against the clarified run, every comparable answer is the same (`answer-identity.json`:
192 identical, 18 identical up to the order of generated ids, 2 whose plans now continue past a former plan error).
The original (84/192, [../baseline-1da2020/](../baseline-1da2020/)) and clarified (141/192,
[../clarified-510ea1b/](../clarified-510ea1b/)) results are unchanged. Review:
[docs/stage-e/stage-e2-labs-1068-review.md](../../../../docs/stage-e/stage-e2-labs-1068-review.md).

Files as in the clarified results, plus `comparison-final.json` (`scripts/e2_final_compare.py`: three-way outcomes
and clarified-to-final attribution) and `answer-identity.json`. SHA-256 at commit time:

- results.json 06d5ba06f6c7d75a7b72aafcb41b5f860824c91bdc21f69c724716e2e64d18cb
- raw.jsonl 9204daa4f4eccfd5be062bd1379ca7e5a6fb5e64d20bf4dcba5b967ea6feb3d5
- report.md 2ba762d5df4725cb83a17f85fc9a82e5777cdf732ea80cb849e59b23e55d5714
- names.json 48a7c6cf99f43fb97fa186d7a2900567d7d65763e8f7874abf99e34377451543

Reproduce as in [../clarified-510ea1b/README.md](../clarified-510ea1b/README.md) with `f183dde`,
`benchmark/e2/FREEZE-final.json` and `--gold-commit f183dde`.

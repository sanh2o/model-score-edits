# Do AI models quietly change their scores?

Live page: https://sanh2o.github.io/model-score-edits/

Every saved version of the pages of 600 popular open models on Hugging Face, checked for benchmark scores that changed after they were posted.

1. `scripts/fetch.py`: public page histories into `raw/` (not included; it can be fetched again, about an hour).
2. `scripts/analyse.py`: same row, same column, different number. `scripts/classify.py`: sets aside rounding, swapped columns and decimal slips, and splits by time.
3. `config/verdicts.json`: every change after two days, read by hand. `scripts/export.py`: writes the page's data.
4. `node --test tests/study.test.mjs` and `python3 tests/recount.py`: checks, and a second detector that shares no code with the first.

**Limits.** Tables only, not charts, pictures or sentences. Renamed or removed rows are missed. A page may have been private when its first versions were saved. A changed score is not a sign of bad faith.

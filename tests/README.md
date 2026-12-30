# Tests

`test_metrics.py` checks the main formulas on small examples worked out by hand, such as a fund that doubles in three years. Two more tests use the database, so run `scripts/etl_pipeline.py` first or they are skipped.

Run them from the main folder:

```
python -m unittest discover tests
```

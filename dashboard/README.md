# Dashboard

| File | What it is |
| --- | --- |
| `bluestock_mf_dashboard.pbix` | The Power BI file, with 4 pages and a drill-through page for one fund |
| `Dashboard.pdf` | The 4 pages as a PDF |
| `page_1` to `page_4` | The same pages as images |
| `measures.md` | Every measure and its formula |
| `data` | The tables loaded into Power BI, made by `scripts/export_powerbi.py` |
| `brand` | Logo and colour theme |

The data is saved inside the `.pbix`, so it opens without the CSV files. To refresh it on another computer, point the data source to the `data` folder there.

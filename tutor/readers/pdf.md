# Reading a source in a separate context

Use the client's native PDF reader when available, requesting at most 20 pages per call. For a client without PDF support, use the following local commands with a quoted path and one-based PDF page numbers.

- `python tools/pdf.py "path to file.pdf" 1 5` prints text from pages 1 through 5 and the page count. Continue in small ranges.
- `python tools/pdf.py "path to file.pdf" 4 --render` creates a PNG for visual inspection. Open it with the client's image viewer to check figures, tables, equations and scans. Images stay in a local ignored folder under the source directory.
- If PyMuPDF is unavailable, try `pdftotext -layout -f 1 -l 5 "path to file.pdf" -`. Do not trust extracted mathematical symbols without checking the page. Mark unverifiable details `[unclear in source]`. Stop and report unreadable files.

Use rendering only on copies inside the selected paper folder or files in `learner/sources/`. Never render into an external project folder. Never upload private material to an extraction service.

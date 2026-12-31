# One report, seven structures

Open `index.html` locally. Select a group to narrow the list or open any of the seven HTML files directly. The examples contain 95 linked pages altogether. They share a purpose, source texts, and a schematic illustration. The drawing is decorative and does not show a trajectory to scale.

The source is the September 1970 [NASA Apollo 13 Mission Report, MSC-02680](https://ntrs.nasa.gov/citations/19710003598). NASA identifies the document as a US government work available for public use. The 152-page PDF was retrieved from the [Internet Archive copy of NASA record 19710003598](https://archive.org/details/NASA_NTRS_Archive_19710003598). NASA has no role in the design or publication of these examples.

The searchable `mission.txt` comes from the PDF text layer extracted in PDF page order with PDFium, using form feeds between pages. Scanned tables, diagrams and some characters have OCR errors. Page 58 is a chart with no extracted text. Use the **Open original PDF** link beside a highlighted passage to read the actual scan. Page links use PDF positions, including front matter. Some viewers open the scan at its first page. The PDF page number on the citation is the reference.

The PDF SHA-256 is `bfaba1243bc424e99465d01bb2ba1c8ca83617d7951fb70d9e22a92d771fb665`.

In a full clone, each file in `plans/` contains an independently authored outline and references to PDF pages. To regenerate all seven HTML files from the local source, run `python3 examples/apollo-13/rebuild.py` from the repository root. This replaces only the generated examples. No model or network service is needed. The gallery ZIP contains the finished wikis, index, artwork and scan. The full repository contains the editable plans and builder.

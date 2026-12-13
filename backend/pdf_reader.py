
import pymupdf


def extract_text(file_bytes):
    pages = []

    with pymupdf.open(
        stream=file_bytes,
        filetype="pdf"
    ) as document:

        for index, page in enumerate(document):
            pages.append({
                "page": index + 1,
                "text": page.get_text()
            })

    return pages

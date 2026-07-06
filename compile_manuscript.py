import glob
import os
import re

def get_title(book_dir):
    brief_path = os.path.join(book_dir, 'book_brief.md')
    if os.path.exists(brief_path):
        with open(brief_path, 'r', encoding='utf-8') as f:
            text = f.read()
        m = re.search(r'^\s*#\s+(.*\S)', text, re.MULTILINE)
        if m:
            return m.group(1).strip()
        m = re.search(r'^\s*title:\s*(.*\S)', text, re.MULTILINE)
        if m:
            return m.group(1).strip()
    return "UNTITLED"

def compile_manuscript(book_dir, output_file):
    drafts_dir = os.path.join(book_dir, 'drafts')

    # Zero-padded names sort numerically
    chapter_files = sorted(glob.glob(os.path.join(drafts_dir, 'ch*.md')))

    if not chapter_files:
        print(f"No chapters found in {drafts_dir}")
        return

    print(f"Found {len(chapter_files)} chapters. Compiling...")

    title = get_title(book_dir)

    with open(output_file, 'w', encoding='utf-8') as outfile:
        # Title Page Info
        outfile.write(f"# {title.upper()}\n\n")
        outfile.write("### A Novel\n\n")
        outfile.write("---\n\n")

        for idx, filepath in enumerate(chapter_files):
            with open(filepath, 'r', encoding='utf-8') as infile:
                content = infile.read()

            # Force a page break before every chapter (except the very first page)
            outfile.write('<div style="page-break-before: always;"></div>\n\n')

            outfile.write(content)

            # Add some breathing room at the end of the chapter
            outfile.write("\n\n")

    print(f"Compilation complete! Manuscript saved to: {output_file}")

if __name__ == "__main__":
    book_directory = "."
    output_path = os.path.join(book_directory, "manuscript.md")
    compile_manuscript(book_directory, output_path)

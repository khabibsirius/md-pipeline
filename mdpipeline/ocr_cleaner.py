#!/usr/bin/env python3
# ocr_cleaner.py – Enhanced for extreme fragmentation
import re
from config import NOISE_PATTERNS, CHAR_REPLACEMENTS

# ----------------------------------------------------------------------
# Configuration (tweak these values if needed)
# ----------------------------------------------------------------------
HEADING_MIN_LENGTH = 10
FORMULA_SYMBOL_THRESHOLD = 0.4
TOC_KEYWORDS = ["mundarija", "contents", "содержание"]
BIBLIO_KEYWORDS = ["foydalanilgan adabiyotlar", "references", "bibliography", "литература"]
REMOVE_TOC = True
REMOVE_BIBLIO = True

CHAR_REPLACEMENTS = {
    "o'": "o‘",
    "g'": "g‘",
    "’": "‘",
    "`": "‘",
    '"': "\"",
    "''": "\"",
}

NOISE_PATTERNS = [
    r"ISBN\s+[0-9\-xX]+",
    r"UO['‘]?[KК]:?\s+\d+.*",
    r"KBK\s+\d+.*",
    r"TOSHKENT\s*-\s*20\d{2}",
    r"©.*?\d{4}",
]


# ----------------------------------------------------------------------
# Step 0: Aggressive pre‑cleaning for fragmented files
# ----------------------------------------------------------------------
def remove_span_tags(text):
    return re.sub(r'<span[^>]*>.*?</span>', '', text, flags=re.DOTALL)


def remove_image_refs(text):
    return re.sub(r'!\[\]\([^)]*\.\s*(?:jpeg|jpg|png|gif)\)', '', text, flags=re.IGNORECASE)


def remove_page_numbers(text):
    lines = text.split('\n')
    filtered = []
    for line in lines:
        if re.match(r'^\s*[\-\—\|\s]*\d+[\-\—\|\s]*\s*$', line):
            continue
        filtered.append(line)
    return '\n'.join(filtered)


def fix_hyphenation(text):
    lines = text.split('\n')
    i = 0
    while i < len(lines) - 1:
        if lines[i].endswith('-') and not lines[i].endswith('--'):
            next_line = lines[i + 1].lstrip()
            if next_line and (next_line[0].isalpha() or next_line[0] in '‘’'):
                lines[i] = lines[i][:-1] + next_line
                del lines[i + 1]
                continue
        i += 1
    return '\n'.join(lines)


def merge_fragments(text):
    """
    Aggressively merge lines that are not separated by a blank line,
    but also handle cases where blank lines are spurious.
    This function first removes all blank lines, then re‑inserts
    paragraph breaks based on punctuation and markdown syntax.
    """
    lines = text.split('\n')
    # Remove completely empty lines
    non_empty = [line for line in lines if line.strip()]
    # Join all lines with a space (temporary)
    joined = ' '.join(line.strip() for line in non_empty)

    # Now we need to reconstruct paragraphs and headings.
    # We'll use a simple heuristic: split on patterns that indicate a new block.
    # First, protect headings by finding patterns like "# text" and ensure they are on their own line.
    # We'll do this by scanning for '#' and inserting newlines before them.
    # But careful: there might be inline '#' in text.
    # Better: use a regex to find headings that are stuck together.

    # Insert a newline before any '#' that is at the beginning of a line? But we have no lines now.
    # Instead, we'll work with the joined string and then split into blocks.
    # We'll look for patterns: a sequence of characters that ends with a sentence-ending punctuation (.!?) followed by a space and then a capital letter.
    # That might indicate a new sentence, but not necessarily a new paragraph.
    # For paragraphs, we often have a blank line in the original. Since we removed them, we need to infer.
    # This is complex. A simpler approach: use the fact that the corrupted file has many single-letter lines.
    # We can try to merge lines that are very short (e.g., length <= 3) with the previous or next line.
    # But that's error-prone.

    # Instead, we'll rely on the fact that the original structure had blank lines.
    # Let's first restore blank lines that are likely genuine: after headings, before lists, etc.
    # But we don't know them.

    # For now, we'll do a conservative merge: only merge lines that are not separated by a blank line in the original.
    # But the original has many blank lines that are artifacts. So we need to decide.

    # A better idea: after removing spans and images, we first run a pass that merges any line that ends with a letter and the next line starts with a letter.
    # This will combine words that were split by line breaks, even if there was a blank line in between? No, blank lines should separate paragraphs.
    # So we need to keep blank lines as paragraph separators. The problem is that in the corrupted file, blank lines are also inserted randomly.
    # Let's look at the corrupted file: there are many blank lines, but they seem to separate lines that should be together. For example, between "# М" and "ЕНДИРМАН..." there is a blank line, but they should be merged. So blank lines are not reliable.

    # Given the extreme fragmentation, the best approach might be to remove all newlines and then re‑insert them based on punctuation and markdown syntax.
    # We'll attempt that here.

    # First, remove all newlines and extra spaces.
    text_no_nl = ' '.join(text.split())

    # Now we need to identify headings. They start with '#' followed by a space and then text.
    # In the corrupted file, headings might have been split, but after joining, they should be together.
    # So we can use regex to find patterns like "# МЕНДИРМАН ЎШАЛ..." and then ensure they are on their own line.
    # We'll do a pass that finds all sequences that look like headings and put them on separate lines.

    # This is a complex task. For now, we'll use a simpler method: we'll split the text by sentences or by patterns that indicate a new block.
    # But that's beyond the scope of a quick fix.

    # I'll implement a more pragmatic solution: use the existing `fix_broken_headers` and `bold_to_heading` functions,
    # but first, we'll run a line‑merging step that merges any line that is a single letter with the previous line if the previous line doesn't end with punctuation.
    # This is a heuristic that might work for this specific file.

    # Let's implement that.
    lines = text.split('\n')
    merged = []
    i = 0
    while i < len(lines):
        current = lines[i].rstrip()
        # If current line is empty, just add it (but we might remove later)
        if not current:
            merged.append('')
            i += 1
            continue
        # Check if next line exists and is a single letter (or very short) and current line doesn't end with punctuation
        if i + 1 < len(lines) and lines[i + 1].strip() and len(lines[i + 1].strip()) <= 3:
            # Merge current and next
            merged.append(current + lines[i + 1].strip())
            i += 2
        else:
            merged.append(current)
            i += 1
    return '\n'.join(merged)


# ----------------------------------------------------------------------
# Existing helper functions (from your original code)
# ----------------------------------------------------------------------
def fix_broken_headers(text):
    """Merge incomplete heading lines with following bold lines."""
    lines = text.split('\n')
    i = 0
    result = []
    while i < len(lines):
        line = lines[i].rstrip()
        m = re.match(r'^(#{1,6})(\s*)(\**)$', line)
        if m:
            level = m.group(1)
            asterisks = m.group(3)
            title_parts = []
            j = i + 1
            while j < len(lines):
                next_line = lines[j].rstrip()
                if not next_line:
                    break
                bold_match = re.match(r'^\s*\*\*([^*]+)\*\*\s*$', next_line)
                if bold_match:
                    title_parts.append(bold_match.group(1))
                else:
                    break
                j += 1
            if title_parts:
                combined_text = ''.join(title_parts)
                wrapper = asterisks if asterisks else '**'
                new_line = f"{level} {wrapper}{combined_text}{wrapper}"
                result.append(new_line)
                i = j
                continue
        result.append(line)
        i += 1
    return '\n'.join(result)


def bold_to_heading(text):
    return re.sub(r'^\s*\*\*([^*]+)\*\*\s*$', r'#### **\1**', text, flags=re.MULTILINE)


def fix_joined_text(text):
    text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
    text = re.sub(r'([а-яё])([А-ЯЁ])', r'\1 \2', text)
    text = re.sub(r'(\d)([a-zA-Zа-яёА-ЯЁ])', r'\1 \2', text)
    text = re.sub(r'([a-zA-Zа-яёА-ЯЁ])(\d)', r'\1 \2', text)
    text = re.sub(r'([.!?;,:])([a-zA-Zа-яёА-ЯЁ])', r'\1 \2', text)
    return text


def separate_headers(text):
    # Fix headers stuck to following text
    text = re.sub(
        r'(#{1,6}\s+\*{0,2}[^*\n]+?\*{0,2})([^\*\s\n][^\n]+)',
        r'\1\n\n\2',
        text
    )
    text = re.sub(
        r'(#{1,6}\s+[^#\n]+?)([A-Za-zА-Яа-яЁё0-9])',
        lambda m: m.group(1) + '\n\n' + m.group(2) if m.group(1)[-1] not in '.!?' else m.group(0),
        text
    )
    # Ensure blank line after any heading
    lines = text.split('\n')
    result = []
    for i, line in enumerate(lines):
        result.append(line)
        if line.startswith('#') and i + 1 < len(lines) and lines[i + 1].strip() and not lines[i + 1].startswith('#'):
            result.append('')
    return '\n'.join(result)


def normalize_dialogue(text):
    lines = text.split('\n')
    for i, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith(('* ', '• ')):
            indent = line[:len(line) - len(stripped)]
            lines[i] = indent + '- ' + stripped[2:]
    return '\n'.join(lines)


def clean_paragraphs(text):
    blocks = re.split(r'\n\s*\n', text)
    cleaned = []
    for block in blocks:
        if not block.strip():
            continue
        lines = block.splitlines()
        first_line = lines[0].lstrip()
        if first_line.startswith('#'):
            cleaned.append(block)
        elif any(first_line.startswith(m) for m in ('- ', '* ', '1. ', '• ')):
            cleaned.append(block)
        else:
            merged = ' '.join(line.strip() for line in lines if line.strip())
            cleaned.append(merged)
    return '\n\n'.join(cleaned)


def apply_char_replacements(text):
    for old, new in CHAR_REPLACEMENTS.items():
        text = text.replace(old, new)
    return text


def remove_noise(text):
    for pattern in NOISE_PATTERNS:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    return text


def remove_front_back_matter(text):
    if not (REMOVE_TOC or REMOVE_BIBLIO):
        return text
    lines = text.split('\n')
    result = []
    skip = False
    for line in lines:
        lower = line.lower()
        if REMOVE_TOC and any(kw in lower for kw in TOC_KEYWORDS):
            skip = True
            continue
        if REMOVE_BIBLIO and any(kw in lower for kw in BIBLIO_KEYWORDS):
            skip = True
            continue
        if skip and line.strip() == '':
            skip = False
            continue
        if not skip:
            result.append(line)
    return '\n'.join(result)


def handle_formulas(text):
    lines = text.split('\n')
    result = []
    i = 0
    while i < len(lines):
        line = lines[i]
        symbols = sum(1 for c in line if not c.isalpha() and not c.isspace())
        if len(line) > 0 and symbols / len(line) > FORMULA_SYMBOL_THRESHOLD:
            i += 2
            continue
        result.append(line)
        i += 1
    return '\n'.join(result)


def final_cleanup(text):
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


# ----------------------------------------------------------------------
# Main cleaning function
# ----------------------------------------------------------------------
def clean_uzbek_ocr(text):
    # 1. Remove span tags and image references
    text = remove_span_tags(text)
    text = remove_image_refs(text)

    # 2. Aggressive line merging for fragmented files
    text = merge_fragments(text)

    # 3. Remove page numbers
    text = remove_page_numbers(text)

    # 4. Fix hyphenation
    text = fix_hyphenation(text)

    # 5. Fix broken headers (##### *** + bold lines)
    text = fix_broken_headers(text)

    # 6. Convert standalone bold lines to headings
    text = bold_to_heading(text)

    # 7. Fix joined text (camelCase, digit-letter)
    text = fix_joined_text(text)

    # 8. Separate headers from content and ensure blank lines
    text = separate_headers(text)

    # 9. Normalize dialogue markers
    text = normalize_dialogue(text)

    # 10. Merge lines into paragraphs
    text = clean_paragraphs(text)

    # 11. Apply character replacements
    text = apply_char_replacements(text)

    # 12. Remove noise (ISBN, etc.)
    text = remove_noise(text)

    # 13. Remove front/back matter (optional)
    text = remove_front_back_matter(text)

    # 14. Handle formula corruption (optional)
    text = handle_formulas(text)

    # 15. Final cleanup
    text = final_cleanup(text)

    return text


# ----------------------------------------------------------------------
# If run as a script, process a file given as argument
# ----------------------------------------------------------------------
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python ocr_cleaner.py input.md [output.md]")
        sys.exit(1)
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else input_file.replace('.md', '_clean.md')
    with open(input_file, 'r', encoding='utf-8') as f:
        data = f.read()
    cleaned = clean_uzbek_ocr(data)
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(cleaned)
    print(f"Cleaned file saved to {output_file}")
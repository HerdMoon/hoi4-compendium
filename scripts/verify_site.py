import pathlib
import re
import sys

DOCS = pathlib.Path(r"C:\Users\seepath\.gemini\antigravity\scratch\hoi4-compendium\docs")


def main():
    html_files = sorted(DOCS.glob("*.html"))
    assert len(html_files) == 9, f"Expected 9 HTML files, found {len(html_files)}"

    id_map = {}
    all_links = []
    errors = []

    for hf in html_files:
        txt = hf.read_text(encoding="utf-8")
        ids = set(re.findall(r'\bid="([^"]+)"', txt))
        id_map[hf.name] = ids

        # Check for leaked local file:/// links
        if "file:///" in txt:
            errors.append(f"{hf.name}: leaked file:/// link found!")

        # Check for leaked raw LaTeX commands outside code blocks
        txt_no_code = re.sub(r"<code[^>]*>.*?</code>", "", txt, flags=re.S)
        for bad in (r"\frac{", r"\text{", r"\mathbf{", "$$"):
            if bad in txt_no_code:
                errors.append(f"{hf.name}: leaked raw LaTeX token '{bad}'")

        # Collect internal hrefs
        for href in re.findall(r'href="([^"]+)"', txt):
            if href.startswith("http") or href.startswith("mailto:"):
                continue
            all_links.append((hf.name, href))

    # Validate all internal links & anchors
    for src, href in all_links:
        if href.startswith("#"):
            target_file = src
            anchor = href[1:]
        elif "#" in href:
            target_file, anchor = href.split("#", 1)
        else:
            target_file, anchor = href, None
        target_file = target_file.split("?", 1)[0]
        target_path = DOCS / target_file
        if not target_path.exists():
            errors.append(f"{src}: broken link -> {href}")
        elif anchor and target_file.endswith(".html"):
            if anchor not in id_map.get(target_file, set()):
                errors.append(f"{src}: broken anchor -> {href}")

    # Verify assets & .nojekyll
    for req in [
        ".nojekyll",
        "assets/styles.css",
        "assets/app.js",
        "assets/interactive.js",
        "assets/search-index.js",
        "assets/doctrines-data.js",
        "assets/achievements-data.js",
    ]:
        p = DOCS / req
        if not p.exists():
            errors.append(f"Missing required asset: {req}")

    if errors:
        print("VERIFICATION FAILED:")
        for e in errors:
            print("  -", e)
        sys.exit(1)

    print("ALL VERIFICATION CHECKS PASSED!")
    for hf in html_files:
        print(f"  OK  {hf.name:24s} ({hf.stat().st_size:>8,} bytes, {len(id_map[hf.name]):>3} anchors)")


if __name__ == "__main__":
    main()

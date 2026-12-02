import docx

doc = docx.Document('Articulo_Q1_Final.docx')
with open('extracted_paper.txt', 'w', encoding='utf-8') as f:
    for i, p in enumerate(doc.paragraphs):
        has_draw = 'w:drawing' in p._p.xml
        f.write(f"=== P{i} [{p.style.name}] (drawing={has_draw}) ===\n")
        f.write(p.text + "\n\n")
    for t_idx, t in enumerate(doc.tables):
        f.write(f"=== TABLE {t_idx} (rows={len(t.rows)}, cols={len(t.columns)}) ===\n")
        for r_idx, r in enumerate(t.rows):
            row_txt = [c.text.replace('\n', ' ') for c in r.cells]
            f.write(f"R{r_idx}: " + " | ".join(row_txt) + "\n")
        f.write("\n")
print("Extraction finished.")

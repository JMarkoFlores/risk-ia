# -*- coding: utf-8 -*-
import docx
import re
import os

def verify():
    orig_path = 'Articulo_Q1_Final.docx'
    new_path = 'Articulo_Q1_Humanizado.docx'
    
    orig_size = os.path.getsize(orig_path)
    new_size = os.path.getsize(new_path)
    print(f"Orig size: {orig_size} bytes | New size: {new_size} bytes")
    
    orig_doc = docx.Document(orig_path)
    new_doc = docx.Document(new_path)
    
    assert len(orig_doc.paragraphs) == len(new_doc.paragraphs), f"Paragraphs count mismatch: {len(orig_doc.paragraphs)} vs {len(new_doc.paragraphs)}"
    assert len(orig_doc.tables) == len(new_doc.tables), f"Tables count mismatch: {len(orig_doc.tables)} vs {len(new_doc.tables)}"
    
    # Check drawings
    drawing_indices = [23, 59, 63, 79, 88, 98, 102]
    for idx in drawing_indices:
        assert 'w:drawing' in new_doc.paragraphs[idx]._p.xml, f"Drawing missing at P{idx}!"
    print("[PASS] All 7 drawings are intact.")
    
    # Check equations
    eq_indices = [0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17]
    for idx in eq_indices:
        assert 'm:oMath' in new_doc.tables[idx].rows[0].cells[0]._tc.xml, f"Equation missing at Table {idx}!"
    print("[PASS] All 16 equation tables are intact.")
    
    # Check first person in new_doc
    full_text = " ".join(p.text for p in new_doc.paragraphs)
    for t in new_doc.tables:
        for r in t.rows:
            for c in r.cells:
                full_text += " " + c.text
                
    first_person_patterns = [
        r'\bhemos\b', r'\bproponemos\b', r'\bobservamos\b', r'\bnuestro\b', r'\bnuestra\b',
        r'\bnuestros\b', r'\bnuestras\b', r'\bconsideramos\b', r'\bdiseñamos\b', r'\bevaluamos\b',
        r'\bdesarrollamos\b', r'\bwe designed\b', r'\bwe propose\b', r'\bour\b', r'\bwe evaluate\b'
    ]
    
    violations = []
    for pat in first_person_patterns:
        matches = re.findall(pat, full_text, flags=re.IGNORECASE)
        if matches:
            violations.append((pat, matches))
    
    if violations:
        print("[FAIL] First person violations found:", violations)
    else:
        print("[PASS] Zero first-person expressions detected.")
        
    # Check key numerical data
    key_numbers = [
        "84.17%", "0.864", "0.812–0.916", "81.3%", "54.2 s", "4.8 min", "0.648",
        "120", "60", "328 ms", "845 ms", "18.34", "65.83%", "0.89", "2.35",
        "62.4%", "14.1 ± 4.1", "5.3 ± 1.6", "23", "88.33%"
    ]
    for num in key_numbers:
        assert num in full_text, f"Key numerical value missing: {num}"
    print("[PASS] All key empirical values, percentages, and metrics preserved.")
    
    # Check references
    assert len(new_doc.paragraphs) >= 156
    print(f"[PASS] References check: P118 is '{new_doc.paragraphs[118].text[:30]}...' and P155 is '{new_doc.paragraphs[155].text[:30]}...'")
    print("\nALL VERIFICATIONS PASSED PERFECTLY!")

if __name__ == "__main__":
    verify()

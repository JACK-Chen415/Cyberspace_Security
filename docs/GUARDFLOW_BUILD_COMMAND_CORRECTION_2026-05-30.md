# GuardFlow build command correction

Timestamp: 2026-05-30

Use this command spelling for the LaTeX manuscript source:

```bash
cd /mnt/d/users/win/documents/cyberspace_security/docs
xelatex GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE.tex
bibtex GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE
xelatex GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE.tex
xelatex GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE.tex
```

If `latexmk` is available:

```bash
cd /mnt/d/users/win/documents/cyberspace_security/docs
latexmk -xelatex GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE.tex
```

The BibTeX file should be in the same directory:

```text
GUARDFLOW_REFERENCES.bib
```

Do not use mixed-case variants such as `GUARDFlow...` on a case-sensitive
filesystem.


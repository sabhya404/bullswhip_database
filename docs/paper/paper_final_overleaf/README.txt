Overleaf bundle — finalized paper.

TWO main-document options (set Menu > Main document in Overleaf):
  * paper_submission.tex  — CONDENSED version, target < 10 pages (\fullfalse).
                            This is the conference-submission version.
  * paper_final.tex       — full version (all 14 tables + 3 figures).

paper_submission.tex has a length toggle near the top:
  \newif\iffull\fullfalse   % short submission version (default)
  -> change to \fulltrue to restore the exploratory first round + extra tables
     (use the full version for the college report / journal).

COMPILE: pdfLaTeX; recompile twice so BibTeX resolves citations.

BEFORE SUBMITTING:
  * Double-blind venue: set \anontrue (top of the .tex) and anonymise the repo link.
  * Fill the one [AUTHOR] placeholder (Artifact section) with your GitHub + Zenodo link.
  * CONFIRM THE PAGE COUNT after compiling; if still over 10, see the further-cut notes
    your collaborator provided (wrap the factorial table or a results table in \iffull).

FILES: numbers.tex (all numeric macros), generated/*.tex (data tables),
figures_v3/*.png (figures), references.bib + references_final.bib (bibliography).
